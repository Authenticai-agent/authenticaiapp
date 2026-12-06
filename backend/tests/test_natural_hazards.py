"""Tests for the natural hazards service and its /hazards endpoint.

No test reaches the network: the full-pipeline tests answer every request
from an httpx.MockTransport with small samples shaped like the real feeds.
"""
import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app
from models.schemas import User
from services import natural_hazards as nh
from utils import auth_utils

DENVER = (39.74, -104.99)
LONDON = (51.5, -0.12)


@pytest.fixture(autouse=True)
def _fresh_cache():
    nh.clear_cache()
    yield
    nh.clear_cache()


def _iso(hours_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _square(lat, lon, half=0.5):
    return [[
        [lon - half, lat - half], [lon + half, lat - half],
        [lon + half, lat + half], [lon - half, lat + half], [lon - half, lat - half],
    ]]


# --- sample feeds ----------------------------------------------------------

def usgs_sample(lat, lon):
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    return {"features": [
        {"properties": {"mag": 3.1, "place": "near A", "time": now_ms - 3_600_000, "tsunami": 0,
                        "url": "https://earthquake.usgs.gov/a"},
         "geometry": {"coordinates": [lon + 0.5, lat, 8.0]}},
        {"properties": {"mag": 4.6, "place": "near B", "time": now_ms - 7_200_000, "tsunami": 0,
                        "url": "https://earthquake.usgs.gov/b"},
         "geometry": {"coordinates": [lon + 1.5, lat, 10.0]}},
        {"properties": {"mag": None, "place": "bad row", "time": now_ms},
         "geometry": {"coordinates": [lon, lat, 1.0]}},
    ]}


NWS_SAMPLE = {"features": [
    {"properties": {"event": "Winter Weather Advisory", "severity": "Moderate",
                    "headline": "Winter Weather Advisory until noon", "expires": "2026-12-06T11:00:00-07:00"}},
    {"properties": {"event": "Flash Flood Warning", "severity": "Severe",
                    "headline": "Flash Flood Warning for creek", "ends": "2026-12-06T02:00:00-07:00"}},
    {"properties": {"event": "High Wind Watch", "severity": "Moderate", "headline": "High Wind Watch"}},
]}

CENSUS_SAMPLE = {"result": {"geographies": {"Counties": [
    {"GEOID": "08031", "NAME": "Denver County", "STATE": "08"}]}}}
CENSUS_EMPTY = {"result": {"geographies": {"Counties": []}}}

USDM_SAMPLE = [
    {"mapDate": "2026-11-24T00:00:00", "county": "Denver County", "state": "CO",
     "d0": 100.0, "d1": 80.0, "d2": 10.0, "d3": 0.0, "d4": 0.0},
    {"mapDate": "2026-12-01T00:00:00", "county": "Denver County", "state": "CO",
     "d0": 100.0, "d1": 100.0, "d2": 100.0, "d3": 0.0, "d4": 0.0},
]

OPEN_METEO_SAMPLE = {
    "current": {"snow_depth": 0.42, "wind_speed_10m": 6.0, "wind_gusts_10m": 14.0, "wind_direction_10m": 270},
    "daily": {"snowfall_sum": [18.0, 4.0], "rain_sum": [0.2, 0.0], "precipitation_sum": [2.0, 0.5],
              "wind_gusts_10m_max": [22.0, 12.0]},
}


def avalanche_layer(lat, lon, danger_level=3, off_season=False):
    return {"features": [
        {"properties": {"name": "Far Away Zone", "danger_level": 4},
         "geometry": {"type": "Polygon", "coordinates": _square(0, 0)}},
        {"properties": {"name": "Front Range", "center": "Colorado Avalanche Information Center",
                        "danger_level": danger_level, "off_season": off_season,
                        "travel_advice": "Careful snowpack evaluation", "link": "https://avalanche.state.co.us/",
                        "end_date": "2026-12-06T16:00:00"},
         "geometry": {"type": "MultiPolygon", "coordinates": [_square(lat, lon)]}},
    ]}


def swpc(path):
    if path.endswith("noaa-scales.json"):
        return {"0": {"R": {"Scale": "1", "Text": "minor"}, "S": {"Scale": "0", "Text": "none"},
                      "G": {"Scale": "2", "Text": "moderate"}}}
    if path.endswith("xray-flares-7-day.json"):
        return [
            {"max_class": "C4.2", "max_time": _iso(30)},   # outside 24h window
            {"max_class": "M1.3", "max_time": _iso(10)},
            {"max_class": "C9.9", "max_time": _iso(2)},
        ]
    if path.endswith("planetary_k_index_1m.json"):
        return [{"kp_index": 5, "estimated_kp": 5.33}, {"kp_index": 6, "estimated_kp": 6.0}]
    if path.endswith("solar-wind-speed.json"):
        return [{"proton_speed": 512, "time_tag": _iso(0)}]
    if path.endswith("solar-wind-mag-field.json"):
        return [{"bt": 12, "bz_gsm": -9, "time_tag": _iso(0)}]
    return None


def make_transport(lat, lon, in_us=True, fail=()):
    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        for key in fail:
            if key in host:
                return httpx.Response(503)
        if host == "earthquake.usgs.gov":
            return httpx.Response(200, json=usgs_sample(lat, lon))
        if host == "api.weather.gov":
            if not in_us:
                return httpx.Response(400, json={"title": "Bad Request"})
            assert request.headers.get("user-agent"), "NWS requires a User-Agent"
            return httpx.Response(200, json=NWS_SAMPLE)
        if host == "geocoding.geo.census.gov":
            return httpx.Response(200, json=CENSUS_SAMPLE if in_us else CENSUS_EMPTY)
        if host == "usdmdataservices.unl.edu":
            assert request.url.params["aoi"] == "08031"
            return httpx.Response(200, json=USDM_SAMPLE)
        if host == "api.avalanche.org":
            return httpx.Response(200, json=avalanche_layer(*DENVER))
        if host == "api.open-meteo.com":
            return httpx.Response(200, json=OPEN_METEO_SAMPLE)
        if host == "services.swpc.noaa.gov":
            body = swpc(request.url.path)
            return httpx.Response(200, json=body) if body is not None else httpx.Response(404)
        return httpx.Response(404)
    return httpx.MockTransport(handler)


def run_pipeline(lat, lon, **kw):
    async def go():
        async with httpx.AsyncClient(transport=make_transport(lat, lon, **kw),
                                     headers={"User-Agent": nh.USER_AGENT}) as client:
            return await nh.get_natural_hazards(lat, lon, client=client)
    return asyncio.run(go())


# --- parsers ---------------------------------------------------------------

def test_earthquakes_counts_largest_and_nearest():
    out = nh.parse_earthquakes(usgs_sample(*DENVER), *DENVER)
    assert out["available"] and out["count"] == 2
    assert out["largest"]["magnitude"] == 4.6
    assert out["nearest"]["place"] == "near A"
    assert out["nearest"]["distance_km"] < out["largest"]["distance_km"]
    assert out["level"] == "moderate"


def test_no_earthquakes_is_level_none_not_missing():
    out = nh.parse_earthquakes({"features": []}, *DENVER)
    assert out["available"] is True and out["count"] == 0 and out["level"] == "none"


@pytest.mark.parametrize("event,category,level", [
    ("Flash Flood Warning", "flash_flood", "high"),
    ("Flood Watch", "flood", "moderate"),
    ("Coastal Flood Advisory", "flood", "low"),
    ("Avalanche Warning", "avalanche", "high"),
    ("Blizzard Warning", "winter", "high"),
    ("Wind Advisory", "wind", "low"),
    ("Extreme Wind Warning", "wind", "high"),
    ("Tornado Emergency", "tornado", "severe"),
])
def test_nws_alert_classification(event, category, level):
    assert nh.alert_category(event) == category
    assert nh.alert_level(event) == level


def test_drought_uses_latest_map_and_majority_category():
    out = nh.parse_drought(USDM_SAMPLE)
    assert out["map_date"] == "2026-12-01"
    assert out["category"] == "D2" and out["label"] == "Severe drought" and out["level"] == "high"
    assert out["percent_area_in_drought"] == 100.0


def test_drought_none():
    rows = [{"mapDate": "2026-12-01T00:00:00", "d0": 20.0, "d1": 0, "d2": 0, "d3": 0, "d4": 0}]
    out = nh.parse_drought(rows)
    assert out["category"] is None and out["level"] == "none" and out["label"] == "No drought"


def test_point_in_polygon_respects_holes():
    outer = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    hole = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]
    geom = {"type": "Polygon", "coordinates": [outer, hole]}
    assert nh.point_in_geometry(2, 2, geom)
    assert not nh.point_in_geometry(5, 5, geom)
    assert not nh.point_in_geometry(20, 20, geom)


