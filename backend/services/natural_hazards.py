"""Natural hazards near a location: earthquakes, floods, avalanche, drought,
snow, wind and space weather.

Every source here is free and keyless, and was checked live in December 2026:

- USGS earthquake catalog (global): earthquake.usgs.gov/fdsnws/event/1
- NWS active alerts (US only): api.weather.gov/alerts/active
- US Census geocoder, to find the county (US only): geocoding.geo.census.gov
- US Drought Monitor county statistics (US only): usdmdataservices.unl.edu
- avalanche.org forecast zones (US only): api.avalanche.org/v2/public/products/map-layer
- Open-Meteo forecast (global): api.open-meteo.com/v1/forecast
- NOAA SWPC space weather (global): services.swpc.noaa.gov
- NOAA Hazard Mapping System smoke plumes (North America): see services/smoke.py
- EPA Map of Radon Zones (US counties): see services/radon.py

Each section reports ``available``. When a source does not cover the location
(for example drought outside the US) the section says so in ``note`` instead
of returning a zero that would look like "no hazard".
"""
from __future__ import annotations

import asyncio
import logging
import math
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx

from utils.http_retry import retrying_client

logger = logging.getLogger(__name__)

# api.weather.gov rejects requests without a User-Agent.
USER_AGENT = "AuthenticAI/1.0 (https://authenticai.app)"

USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
NWS_ALERTS_URL = "https://api.weather.gov/alerts/active"
CENSUS_URL = "https://geocoding.geo.census.gov/geocoder/geographies/coordinates"
USDM_URL = "https://usdmdataservices.unl.edu/api/CountyStatistics/GetDroughtSeverityStatisticsByAreaPercent"
AVALANCHE_URL = "https://api.avalanche.org/v2/public/products/map-layer"
# Set OPEN_METEO_URL to use a self-hosted Open-Meteo server.
OPEN_METEO_URL = os.getenv("OPEN_METEO_URL") or "https://api.open-meteo.com/v1/forecast"
SWPC = "https://services.swpc.noaa.gov"

EARTHQUAKE_RADIUS_KM = 300
EARTHQUAKE_DAYS = 7
EARTHQUAKE_MIN_MAG = 2.5

US_ONLY = "Official {what} data is only published for the United States, so it is not available for this location."


# --- small cache -----------------------------------------------------------

_cache: Dict[Any, Tuple[float, Any]] = {}


async def _cached(key: Any, ttl: int, producer: Callable[[], Any]) -> Any:
    hit = _cache.get(key)
    now = time.monotonic()
    if hit and now - hit[0] < ttl:
        return hit[1]
    value = await producer()
    _cache[key] = (now, value)
    return value


def clear_cache() -> None:
    _cache.clear()


# --- helpers ---------------------------------------------------------------

def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _unavailable(note: str, **extra) -> Dict[str, Any]:
    return {"available": False, "level": None, "note": note, **extra}


def _point_in_ring(lon: float, lat: float, ring: List[List[float]]) -> bool:
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if (yi > lat) != (yj > lat):
            x_cross = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < x_cross:
                inside = not inside
        j = i
    return inside


def point_in_geometry(lat: float, lon: float, geometry: Optional[dict]) -> bool:
    """GeoJSON Polygon / MultiPolygon test. Holes are respected."""
    if not geometry:
        return False
    gtype = geometry.get("type")
    coords = geometry.get("coordinates") or []
    polygons = [coords] if gtype == "Polygon" else coords if gtype == "MultiPolygon" else []
    for polygon in polygons:
        if not polygon:
            continue
        if _point_in_ring(lon, lat, polygon[0]) and not any(
            _point_in_ring(lon, lat, hole) for hole in polygon[1:]
        ):
            return True
    return False


# --- earthquakes (USGS, global) --------------------------------------------

def earthquake_level(max_mag: Optional[float]) -> str:
    if max_mag is None:
        return "none"
    if max_mag >= 6:
        return "severe"
    if max_mag >= 5:
        return "high"
    if max_mag >= 4:
        return "moderate"
    return "low"


