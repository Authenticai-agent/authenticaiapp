"""Tests for pollen, window advice, wildfire smoke and radon.

No test reaches the network.
"""
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from main import app
from models.schemas import User
from services import air_outlook as ao
from services import natural_hazards as nh
from services import radon
from services import smoke
from utils import auth_utils

from tests.test_natural_hazards import DENVER, LONDON, make_transport

NOW = datetime(2026, 12, 6, 14, 30, tzinfo=timezone.utc)  # 14:30 UTC = 15:30 in Paris


def hourly(start_day="2026-12-06", **series):
    times = [f"{start_day}T{h:02d}:00" for h in range(24)] + [f"2026-12-07T{h:02d}:00" for h in range(24)]
    out = {"time": times}
    for name, values in series.items():
        out[name] = values if isinstance(values, list) else [values] * 48
    return {"utc_offset_seconds": 3600, "hourly": out}


# --- pollen ----------------------------------------------------------------

def test_pollen_levels_follow_nab_scale():
    assert ao.pollen_level("grass", None) == 0
    assert ao.pollen_level("grass", 0) == 0
    assert ao.pollen_level("grass", 4) == 1
    assert ao.pollen_level("grass", 5) == 2
    assert ao.pollen_level("grass", 20) == 3
    assert ao.pollen_level("grass", 250) == 4
    assert ao.pollen_level("tree", 89) == 2
    assert ao.pollen_level("weed", 60) == 3


def test_pollen_uses_todays_peak_and_groups_species():
    birch = [0.0] * 48
    birch[10] = 120.0          # today's peak: high for trees
    birch[30] = 5000.0         # tomorrow, must be ignored
    data = hourly(birch_pollen=birch, grass_pollen=6.0, alder_pollen=0.0, olive_pollen=0.0,
                  mugwort_pollen=0.0, ragweed_pollen=0.0)
    out = ao.parse_pollen(data, now=NOW)
    assert out["available"] is True
    assert out["tree"] == 3 and out["grass"] == 2 and out["weed"] == 0
    assert out["overall_risk"] == "high"
    birch_row = next(s for s in out["species"] if s["name"] == "Birch")
    assert birch_row["grains_per_m3"] == 120.0 and birch_row["level"] == "high"


def test_pollen_outside_europe_says_unavailable_instead_of_guessing():
    data = hourly(**{v: None for v in ao.POLLEN_SPECIES})
    out = ao.parse_pollen(data, now=NOW)
    assert out["available"] is False
    assert out["tree"] is None and out["overall_risk"] is None
    assert "Europe" in out["note"]


# --- window advice ---------------------------------------------------------

def test_rate_hour():
    assert ao.rate_hour(30, 1, 18, 0) == ("good", None)
    assert ao.rate_hour(75, None, 18, 0) == ("fair", "outdoor air is only moderate")
    assert ao.rate_hour(160, 1, 18, 0)[0] == "closed"
    assert ao.rate_hour(30, 4, 18, 0) == ("closed", "pollen is very high")
    assert ao.rate_hour(30, None, -3, 0) == ("closed", "it is too cold outside")
    assert ao.rate_hour(30, None, 18, 2.5) == ("closed", "it is raining")


def test_window_advice_open_now_until_conditions_change():
    temp = [18.0] * 48
    temp[19] = 3.0  # 7pm local turns cold
    wx = hourly(temperature_2m=temp, precipitation=0.0)
    aq = hourly(us_aqi=25, pm2_5=4.0, **{v: None for v in ao.POLLEN_SPECIES})
    out = ao.build_window_advice(aq, wx, now=NOW)
    assert out["available"] is True
    assert out["verdict"] == "open_now"
    assert out["now"]["time"] == "2026-12-06T15:00"
    assert "until 7pm" in out["message"]
    assert out["pollen_considered"] is False and "Europe" in out["pollen_note"]
    assert len(out["hours"]) == 24


def test_window_advice_keep_closed_then_names_the_next_good_hour():
    aqi = [180] * 48
    for h in range(20, 23):
        aqi[h] = 30
    wx = hourly(temperature_2m=15.0, precipitation=0.0)
    aq = hourly(us_aqi=aqi, pm2_5=60.0)
    out = ao.build_window_advice(aq, wx, now=NOW)
    assert out["verdict"] == "keep_closed"
    assert "outdoor air is unhealthy" in out["message"]
    assert "Open them from 8pm" in out["message"]
    assert out["best_window"]["start"] == "2026-12-06T20:00"
    assert out["best_window"]["hours"] == 3