def test_avalanche_zone_lookup_and_off_season():
    zone = nh.find_avalanche_zone(avalanche_layer(*DENVER), *DENVER)
    assert zone["zone"] == "Front Range" and zone["danger"] == "Considerable" and zone["level"] == "high"

    off = nh.find_avalanche_zone(avalanche_layer(*DENVER, danger_level=-1, off_season=True), *DENVER)
    built = nh.build_avalanche(off, [], True)
    assert built["level"] is None and "no danger rating" in built["note"]


def test_wind_thresholds_follow_nws():
    assert nh.wind_level(5) == "low"
    assert nh.wind_level(15) == "moderate"
    assert nh.wind_level(21) == "high"      # Wind Advisory gusts, 46+ mph
    assert nh.wind_level(26) == "severe"    # High Wind Warning gusts, 58+ mph
    assert nh.wind_level(None) is None


def test_open_meteo_units():
    out = nh.parse_open_meteo(OPEN_METEO_SAMPLE)
    assert out["snow_depth_cm"] == 42.0           # API gives metres
    assert out["snowfall_next_48h_cm"] == 22.0
    assert out["snow_level"] == "high" and out["wind_level"] == "high"


def test_flare_ranking():
    assert nh.flare_rank("X1.0") > nh.flare_rank("M9.9") > nh.flare_rank("C1.0") > nh.flare_rank("B9.5")
    assert nh.flare_rank(None) == -1