def parse_earthquakes(geojson: dict, lat: float, lon: float) -> Dict[str, Any]:
    quakes = []
    for f in geojson.get("features") or []:
        props = f.get("properties") or {}
        coords = (f.get("geometry") or {}).get("coordinates") or []
        mag = props.get("mag")
        if mag is None or len(coords) < 2:
            continue
        ms = props.get("time")
        quakes.append({
            "magnitude": round(float(mag), 1),
            "place": props.get("place"),
            "time": datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat() if ms else None,
            "distance_km": round(haversine_km(lat, lon, coords[1], coords[0])),
            "depth_km": round(coords[2], 1) if len(coords) > 2 and coords[2] is not None else None,
            "tsunami": bool(props.get("tsunami")),
            "url": props.get("url"),
            "lat": coords[1],
            "lon": coords[0],
        })
    quakes.sort(key=lambda q: q["time"] or "", reverse=True)
    largest = max(quakes, key=lambda q: q["magnitude"]) if quakes else None
    nearest = min(quakes, key=lambda q: q["distance_km"]) if quakes else None
    return {
        "available": True,
        "radius_km": EARTHQUAKE_RADIUS_KM,
        "days": EARTHQUAKE_DAYS,
        "min_magnitude": EARTHQUAKE_MIN_MAG,
        "count": len(quakes),
        "largest": largest,
        "nearest": nearest,
        "recent": quakes[:5],
        "level": earthquake_level(largest["magnitude"] if largest else None),
        "source": "USGS",
    }


