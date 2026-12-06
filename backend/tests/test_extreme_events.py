"""Tests for hurricanes, tornadoes, tsunamis, volcanoes and heat/cold.

No network: feeds are answered by httpx.MockTransport with small samples
shaped like the real ones.
"""
import asyncio
from datetime import datetime, timedelta, timezone

import httpx
import pytest

from services import extreme_events as ee
from services import natural_hazards as nh
from tests.test_natural_hazards import DENVER, LONDON, make_transport


@pytest.fixture(autouse=True)
def _fresh_cache():
    nh.clear_cache()
    yield
    nh.clear_cache()


def _iso(hours_ago: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def _square(lat, lon, half=1.0):
    return [[[lon - half, lat - half], [lon + half, lat - half], [lon + half, lat + half],
             [lon - half, lat + half], [lon - half, lat - half]]]


def gdacs_sample(lat, lon):
    return {"features": [
        {"properties": {"eventtype": "TC", "name": "Tropical Cyclone NEAR-26", "alertlevel": "Orange",
                        "iscurrent": "true", "severitydata": {"severitytext": "Tropical Cyclone (maximum wind speed of 180 km/h)"},
                        "url": {"report": "https://www.gdacs.org/report.aspx?eventid=1"}},
         "geometry": {"type": "Point", "coordinates": [lon + 5, lat]}},
        {"properties": {"eventtype": "TC", "name": "Tropical Cyclone FAR-26", "alertlevel": "Red", "iscurrent": "true"},
         "geometry": {"type": "Point", "coordinates": [lon + 90, 0]}},
        {"properties": {"eventtype": "TC", "name": "Tropical Cyclone OLD-26", "alertlevel": "Red", "iscurrent": "false"},
         "geometry": {"type": "Point", "coordinates": [lon, lat]}},
        {"properties": {"eventtype": "VO", "name": "Volcano Example", "alertlevel": "Green", "iscurrent": "true"},
         "geometry": {"type": "Point", "coordinates": [lon + 1, lat]}},
    ]}


USGS_VOLCANOES = [
    {"vName": "Kilauea", "lat": 19.421, "long": -155.287, "alertLevel": "ADVISORY", "colorCode": "YELLOW",
     "noticeSynopsis": "Eruption paused."},
]


def tsunami_feed(lat, lon, category="Warning", hours_ago=1):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom" xmlns:geo="http://www.w3.org/2003/01/geo/wgs84_pos#">
  <entry>
    <title>OFF COAST EXAMPLE</title>
    <updated>{_iso(hours_ago)}</updated>
    <geo:lat>{lat + 3}</geo:lat><geo:long>{lon}</geo:long>
    <summary type="xhtml"><div xmlns="http://www.w3.org/1999/xhtml">
      <strong>Category:</strong> {category}<br/><strong>Preliminary Magnitude: </strong>7.9(Mwp)<br/>
    </div></summary>
  </entry>
</feed>"""


def spc_layers(lat, lon):
    torn = {"features": [
        {"properties": {"LABEL": "0.02"}, "geometry": {"type": "Polygon", "coordinates": _square(lat, lon, 3)}},
        {"properties": {"LABEL": "0.10"}, "geometry": {"type": "Polygon", "coordinates": _square(lat, lon, 1)}},
        {"properties": {"LABEL": "SIGN"}, "geometry": {"type": "Polygon", "coordinates": _square(lat, lon, 1)}},
        {"properties": {"LABEL": "0.30"}, "geometry": {"type": "Polygon", "coordinates": _square(0, 0, 1)}},
    ]}
    cat = {"features": [
        {"properties": {"LABEL": "TSTM", "LABEL2": "General Thunderstorms Risk"},
         "geometry": {"type": "Polygon", "coordinates": _square(lat, lon, 3)}},
        {"properties": {"LABEL": "ENH", "LABEL2": "Enhanced Risk"},
         "geometry": {"type": "MultiPolygon", "coordinates": [_square(lat, lon, 1)]}},
    ]}
    return torn, cat


def run(lat, lon, in_us=True, fail=(), nws_events=None, open_meteo=None):
    base = make_transport(lat, lon, in_us=in_us, fail=fail)
    torn, cat = spc_layers(lat, lon)

    def handler(request):
        host, path = request.url.host, request.url.path
        for key in fail:
            if key in host:
                return httpx.Response(503)
        if host == "www.gdacs.org":
            return httpx.Response(200, json=gdacs_sample(lat, lon))
        if host == "volcanoes.usgs.gov":
            return httpx.Response(200, json=USGS_VOLCANOES)
        if host == "www.tsunami.gov":
            return httpx.Response(200, text=tsunami_feed(lat, lon))
        if host == "www.spc.noaa.gov":
            return httpx.Response(200, json=torn if "torn" in path else cat)
        if host == "api.weather.gov" and nws_events is not None and in_us:
            return httpx.Response(200, json={"features": [{"properties": {"event": e}} for e in nws_events]})
        if host == "api.open-meteo.com" and open_meteo is not None:
            return httpx.Response(200, json=open_meteo)
        return base.handle_request(request)

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler),
                                     headers={"User-Agent": nh.USER_AGENT}) as client:
            return await nh.get_natural_hazards(lat, lon, client=client)
    return asyncio.run(go())


# --- NWS categories ---------------------------------------------------------

@pytest.mark.parametrize("event,category", [
    ("Tornado Warning", "tornado"),
    ("Tornado Watch", "tornado"),
    ("Hurricane Warning", "tropical"),
    ("Tropical Storm Watch", "tropical"),
    ("Storm Surge Warning", "tropical"),
    ("Typhoon Warning", "tropical"),
    ("Tsunami Advisory", "tsunami"),
    ("Excessive Heat Warning", "heat"),
    ("Extreme Heat Warning", "heat"),
    ("Extreme Cold Warning", "cold"),
    ("Wind Chill Advisory", "cold"),
    ("Freeze Warning", "cold"),
    ("Winter Storm Warning", "winter"),
    ("Freezing Rain Advisory", "winter"),
    ("Ashfall Advisory", "volcano"),
    ("High Wind Warning", "wind"),
])
def test_new_alert_categories(event, category):
    assert nh.alert_category(event) == category


# --- parsers ----------------------------------------------------------------

def test_gdacs_keeps_only_current_events():
    events = ee.parse_gdacs(gdacs_sample(*DENVER))
    names = [e["name"] for e in events]
    assert "Tropical Cyclone OLD-26" not in names
    assert len(events) == 3


def test_tropical_nearest_storm_and_level():
    out = ee.build_tropical(ee.parse_gdacs(gdacs_sample(*DENVER)), [], *DENVER)
    assert out["active_worldwide"] == 2
    assert out["nearest"]["name"] == "Tropical Cyclone NEAR-26"
    assert out["nearest"]["distance_km"] < ee.CYCLONE_RADIUS_KM
    assert out["level"] == "high"  # GDACS orange


def test_tropical_no_nearby_storm_is_none():
    out = ee.build_tropical([], [], *DENVER)
    assert out["available"] and out["level"] == "none" and out["nearest"] is None


def test_tornado_probability_picks_highest_area_holding_point():
    torn, cat = spc_layers(*DENVER)
    assert ee.tornado_probability(torn, *DENVER) == 0.10
    assert ee.tornado_probability(torn, 0, 50) == 0       # outside every area
    assert ee.severe_outlook(cat, *DENVER)["code"] == "ENH"
    assert ee.tornado_level_from_probability(0.10) == "high"


def test_tornado_warning_is_severe():
    alerts = nh.parse_nws_alerts({"features": [{"properties": {"event": "Tornado Warning"}}]})
    out = ee.build_tornado({"features": []}, None, alerts, True, *DENVER)
    assert out["level"] == "severe"


def test_tsunami_feed_parsing():
    rows = ee.parse_tsunami_feed(tsunami_feed(*DENVER, category="Information"))
    assert rows[0]["region"] == "OFF COAST EXAMPLE"
    assert rows[0]["category"] == "Information"     # not run together with the next label
    assert rows[0]["magnitude"] == 7.9
    assert rows[0]["level"] == "none"


def test_tsunami_old_or_far_bulletins_ignored():
    old = ee.parse_tsunami_feed(tsunami_feed(*DENVER, hours_ago=72))
    assert ee.build_tsunami(old, [], None, *DENVER)["latest"] is None
    far = ee.parse_tsunami_feed(tsunami_feed(-40, 100))
    assert ee.build_tsunami(far, [], None, *DENVER)["latest"] is None


def test_volcano_within_radius():
    usgs = ee.parse_usgs_volcanoes(USGS_VOLCANOES)
    near = ee.build_volcano([], usgs, [], 19.72, -155.08)   # Hilo
    assert near["nearest"]["name"] == "Kilauea" and near["level"] == "moderate"
    far = ee.build_volcano([], usgs, [], *DENVER)
    assert far["nearest"] is None and far["level"] == "none"


@pytest.mark.parametrize("feels,level", [(20, "none"), (28, "low"), (33, "moderate"), (41, "high"), (53, "severe")])
def test_heat_levels_follow_nws_heat_index(feels, level):
    assert ee.heat_level(feels) == level


@pytest.mark.parametrize("feels,level", [(0, "none"), (-12, "low"), (-20, "moderate"), (-30, "high"), (-45, "severe")])
def test_cold_levels(feels, level):
    assert ee.cold_level(feels) == level


# --- full pipeline ------------------------------------------------------------

HOT = {"current": {}, "daily": {"apparent_temperature_max": [42.0], "apparent_temperature_min": [28.0],
                                "temperature_2m_max": [38.0], "temperature_2m_min": [26.0]}}


def test_pipeline_us_with_tornado_warning_and_heat():
    out = run(*DENVER, nws_events=["Tornado Warning", "Excessive Heat Warning"], open_meteo=HOT)
    assert out["tornado"]["level"] == "severe"
    assert out["tornado"]["probability_pct"] == 10
    assert out["tornado"]["severe_storm_outlook"]["label"] == "Enhanced Risk"
    assert out["temperature"]["heat_level"] == "high"
    assert out["temperature"]["heat_alerts"][0]["event"] == "Excessive Heat Warning"
    assert out["tropical_cyclones"]["nearest"]["name"] == "Tropical Cyclone NEAR-26"
    assert out["tsunami"]["latest"]["category"] == "Warning"
    assert out["tsunami"]["level"] == "severe"
    assert out["volcano"]["available"] is True


def test_pipeline_outside_us_tornado_says_us_only():
    out = run(*LONDON, in_us=False)
    assert out["tornado"]["available"] is False
    assert "United States" in out["tornado"]["note"]
    for section in ("tropical_cyclones", "tsunami", "volcano", "temperature"):
        assert out[section]["available"] is True, section


def test_pipeline_gdacs_down_is_not_reported_as_calm():
    out = run(*LONDON, in_us=False, fail=("gdacs",))
    assert out["tropical_cyclones"]["available"] is False
    assert out["tropical_cyclones"]["level"] is None
    assert out["volcano"]["available"] is True
    assert out["volcano"]["partial"] is True