def test_space_weather_parsing():
    out = nh.parse_space_weather(*(swpc(p) for p in (
        "noaa-scales.json", "xray-flares-7-day.json", "planetary_k_index_1m.json",
        "solar-wind-speed.json", "solar-wind-mag-field.json")))
    assert out["strongest_flare_24h"]["class"] == "M1.3"
    assert out["latest_flare"]["class"] == "C9.9"
    assert out["flares_24h"] == 2
    assert out["geomagnetic_storm"]["scale"] == "G2"
    assert out["radio_blackout"]["scale"] == "R1"
    assert out["kp_index"] == 6.0 and out["storm_level"] == "moderate"
    assert out["solar_wind_speed_kms"] == 512
    assert out["magnetic_field_bz_nt"] == -9


# --- full pipeline ---------------------------------------------------------

def test_pipeline_in_us():
    out = run_pipeline(*DENVER)
    assert out["in_us"] is True and out["alerts_available"] is True
    assert out["alerts"][0]["event"] == "Flash Flood Warning"   # most urgent first
    assert out["flood"]["level"] == "severe"
    assert len(out["flood"]["flash_flood_alerts"]) == 1
    assert out["drought"]["category"] == "D2"
    assert out["avalanche"]["zone"] == "Front Range"
    assert out["earthquakes"]["count"] == 2
    snow = out["snow_wind"]
    assert snow["winter_alerts"][0]["event"] == "Winter Weather Advisory"
    assert snow["wind_alerts"][0]["event"] == "High Wind Watch"
    assert out["space_weather"]["solar_wind_speed_kms"] == 512


def test_pipeline_outside_us_says_so_instead_of_zero():
    out = run_pipeline(*LONDON, in_us=False)
    assert out["in_us"] is False and out["alerts_available"] is False
    assert "United States" in out["alerts_note"]
    for section in ("flood", "drought", "avalanche"):
        assert out[section]["available"] is False
        assert out[section]["level"] is None
        assert "United States" in out[section]["note"]
    # Global sources still work.
    assert out["earthquakes"]["available"] and out["snow_wind"]["available"]
    assert out["space_weather"]["available"]


def test_pipeline_one_source_down_keeps_the_rest():
    out = run_pipeline(*DENVER, fail=("earthquake.usgs.gov", "usdmdataservices"))
    assert out["earthquakes"]["available"] is False
    assert "did not respond" in out["earthquakes"]["note"]
    assert out["drought"]["available"] is False
    assert out["flood"]["available"] is True
    assert out["snow_wind"]["available"] is True


def test_pipeline_nws_down_is_not_reported_as_no_floods():
    out = run_pipeline(*DENVER, fail=("api.weather.gov",))
    assert out["in_us"] is True
    assert out["alerts_available"] is False
    assert out["flood"]["available"] is False and out["flood"]["level"] is None


def test_results_are_cached_per_location():
    calls = {"n": 0}
    base = make_transport(*DENVER)

    def counting(request):
        calls["n"] += 1
        return base.handle_request(request)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(counting),
                                     headers={"User-Agent": nh.USER_AGENT}) as client:
            await nh.get_natural_hazards(*DENVER, client=client)
            first = calls["n"]
            await nh.get_natural_hazards(*DENVER, client=client)
            return first, calls["n"]

    first, second = asyncio.run(go())
    assert first > 0 and second == first


# --- endpoint --------------------------------------------------------------

def _user():
    now = datetime.utcnow()
    return User(id="user-a", email="a@example.com", subscription_tier="free", created_at=now, updated_at=now)


@pytest.fixture
def client():
    return TestClient(app)


def test_hazards_endpoint_requires_login(client):
    assert client.get("/api/v1/air-quality/hazards", params={"lat": 1, "lon": 1}).status_code in (401, 403)


def test_hazards_endpoint_validates_coordinates(client):
    app.dependency_overrides[auth_utils.get_current_user] = _user
    try:
        assert client.get("/api/v1/air-quality/hazards", params={"lat": 120, "lon": 0}).status_code == 422
    finally:
        app.dependency_overrides.pop(auth_utils.get_current_user, None)


def test_hazards_endpoint_returns_service_result(client):
    app.dependency_overrides[auth_utils.get_current_user] = _user
    try:
        with patch("services.natural_hazards.get_natural_hazards",
                   new=AsyncMock(return_value={"in_us": True, "earthquakes": {"available": True}})) as mock:
            resp = client.get("/api/v1/air-quality/hazards", params={"lat": 39.74, "lon": -104.99})
        assert resp.status_code == 200
        assert resp.json()["in_us"] is True
        mock.assert_awaited_once_with(39.74, -104.99)
    finally:
        app.dependency_overrides.pop(auth_utils.get_current_user, None)