async def fetch_earthquakes(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    start = (datetime.now(timezone.utc) - timedelta(days=EARTHQUAKE_DAYS)).strftime("%Y-%m-%dT%H:%M:%S")
    params = {
        "format": "geojson",
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "maxradiuskm": EARTHQUAKE_RADIUS_KM,
        "minmagnitude": EARTHQUAKE_MIN_MAG,
        "starttime": start,
        "orderby": "time",
        "limit": 200,
    }
    resp = await client.get(USGS_URL, params=params)
    resp.raise_for_status()
    return parse_earthquakes(resp.json(), lat, lon)


# --- NWS alerts (US only) --------------------------------------------------

WINTER_WORDS = ("winter", "blizzard", "snow", "ice storm", "freezing", "sleet")
COLD_WORDS = ("extreme cold", "cold weather", "wind chill", "freeze", "frost", "hard freeze")
TROPICAL_WORDS = ("hurricane", "tropical storm", "typhoon", "storm surge", "tropical depression")


def alert_category(event: str) -> str:
    e = (event or "").lower()
    if "tsunami" in e:
        return "tsunami"
    if "tornado" in e:
        return "tornado"
    if any(w in e for w in TROPICAL_WORDS):
        return "tropical"
    if "volcan" in e or "ashfall" in e:
        return "volcano"
    if "heat" in e:
        return "heat"
    if any(w in e for w in COLD_WORDS):
        return "cold"
    if "flash flood" in e:
        return "flash_flood"
    if "flood" in e:
        return "flood"
    if "avalanche" in e:
        return "avalanche"
    if any(w in e for w in WINTER_WORDS):
        return "winter"
    if "wind" in e:
        return "wind"
    if "drought" in e:
        return "drought"
    return "other"


def alert_level(event: str) -> str:
    """NWS products escalate statement < advisory < watch < warning < emergency."""
    e = (event or "").lower()
    if "emergency" in e:
        return "severe"
    if "warning" in e:
        return "high"
    if "watch" in e:
        return "moderate"
    return "low"


_LEVEL_RANK = {None: -1, "none": 0, "low": 1, "moderate": 2, "high": 3, "severe": 4}


def worst_level(levels) -> str:
    worst = "none"
    for lvl in levels:
        if _LEVEL_RANK.get(lvl, -1) > _LEVEL_RANK[worst]:
            worst = lvl
    return worst


def parse_nws_alerts(geojson: dict) -> List[Dict[str, Any]]:
    alerts = []
    for f in geojson.get("features") or []:
        p = f.get("properties") or {}
        event = p.get("event") or ""
        alerts.append({
            "event": event,
            "category": alert_category(event),
            "level": alert_level(event),
            "severity": p.get("severity"),
            "headline": p.get("headline"),
            "instruction": p.get("instruction"),
            "onset": p.get("onset") or p.get("effective"),
            "expires": p.get("ends") or p.get("expires"),
            "sender": p.get("senderName"),
        })
    alerts.sort(key=lambda a: _LEVEL_RANK[a["level"]], reverse=True)
    return alerts


async def fetch_nws_alerts(client: httpx.AsyncClient, lat: float, lon: float) -> Optional[List[Dict[str, Any]]]:
    """Returns None when the point is outside NWS coverage (the API answers 400)."""
    resp = await client.get(
        NWS_ALERTS_URL,
        params={"point": f"{round(lat, 4)},{round(lon, 4)}"},
        headers={"Accept": "application/geo+json"},
    )
    if resp.status_code in (400, 404):
        return None
    resp.raise_for_status()
    return parse_nws_alerts(resp.json())


# --- county lookup (US only) -----------------------------------------------

async def fetch_county(client: httpx.AsyncClient, lat: float, lon: float) -> Optional[Dict[str, str]]:
    """Returns {'fips', 'name', 'state_fips'} or None when the point is not in a US county."""
    params = {
        "x": round(lon, 5),
        "y": round(lat, 5),
        "benchmark": "Public_AR_Current",
        "vintage": "Current_Current",
        "layers": "Counties",
        "format": "json",
    }
    resp = await client.get(CENSUS_URL, params=params)
    resp.raise_for_status()
    counties = ((resp.json().get("result") or {}).get("geographies") or {}).get("Counties") or []
    if not counties:
        return None
    c = counties[0]
    return {"fips": c.get("GEOID"), "name": c.get("NAME"), "state_fips": c.get("STATE")}


# --- drought (US Drought Monitor) ------------------------------------------

DROUGHT_CATEGORIES = [
    ("d4", "D4", "Exceptional drought", "severe"),
    ("d3", "D3", "Extreme drought", "severe"),
    ("d2", "D2", "Severe drought", "high"),
    ("d1", "D1", "Moderate drought", "moderate"),
    ("d0", "D0", "Abnormally dry", "low"),
]


def parse_drought(rows: List[dict], county_name: Optional[str] = None) -> Dict[str, Any]:
    """USDM statisticsType=1 gives cumulative percent of county area at each
    category or worse (d1 = % of area in D1, D2, D3 or D4). We report the worst
    category that covers at least half of the county."""
    if not rows:
        return _unavailable("The US Drought Monitor has no recent map for this county.")
    latest = max(rows, key=lambda r: r.get("mapDate") or "")
    category, label, level = None, "No drought", "none"
    for key, code, text, lvl in DROUGHT_CATEGORIES:
        if (latest.get(key) or 0) >= 50:
            category, label, level = code, text, lvl
            break
    return {
        "available": True,
        "category": category,
        "label": label,
        "level": level,
        "percent_area_in_drought": round(float(latest.get("d1") or 0), 1),
        "percent_area_abnormally_dry_or_worse": round(float(latest.get("d0") or 0), 1),
        "county": county_name or latest.get("county"),
        "state": latest.get("state"),
        "map_date": (latest.get("mapDate") or "")[:10] or None,
        "source": "US Drought Monitor",
    }


async def fetch_drought(client: httpx.AsyncClient, county: Optional[Dict[str, str]]) -> Dict[str, Any]:
    if not county:
        return _unavailable(US_ONLY.format(what="drought"), coverage="us_only")
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=21)
    params = {
        "aoi": county["fips"],
        "startdate": start.strftime("%m/%d/%Y"),
        "enddate": end.strftime("%m/%d/%Y"),
        "statisticsType": 1,
    }
    resp = await client.get(USDM_URL, params=params, headers={"Accept": "application/json"})
    resp.raise_for_status()
    return parse_drought(resp.json(), county.get("name"))