def test_window_advice_no_good_time():
    wx = hourly(temperature_2m=-10.0, precipitation=0.0)
    aq = hourly(us_aqi=20)
    out = ao.build_window_advice(aq, wx, now=NOW)
    assert out["verdict"] == "keep_closed"
    assert out["best_window"] is None
    assert "No better time" in out["message"]


def test_window_advice_when_forecast_is_down():
    async def go():
        transport = httpx.MockTransport(lambda r: httpx.Response(503))
        async with httpx.AsyncClient(transport=transport) as client:
            return await ao.get_window_advice(client, 48.85, 2.35)
    ao.clear_cache()
    out = asyncio.run(go())
    assert out["available"] is False and "did not respond" in out["note"]


# --- smoke -----------------------------------------------------------------

def _kml_square(lat, lon, half, density):
    pts = [(lon - half, lat - half), (lon + half, lat - half), (lon + half, lat + half),
           (lon - half, lat + half), (lon - half, lat - half)]
    coords = " ".join(f"{x},{y},0" for x, y in pts)
    return f"""
      <Placemark>
        <description><![CDATA[<div>Start Time: 2026340 1300UTC<br>End Time: 2026340 1600UTC<br>Density: {density}<br>Satellite: GOES-EAST</div>]]></description>
        <styleUrl>#Smoke_{density}_style</styleUrl>
        <Polygon><outerBoundaryIs><LinearRing><coordinates>{coords}</coordinates></LinearRing></outerBoundaryIs></Polygon>
      </Placemark>"""


def hms_kml(*plumes):
    body = "".join(_kml_square(*p) for p in plumes)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>HMS Smoke Mapping-20261206</name>