# --- avalanche (avalanche.org) ---------------------------------------------

AVALANCHE_LEVELS = {1: "low", 2: "moderate", 3: "high", 4: "severe", 5: "severe"}
AVALANCHE_NAMES = {1: "Low", 2: "Moderate", 3: "Considerable", 4: "High", 5: "Extreme"}


def find_avalanche_zone(layer: dict, lat: float, lon: float) -> Optional[Dict[str, Any]]:
    for f in layer.get("features") or []:
        if point_in_geometry(lat, lon, f.get("geometry")):
            p = f.get("properties") or {}
            danger_level = p.get("danger_level")
            rated = isinstance(danger_level, int) and danger_level >= 1
            return {
                "zone": p.get("name"),
                "center": p.get("center"),
                "danger_level": danger_level if rated else None,
                "danger": AVALANCHE_NAMES.get(danger_level) if rated else None,
                "level": AVALANCHE_LEVELS.get(danger_level, "none") if rated else None,
                "travel_advice": p.get("travel_advice"),
                "off_season": bool(p.get("off_season")),
                "link": p.get("link"),
                "valid_until": p.get("end_date"),
            }
    return None


async def fetch_avalanche_layer(client: httpx.AsyncClient) -> dict:
    async def produce():
        resp = await client.get(AVALANCHE_URL)
        resp.raise_for_status()
        return resp.json()
    return await _cached("avalanche_layer", 1800, produce)


def build_avalanche(zone: Optional[dict], alerts: Optional[List[dict]], in_us: Optional[bool]) -> Dict[str, Any]:
    av_alerts = [a for a in (alerts or []) if a["category"] == "avalanche"]
    alert_level_ = worst_level(a["level"] for a in av_alerts)
    if zone:
        if zone["off_season"] or zone["level"] is None:
            return {"available": True, "in_forecast_zone": True, **zone,
                    "level": alert_level_ if av_alerts else None, "alerts": av_alerts,
                    "note": "This forecast zone has no danger rating right now (often outside the snow season).",
                    "source": "avalanche.org"}
        return {"available": True, "in_forecast_zone": True, **zone,
                "level": worst_level([zone["level"], alert_level_]),
                "alerts": av_alerts, "source": "avalanche.org"}
    if in_us is False:
        return _unavailable(US_ONLY.format(what="avalanche forecast"), coverage="us_only")
    return {
        "available": True,
        "in_forecast_zone": False,
        "level": alert_level_,
        "alerts": av_alerts,
        "note": "This location is outside every US avalanche forecast zone.",
        "source": "avalanche.org",
    }


# --- floods (NWS) ----------------------------------------------------------

def build_flood(alerts: Optional[List[dict]]) -> Dict[str, Any]:
    if alerts is None:
        return _unavailable(US_ONLY.format(what="flood warning"), coverage="us_only")
    floods = [a for a in alerts if a["category"] == "flood"]
    flash = [a for a in alerts if a["category"] == "flash_flood"]
    level = worst_level([a["level"] for a in floods] + [a["level"] for a in flash])
    # A flash flood warning is the most urgent flood product NWS issues.
    if any(a["level"] in ("high", "severe") for a in flash):
        level = "severe"
    return {
        "available": True,
        "level": level,
        "flood_alerts": floods,
        "flash_flood_alerts": flash,
        "source": "National Weather Service",
    }


# --- snow, wind, rain (Open-Meteo, global) ---------------------------------

def wind_level(gust_ms: Optional[float]) -> Optional[str]:
    """Thresholds follow NWS: Wind Advisory for gusts of 46+ mph (20.6 m/s),
    High Wind Warning for 58+ mph (25.9 m/s)."""
    if gust_ms is None:
        return None
    if gust_ms >= 25.9:
        return "severe"
    if gust_ms >= 20.6:
        return "high"
    if gust_ms >= 10.8:
        return "moderate"
    return "low"


def snow_level(snowfall_cm_24h: Optional[float]) -> Optional[str]:
    if snowfall_cm_24h is None:
        return None
    if snowfall_cm_24h >= 30:
        return "severe"
    if snowfall_cm_24h >= 15:
        return "high"
    if snowfall_cm_24h >= 5:
        return "moderate"
    if snowfall_cm_24h > 0:
        return "low"
    return "none"


def _first(values: Optional[list]) -> Optional[float]:
    return values[0] if values else None


def parse_open_meteo(data: dict) -> Dict[str, Any]:
    current = data.get("current") or {}
    daily = data.get("daily") or {}
    snow_depth_m = current.get("snow_depth")
    snowfall = daily.get("snowfall_sum") or []
    snowfall_today = _first(snowfall)
    gust_today = _first(daily.get("wind_gusts_10m_max"))
    return {
        "available": True,
        "snow_depth_cm": round(snow_depth_m * 100, 1) if snow_depth_m is not None else None,
        "snowfall_today_cm": snowfall_today,
        "snowfall_next_48h_cm": round(sum(v or 0 for v in snowfall[:2]), 1) if snowfall else None,
        "rain_today_mm": _first(daily.get("rain_sum")),
        "precipitation_today_mm": _first(daily.get("precipitation_sum")),
        "wind_speed_ms": current.get("wind_speed_10m"),
        "wind_gust_ms": current.get("wind_gusts_10m"),
        "wind_gust_max_today_ms": gust_today,
        "wind_direction_deg": current.get("wind_direction_10m"),
        "feels_like_max_today_c": _first(daily.get("apparent_temperature_max")),
        "feels_like_min_today_c": _first(daily.get("apparent_temperature_min")),
        "temp_max_today_c": _first(daily.get("temperature_2m_max")),
        "temp_min_today_c": _first(daily.get("temperature_2m_min")),
        "snow_level": snow_level(snowfall_today),
        "wind_level": wind_level(gust_today),
        "source": "Open-Meteo",
    }