<Folder><name>Smoke</name>{body}</Folder></Document></kml>"""


@pytest.fixture(autouse=True)
def _fresh_caches():
    smoke.clear_cache()
    ao.clear_cache()
    nh.clear_cache()
    yield
    smoke.clear_cache()
    ao.clear_cache()
    nh.clear_cache()


def test_parse_hms_kml():
    plumes = smoke.parse_hms_kml(hms_kml((39.7, -105.0, 1.0, "Heavy"), (45.0, -90.0, 0.5, "Light")))
    assert [p["density"] for p in plumes] == ["Heavy", "Light"]
    assert plumes[0]["start"] == "2026-12-06T13:00:00+00:00"
    assert plumes[0]["rings"][0][0] == [-106.0, 38.7]


def test_smoke_overhead_picks_the_heaviest_plume():
    hms = {"date": "2026-12-06", "plumes": smoke.parse_hms_kml(hms_kml(
        (39.7, -105.0, 2.0, "Light"), (39.7, -105.0, 0.5, "Heavy")))}
    out = smoke.build_smoke(hms, *DENVER)
    assert out["overhead"] == "Heavy" and out["level"] == "high"
    assert "high above the ground" in out["note"]


def test_smoke_nearby_but_not_overhead():
    hms = {"date": "2026-12-06", "plumes": smoke.parse_hms_kml(hms_kml((40.5, -105.0, 0.3, "Medium")))}
    out = smoke.build_smoke(hms, *DENVER)
    assert out["level"] == "none" and out["overhead"] is None
    assert out["nearby_density"] == "Medium" and 0 < out["nearby_km"] <= smoke.NEARBY_KM


def test_smoke_outside_north_america():
    out = smoke.build_smoke({"date": "2026-12-06", "plumes": []}, *LONDON)
    assert out["available"] is False and "North America" in out["note"]


def test_fetch_hms_falls_back_to_yesterday():
    asked = []

    def handler(request):
        asked.append(request.url.path)
        if request.url.path.endswith("hms_smoke20261206.kml"):
            return httpx.Response(404)
        return httpx.Response(200, text=hms_kml((39.7, -105.0, 1.0, "Medium")))

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await smoke.fetch_hms(client, now=NOW)

    out = asyncio.run(go())
    assert out["date"] == "2026-12-05" and len(out["plumes"]) == 1
    assert asked[0].endswith("/KML/2026/12/hms_smoke20261206.kml")


def test_plumes_near_trims_far_plumes_and_long_rings():
    hms = {"plumes": smoke.parse_hms_kml(hms_kml((39.7, -105.0, 1.0, "Light"), (60.0, -150.0, 1.0, "Heavy")))}
    hms["plumes"][0]["rings"][0] = [[-105.0 + i / 1000, 39.7] for i in range(500)]
    near = smoke.plumes_near(hms, *DENVER)
    assert len(near) == 1 and len(near[0]["rings"][0]) <= 81


# --- radon -----------------------------------------------------------------

ZONES = {"08031": 1, "06037": 2, "12086": 3}


def test_radon_zone_lookup():
    out = radon.build_radon({"fips": "08031", "name": "Denver County"}, True, zones=ZONES)
    assert out["available"] and out["zone"] == 1 and out["level"] == "high"
    assert "4 pCi/L" in out["meaning"] and out["test_kit_url"].startswith("https://www.epa.gov/")
    assert radon.build_radon({"fips": "12086", "name": "Miami-Dade"}, True, zones=ZONES)["level"] == "low"


def test_radon_outside_us_and_unknown_county():
    assert "United States" in radon.build_radon(None, False, zones=ZONES)["note"]
    missing = radon.build_radon({"fips": "99999", "name": "Nowhere"}, True, zones=ZONES)
    assert missing["available"] is False and missing["test_kit_url"]


def test_load_zones_missing_file_is_empty(tmp_path):
    radon.load_zones.cache_clear()
    assert radon.load_zones(str(tmp_path / "nope.json")) == {}
    f = tmp_path / "z.json"
    f.write_text('{"zones": {"8031": 1, "06037": "2", "1": 9}}')
    assert radon.load_zones(str(f)) == {"08031": 1, "06037": 2}
    radon.load_zones.cache_clear()


# --- hazards pipeline ------------------------------------------------------

def _transport_with_hms(lat, lon, kml, **kw):
    base = make_transport(lat, lon, **kw)

    def handler(request):
        if request.url.host == "satepsanone.nesdis.noaa.gov":
            return httpx.Response(200, text=kml)
        return base.handle_request(request)
    return httpx.MockTransport(handler)


def test_pipeline_adds_smoke_and_radon():
    async def go():
        transport = _transport_with_hms(*DENVER, hms_kml((39.7, -105.0, 1.0, "Medium")))
        async with httpx.AsyncClient(transport=transport, headers={"User-Agent": nh.USER_AGENT}) as client:
            return await nh.get_natural_hazards(*DENVER, client=client)

    with patch.object(radon, "load_zones", return_value=ZONES):
        out = asyncio.run(go())
    assert out["smoke"]["overhead"] == "Medium" and out["smoke"]["level"] == "moderate"
    assert out["radon"]["zone"] == 1
    assert out["earthquakes"]["recent"][0]["lat"] is not None


def test_pipeline_outside_us_skips_smoke_and_radon():
    async def go():
        transport = _transport_with_hms(*LONDON, hms_kml(), in_us=False)
        async with httpx.AsyncClient(transport=transport, headers={"User-Agent": nh.USER_AGENT}) as client:
            return await nh.get_natural_hazards(*LONDON, client=client)

    out = asyncio.run(go())
    assert out["smoke"]["available"] is False and "North America" in out["smoke"]["note"]
    assert out["radon"]["available"] is False and "United States" in out["radon"]["note"]


# --- endpoints -------------------------------------------------------------

def _user():
    now = datetime.utcnow()
    return User(id="user-a", email="a@example.com", subscription_tier="free", created_at=now, updated_at=now)


@pytest.fixture
def client():
    app.dependency_overrides[auth_utils.get_current_user] = _user
    yield TestClient(app)
    app.dependency_overrides.pop(auth_utils.get_current_user, None)


def test_window_advice_endpoint(client):
    with patch("services.air_outlook.get_window_advice",
               new=AsyncMock(return_value={"available": True, "verdict": "open_now"})):
        resp = client.get("/api/v1/air-quality/window-advice", params={"lat": 48.85, "lon": 2.35})
    assert resp.status_code == 200 and resp.json()["verdict"] == "open_now"


def test_window_advice_endpoint_requires_login():
    assert TestClient(app).get("/api/v1/air-quality/window-advice",
                               params={"lat": 1, "lon": 1}).status_code in (401, 403)


def test_smoke_map_endpoint_outside_coverage(client):
    resp = client.get("/api/v1/air-quality/smoke-map", params={"lat": 51.5, "lon": -0.12})
    assert resp.status_code == 200
    assert resp.json()["available"] is False and resp.json()["plumes"] == []


def test_smoke_map_endpoint_returns_plumes(client):
    hms = {"date": "2026-12-06", "plumes": smoke.parse_hms_kml(hms_kml((39.7, -105.0, 1.0, "Heavy")))}
    with patch("services.smoke.fetch_hms", new=AsyncMock(return_value=hms)):
        resp = client.get("/api/v1/air-quality/smoke-map", params={"lat": 39.74, "lon": -104.99})
    body = resp.json()
    assert body["available"] is True and body["map_date"] == "2026-12-06"
    assert body["plumes"][0]["density"] == "Heavy"


# --- US pollen (Google) ----------------------------------------------------

from services import us_pollen  # noqa: E402

GOOGLE_SAMPLE = {
    "regionCode": "US",
    "dailyInfo": [{
        "date": {"year": 2026, "month": 4, "day": 10},
        "pollenTypeInfo": [
            {"code": "TREE", "indexInfo": {"code": "UPI", "value": 4, "category": "High"},
             "healthRecommendations": ["Keep windows closed.", "Shower after being outside."]},
            {"code": "GRASS", "indexInfo": {"code": "UPI", "value": 2, "category": "Low"}},
            {"code": "WEED", "inSeason": False},
        ],
        "plantInfo": [
            {"code": "OAK", "displayName": "Oak", "indexInfo": {"code": "UPI", "value": 4, "category": "High"}},
            {"code": "GRAMINALES", "displayName": "Grasses", "indexInfo": {"code": "UPI", "value": 2, "category": "Low"}},
            {"code": "RAGWEED", "displayName": "Ragweed"},
        ],
    }],
}


def test_google_pollen_maps_upi_to_app_scale():
    out = us_pollen.parse_google_pollen(GOOGLE_SAMPLE)
    assert out["available"] is True
    assert out["tree"] == 3 and out["grass"] == 1 and out["weed"] == 0
    assert out["overall_risk"] == "high"
    assert out["forecast_date"] == "2026-04-10"
    assert [s["name"] for s in out["species"]] == ["Oak", "Grasses"]  # ragweed has no index
    assert out["species"][1]["group"] == "grass"
    assert out["advice"] == ["Keep windows closed.", "Shower after being outside."]
    assert out["source"] == "Includes pollen data from Google"


def _google(handler, monkeypatch, key="test-key"):
    if key:
        monkeypatch.setenv("GOOGLE_POLLEN_API_KEY", key)
    else:
        monkeypatch.delenv("GOOGLE_POLLEN_API_KEY", raising=False)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            return await us_pollen.get_google_pollen(client, 39.74, -104.99)
    return asyncio.run(go())


def test_google_pollen_request_and_no_key(monkeypatch):
    seen = {}

    def handler(request):
        seen.update(request.url.params)
        return httpx.Response(200, json=GOOGLE_SAMPLE)

    assert _google(handler, monkeypatch)["available"] is True
    assert seen["key"] == "test-key" and seen["days"] == "1" and seen["location.latitude"] == "39.74"
    out = _google(handler, monkeypatch, key=None)
    assert out["available"] is False and "key is not set" in out["note"]


def test_google_pollen_quota_used_up_and_errors(monkeypatch):
    out = _google(lambda r: httpx.Response(429), monkeypatch)
    assert out["available"] is False and out["quota_exhausted"] is True and "free limit" in out["note"]
    assert "not published" in _google(lambda r: httpx.Response(400), monkeypatch)["note"]
    assert "did not respond" in _google(lambda r: httpx.Response(500), monkeypatch)["note"]


def test_pollen_endpoint_prefers_europe_then_google(client):
    europe = {"available": True, "source": "Open-Meteo (CAMS European pollen forecast)"}
    google = {"available": True, "source": "Includes pollen data from Google"}
    with patch("services.air_outlook.get_pollen", new=AsyncMock(return_value=europe)), \
         patch("services.us_pollen.get_google_pollen", new=AsyncMock(return_value=google)) as g:
        body = client.get("/api/v1/air-quality/pollen", params={"lat": 48.85, "lon": 2.35}).json()
    assert body["source"].startswith("Open-Meteo") and g.await_count == 0

    with patch("services.air_outlook.get_pollen", new=AsyncMock(return_value={"available": False})), \
         patch("services.us_pollen.get_google_pollen", new=AsyncMock(return_value=google)) as g:
        body = client.get("/api/v1/air-quality/pollen", params={"lat": 39.74, "lon": -104.99}).json()
    assert body["source"] == "Includes pollen data from Google" and g.await_count == 1