async def fetch_open_meteo(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    params = {
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "current": "snow_depth,wind_speed_10m,wind_gusts_10m,wind_direction_10m",
        "daily": "snowfall_sum,rain_sum,precipitation_sum,wind_gusts_10m_max,"
                 "apparent_temperature_max,apparent_temperature_min,temperature_2m_max,temperature_2m_min",
        "wind_speed_unit": "ms",
        "timezone": "auto",
        "forecast_days": 2,
    }
    resp = await client.get(OPEN_METEO_URL, params=params)
    resp.raise_for_status()
    return parse_open_meteo(resp.json())


def build_snow_wind(weather: Dict[str, Any], alerts: Optional[List[dict]]) -> Dict[str, Any]:
    winter = [a for a in (alerts or []) if a["category"] == "winter"]
    wind = [a for a in (alerts or []) if a["category"] == "wind"]
    out = dict(weather)
    out["winter_alerts"] = winter
    out["wind_alerts"] = wind
    if weather.get("available"):
        out["snow_level"] = worst_level([weather.get("snow_level")] + [a["level"] for a in winter])
        out["wind_level"] = worst_level([weather.get("wind_level")] + [a["level"] for a in wind])
        out["level"] = worst_level([out["snow_level"], out["wind_level"]])
    return out


# --- space weather (NOAA SWPC, global) -------------------------------------

def flare_rank(flare_class: Optional[str]) -> float:
    """Order GOES X-ray classes: A < B < C < M < X, each a tenfold step."""
    if not flare_class:
        return -1.0
    letters = "ABCMX"
    letter = flare_class[0].upper()
    if letter not in letters:
        return -1.0
    try:
        number = float(flare_class[1:] or 1)
    except ValueError:
        number = 1.0
    return letters.index(letter) * 10 + min(number, 9.99)


def kp_storm_level(kp: Optional[float]) -> Optional[str]:
    """NOAA G-scale: Kp 5 = G1 minor, 6 = G2 moderate, 7 = G3 strong, 8+ = G4/G5 severe."""
    if kp is None:
        return None
    if kp >= 8:
        return "severe"
    if kp >= 7:
        return "strong"
    if kp >= 6:
        return "moderate"
    if kp >= 5:
        return "minor"
    if kp >= 4:
        return "unsettled"
    return "quiet"


def parse_space_weather(scales: Optional[dict], flares: Optional[list], kp: Optional[list],
                        wind: Optional[list], mag: Optional[list]) -> Dict[str, Any]:
    now = (scales or {}).get("0") or {}

    def scale(key):
        s = now.get(key) or {}
        value = s.get("Scale")
        return {"scale": f"{key}{value}" if value not in (None, "") else None, "text": s.get("Text")}

    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M")
    flares = flares or []
    last_24h = [f for f in flares if (f.get("max_time") or "") >= cutoff]
    strongest = max(last_24h, key=lambda f: flare_rank(f.get("max_class")), default=None)
    latest = max(flares, key=lambda f: f.get("max_time") or "", default=None)

    kp_latest = kp[-1] if kp else {}
    kp_value = kp_latest.get("estimated_kp", kp_latest.get("kp_index"))
    wind_latest = wind[0] if wind else {}
    mag_latest = mag[0] if mag else {}

    return {
        "available": bool(now or flares or kp),
        "radio_blackout": scale("R"),
        "solar_radiation_storm": scale("S"),
        "geomagnetic_storm": scale("G"),
        "kp_index": kp_value,
        "storm_level": kp_storm_level(kp_value),
        "strongest_flare_24h": {"class": strongest.get("max_class"), "time": strongest.get("max_time")} if strongest else None,
        "latest_flare": {"class": latest.get("max_class"), "time": latest.get("max_time")} if latest else None,
        "flares_24h": len(last_24h),
        "solar_wind_speed_kms": wind_latest.get("proton_speed"),
        "magnetic_field_bt_nt": mag_latest.get("bt"),
        "magnetic_field_bz_nt": mag_latest.get("bz_gsm"),
        "source": "NOAA Space Weather Prediction Center",
    }


async def fetch_space_weather(client: httpx.AsyncClient) -> Dict[str, Any]:
    async def get(path):
        try:
            resp = await client.get(SWPC + path)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.warning("SWPC %s unavailable: %s", path, type(e).__name__)
            return None

    async def produce():
        results = await asyncio.gather(
            get("/products/noaa-scales.json"),
            get("/json/goes/primary/xray-flares-7-day.json"),
            get("/json/planetary_k_index_1m.json"),
            get("/products/summary/solar-wind-speed.json"),
            get("/products/summary/solar-wind-mag-field.json"),
        )
        return parse_space_weather(*results)

    return await _cached("space_weather", 300, produce)


# --- orchestration ---------------------------------------------------------

_FAILED = "failed"
_SOURCE_DOWN = "This data source did not respond. Try again in a few minutes."


async def _none():
    return None


async def _safe(label: str, coro, fallback):
    try:
        return await coro
    except Exception as e:
        logger.warning("Hazard source %s failed: %s", label, type(e).__name__)
        return fallback


async def get_natural_hazards(lat: float, lon: float,
                              client: Optional[httpx.AsyncClient] = None) -> Dict[str, Any]:
    key = ("hazards", round(lat, 2), round(lon, 2))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < 600:
        return hit[1]

    if client is not None:
        result = await _gather(client, lat, lon)
    else:
        async with retrying_client(headers={"User-Agent": USER_AGENT}) as c:
            result = await _gather(c, lat, lon)

    # Keep a result with a failed source only briefly, so it recovers quickly.
    sections = ("earthquakes", "flood", "avalanche", "drought", "snow_wind", "space_weather",
                "tropical_cyclones", "tornado", "tsunami", "volcano", "temperature",
                "smoke", "radon")
    any_failed = any(result[s].get("note") == _SOURCE_DOWN for s in sections)
    _cache[key] = (time.monotonic() - (540 if any_failed else 0), result)
    return result


async def _gather(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    failed = _unavailable(_SOURCE_DOWN)
    from services import extreme_events as ee
    from services import radon as radon_svc
    from services import smoke as smoke_svc

    (quakes, alerts, county, weather, space, av_layer,
     gdacs, usgs_volcanoes, tsunami_bulletins, spc_torn, spc_cat, hms) = await asyncio.gather(
        _safe("usgs", fetch_earthquakes(client, lat, lon), failed),
        _safe("nws", fetch_nws_alerts(client, lat, lon), _FAILED),
        _safe("census", fetch_county(client, lat, lon), _FAILED),
        _safe("open_meteo", fetch_open_meteo(client, lat, lon), failed),
        _safe("swpc", fetch_space_weather(client), failed),
        _safe("avalanche", fetch_avalanche_layer(client), None),
        _safe("gdacs", ee.fetch_gdacs(client), None),
        _safe("usgs_volcanoes", ee.fetch_usgs_volcanoes(client), None),
        _safe("tsunami", ee.fetch_tsunami_bulletins(client), None),
        _safe("spc_tornado", ee.fetch_spc(client, ee.SPC_TORNADO_URL), None),
        _safe("spc_outlook", ee.fetch_spc(client, ee.SPC_CATEGORICAL_URL), None),
        _safe("hms_smoke", smoke_svc.fetch_hms(client), None)
        if smoke_svc.in_coverage(lat, lon) else _none(),
    )

    # US coverage: the county lookup is the main signal; NWS answering 400 for
    # the point is the backup.
    alerts_failed = alerts == _FAILED
    if county == _FAILED:
        county = None
        in_us = None if alerts_failed else alerts is not None
    else:
        in_us = county is not None

    if alerts_failed:
        alerts = None

    if in_us and county:
        drought = await _safe("usdm", fetch_drought(client, county), failed)
    elif in_us is False:
        drought = _unavailable(US_ONLY.format(what="drought"), coverage="us_only")
    else:
        drought = failed

    if av_layer is None and in_us is not False:
        avalanche = failed
    else:
        zone = find_avalanche_zone(av_layer, lat, lon) if av_layer else None
        avalanche = build_avalanche(zone, alerts, in_us)

    if alerts_failed and in_us is not False:
        flood = failed
    else:
        flood = build_flood(alerts)

    if alerts_failed:
        alerts_note = "Official weather warnings could not be loaded right now."
    elif alerts is None:
        alerts_note = US_ONLY.format(what="weather warning")
    else:
        alerts_note = None

    return {
        "location": {"lat": lat, "lon": lon},
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "in_us": in_us,
        "alerts": alerts or [],
        "alerts_available": alerts is not None,
        "alerts_note": alerts_note,
        "earthquakes": quakes,
        "flood": flood,
        "avalanche": avalanche,
        "drought": drought,
        "snow_wind": build_snow_wind(weather, alerts),
        "space_weather": space,
        "tropical_cyclones": ee.build_tropical(gdacs, alerts, lat, lon),
        "tornado": ee.build_tornado(spc_torn, spc_cat, alerts, in_us, lat, lon),
        "tsunami": ee.build_tsunami(tsunami_bulletins, alerts, quakes, lat, lon),
        "volcano": ee.build_volcano(gdacs, usgs_volcanoes, alerts, lat, lon),
        "temperature": ee.build_temperature(weather, alerts),
        "smoke": smoke_svc.build_smoke(hms, lat, lon),
        "radon": radon_svc.build_radon(county, in_us),
    }
