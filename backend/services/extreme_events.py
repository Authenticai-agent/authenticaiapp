"""Tropical cyclones, tornadoes, tsunamis, volcanoes and extreme heat or cold.

Companion to services/natural_hazards.py, which calls these. Free, keyless
sources, each checked live in December 2026:

- GDACS event list (global): tropical cyclones and volcanoes
  www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH
- NOAA Storm Prediction Center day 1 outlooks (US only)
  www.spc.noaa.gov/products/outlook/day1otlk_torn.lyr.geojson
- US Tsunami Warning Centers bulletins (Pacific, Caribbean, Alaska, US coasts)
  www.tsunami.gov/events/xml/PHEBAtom.xml and PAAQAtom.xml
- USGS elevated volcanoes (US volcanoes)
  volcanoes.usgs.gov/vsc/api/volcanoApi/elevated
- Heat and cold use Open-Meteo "feels like" temperatures fetched in
  natural_hazards.fetch_open_meteo.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx

GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
SPC_TORNADO_URL = "https://www.spc.noaa.gov/products/outlook/day1otlk_torn.lyr.geojson"
SPC_CATEGORICAL_URL = "https://www.spc.noaa.gov/products/outlook/day1otlk_cat.lyr.geojson"
TSUNAMI_FEEDS = (
    "https://www.tsunami.gov/events/xml/PHEBAtom.xml",  # Pacific Tsunami Warning Center
    "https://www.tsunami.gov/events/xml/PAAQAtom.xml",  # National Tsunami Warning Center
)
USGS_VOLCANO_URL = "https://volcanoes.usgs.gov/vsc/api/volcanoApi/elevated"

CYCLONE_RADIUS_KM = 1500
VOLCANO_RADIUS_KM = 300
TSUNAMI_RADIUS_KM = 3000
TSUNAMI_HOURS = 48

GDACS_LEVELS = {"green": "low", "orange": "high", "red": "severe"}
USGS_VOLCANO_LEVELS = {"NORMAL": "none", "ADVISORY": "moderate", "WATCH": "high", "WARNING": "severe"}
SOURCE_DOWN = "This data source did not respond. Try again in a few minutes."


def _nh():
    # Imported lazily to avoid a circular import with natural_hazards.
    from services import natural_hazards
    return natural_hazards


def _alerts(alerts: Optional[List[dict]], category: str) -> List[dict]:
    return [a for a in (alerts or []) if a["category"] == category]


# --- GDACS (tropical cyclones, volcanoes) ----------------------------------

def parse_gdacs(geojson: dict) -> List[Dict[str, Any]]:
    events = []
    for f in geojson.get("features") or []:
        p = f.get("properties") or {}
        coords = (f.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        if str(p.get("iscurrent", "")).lower() != "true":
            continue
        severity = p.get("severitydata") or {}
        url = p.get("url") or {}
        events.append({
            "type": p.get("eventtype"),
            "name": p.get("name") or p.get("eventname"),
            "alert": (p.get("alertlevel") or "").lower() or None,
            "lat": coords[1],
            "lon": coords[0],
            "country": p.get("country") or None,
            "from": p.get("fromdate"),
            "to": p.get("todate"),
            "severity": severity.get("severitytext"),
            "report_url": url.get("report") if isinstance(url, dict) else None,
        })
    return events


async def fetch_gdacs(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    async def produce():
        today = datetime.now(timezone.utc)
        params = {
            "eventlist": "TC;VO",
            "fromdate": (today - timedelta(days=21)).strftime("%Y-%m-%d"),
            "todate": today.strftime("%Y-%m-%d"),
            "alertlevel": "Green;Orange;Red",
        }
        resp = await client.get(GDACS_URL, params=params, timeout=30.0)  # GDACS can be slow
        resp.raise_for_status()
        return parse_gdacs(resp.json())
    return await _nh()._cached("gdacs", 900, produce)


def build_tropical(events: Optional[List[dict]], alerts: Optional[List[dict]],
                   lat: float, lon: float) -> Dict[str, Any]:
    nh = _nh()
    nws = _alerts(alerts, "tropical")
    if events is None:
        if nws:
            return {"available": True, "level": nh.worst_level(a["level"] for a in nws), "nearest": None,
                    "nearby": [], "active_worldwide": None, "alerts": nws, "source": "National Weather Service"}
        return nh._unavailable(SOURCE_DOWN)
    storms = [{**e, "distance_km": round(nh.haversine_km(lat, lon, e["lat"], e["lon"]))}
              for e in events if e["type"] == "TC"]
    nearby = sorted((s for s in storms if s["distance_km"] <= CYCLONE_RADIUS_KM), key=lambda s: s["distance_km"])
    level = nh.worst_level([GDACS_LEVELS.get(s["alert"], "low") for s in nearby] + [a["level"] for a in nws])
    return {
        "available": True,
        "level": level,
        "radius_km": CYCLONE_RADIUS_KM,
        "nearest": nearby[0] if nearby else None,
        "nearby": nearby[:3],
        "active_worldwide": len(storms),
        "alerts": nws,
        "source": "GDACS" + (" and National Weather Service" if nws else ""),
    }


# --- volcanoes ---------------------------------------------------------------

def parse_usgs_volcanoes(rows: list) -> List[Dict[str, Any]]:
    out = []
    for r in rows or []:
        if r.get("lat") is None or r.get("long") is None:
            continue
        out.append({
            "name": r.get("vName"),
            "lat": r["lat"],
            "lon": r["long"],
            "alert_level": (r.get("alertLevel") or "").capitalize() or None,
            "color_code": r.get("colorCode"),
            "level": USGS_VOLCANO_LEVELS.get((r.get("alertLevel") or "").upper(), "low"),
            "summary": r.get("noticeSynopsis"),
            "source": "USGS",
        })
    return out


async def fetch_usgs_volcanoes(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    async def produce():
        resp = await client.get(USGS_VOLCANO_URL)
        resp.raise_for_status()
        return parse_usgs_volcanoes(resp.json())
    return await _nh()._cached("usgs_volcanoes", 900, produce)


def build_volcano(gdacs: Optional[List[dict]], usgs: Optional[List[dict]], alerts: Optional[List[dict]],
                  lat: float, lon: float) -> Dict[str, Any]:
    nh = _nh()
    nws = _alerts(alerts, "volcano")
    if gdacs is None and usgs is None:
        if nws:
            return {"available": True, "level": nh.worst_level(a["level"] for a in nws), "nearest": None,
                    "nearby": [], "alerts": nws, "source": "National Weather Service"}
        return nh._unavailable(SOURCE_DOWN)
    candidates = [{"name": e["name"], "lat": e["lat"], "lon": e["lon"],
                   "alert_level": (e["alert"] or "").capitalize() or None,
                   "level": GDACS_LEVELS.get(e["alert"], "low"),
                   "summary": e.get("severity"), "source": "GDACS"}
                  for e in (gdacs or []) if e["type"] == "VO"]
    candidates.extend(usgs or [])
    nearby = []
    for v in candidates:
        d = round(nh.haversine_km(lat, lon, v["lat"], v["lon"]))
        if d <= VOLCANO_RADIUS_KM:
            nearby.append({**v, "distance_km": d})
    nearby.sort(key=lambda v: v["distance_km"])
    return {
        "available": True,
        "level": nh.worst_level([v["level"] for v in nearby] + [a["level"] for a in nws]),
        "radius_km": VOLCANO_RADIUS_KM,
        "nearest": nearby[0] if nearby else None,
        "nearby": nearby[:3],
        "alerts": nws,
        "partial": gdacs is None or usgs is None,
        "source": "GDACS and USGS",
    }


# --- tornadoes (SPC outlook, US) ---------------------------------------------

def tornado_probability(layer: Optional[dict], lat: float, lon: float) -> Optional[float]:
    """Highest SPC day 1 tornado probability (0.02 = 2%) whose area holds the
    point, or 0 when the point is outside every risk area."""
    if layer is None:
        return None
    nh = _nh()
    best = 0.0
    for f in layer.get("features") or []:
        label = (f.get("properties") or {}).get("LABEL")
        try:
            prob = float(label)
        except (TypeError, ValueError):
            continue  # "SIGN" / "CIG1" hatching, not a probability
        if prob > best and nh.point_in_geometry(lat, lon, f.get("geometry")):
            best = prob
    return best


CATEGORICAL_ORDER = ["TSTM", "MRGL", "SLGT", "ENH", "MDT", "HIGH"]


def severe_outlook(layer: Optional[dict], lat: float, lon: float) -> Optional[Dict[str, Optional[str]]]:
    if layer is None:
        return None
    nh = _nh()
    best = None
    for f in layer.get("features") or []:
        p = f.get("properties") or {}
        code = p.get("LABEL")
        if code not in CATEGORICAL_ORDER:
            continue
        if best and CATEGORICAL_ORDER.index(code) <= CATEGORICAL_ORDER.index(best["code"]):
            continue
        if nh.point_in_geometry(lat, lon, f.get("geometry")):
            best = {"code": code, "label": p.get("LABEL2")}
    return best or {"code": None, "label": "No severe storm risk area"}


def tornado_level_from_probability(prob: Optional[float]) -> Optional[str]:
    if prob is None:
        return None
    if prob >= 0.15:
        return "severe"
    if prob >= 0.10:
        return "high"
    if prob >= 0.05:
        return "moderate"
    if prob >= 0.02:
        return "low"
    return "none"


async def fetch_spc(client: httpx.AsyncClient, url: str) -> dict:
    async def produce():
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.json()
    return await _nh()._cached(("spc", url), 1800, produce)


def build_tornado(torn_layer: Optional[dict], cat_layer: Optional[dict], alerts: Optional[List[dict]],
                  in_us: Optional[bool], lat: float, lon: float) -> Dict[str, Any]:
    nh = _nh()
    if in_us is False:
        return nh._unavailable(nh.US_ONLY.format(what="tornado forecast"), coverage="us_only")
    nws = _alerts(alerts, "tornado")
    prob = tornado_probability(torn_layer, lat, lon)
    if prob is None and alerts is None:
        return nh._unavailable(SOURCE_DOWN)
    level = nh.worst_level([tornado_level_from_probability(prob)] + [a["level"] for a in nws])
    # A tornado warning means one is happening or imminent.
    if any(a["level"] in ("high", "severe") for a in nws):
        level = "severe"
    return {
        "available": True,
        "level": level,
        "probability_pct": round(prob * 100) if prob is not None else None,
        "severe_storm_outlook": severe_outlook(cat_layer, lat, lon),
        "alerts": nws,
        "source": "NOAA Storm Prediction Center and National Weather Service",
    }


# --- tsunamis ---------------------------------------------------------------

ATOM = "{http://www.w3.org/2005/Atom}"
GEO = "{http://www.w3.org/2003/01/geo/wgs84_pos#}"
TSUNAMI_LEVELS = {"warning": "severe", "advisory": "high", "threat": "high", "watch": "moderate", "information": "none"}


def parse_tsunami_feed(xml_text: str) -> List[Dict[str, Any]]:
    root = ET.fromstring(xml_text)
    out = []
    for entry in root.findall(f"{ATOM}entry"):
        summary_el = entry.find(f"{ATOM}summary")
        summary = "".join(summary_el.itertext()) if summary_el is not None else ""
        category = re.search(r"Category:\s*(Warning|Advisory|Watch|Threat|Information)", summary, re.I)
        magnitude = re.search(r"Magnitude:\s*([\d.]+)", summary)
        try:
            lat_f = float(entry.findtext(f"{GEO}lat"))
            lon_f = float(entry.findtext(f"{GEO}long"))
        except (TypeError, ValueError):
            continue
        cat = category.group(1).strip() if category else None
        out.append({
            "region": (entry.findtext(f"{ATOM}title") or "").strip() or None,
            "updated": entry.findtext(f"{ATOM}updated"),
            "lat": lat_f,
            "lon": lon_f,
            "category": cat,
            "magnitude": float(magnitude.group(1)) if magnitude else None,
            "level": TSUNAMI_LEVELS.get((cat or "").lower(), "low"),
        })
    return out


async def fetch_tsunami_bulletins(client: httpx.AsyncClient) -> List[Dict[str, Any]]:
    async def produce():
        bulletins, ok = [], False
        for url in TSUNAMI_FEEDS:
            try:
                resp = await client.get(url, headers={"Accept": "application/atom+xml, application/xml"})
                resp.raise_for_status()
                bulletins.extend(parse_tsunami_feed(resp.text))
                ok = True
            except Exception:
                continue
        if not ok:
            raise RuntimeError("no tsunami feed responded")
        return bulletins
    return await _nh()._cached("tsunami", 300, produce)


def build_tsunami(bulletins: Optional[List[dict]], alerts: Optional[List[dict]],
                  quakes: Optional[dict], lat: float, lon: float) -> Dict[str, Any]:
    nh = _nh()
    nws = _alerts(alerts, "tsunami")
    if bulletins is None and alerts is None:
        return nh._unavailable(SOURCE_DOWN)
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=TSUNAMI_HOURS)).strftime("%Y-%m-%dT%H:%M:%S")
    recent = []
    for b in bulletins or []:
        if (b.get("updated") or "") < cutoff:
            continue
        d = round(nh.haversine_km(lat, lon, b["lat"], b["lon"]))
        if d <= TSUNAMI_RADIUS_KM:
            recent.append({**b, "distance_km": d})
    recent.sort(key=lambda b: b["updated"] or "", reverse=True)
    quake_flag = any(q.get("tsunami") for q in ((quakes or {}).get("recent") or []))
    return {
        "available": True,
        "level": nh.worst_level([b["level"] for b in recent] + [a["level"] for a in nws]),
        "radius_km": TSUNAMI_RADIUS_KM,
        "latest": recent[0] if recent else None,
        "bulletins": recent[:3],
        "nearby_quake_tsunami_flag": quake_flag,
        "alerts": nws,
        "coverage_note": "Bulletins come from the US Tsunami Warning Centers, which cover the Pacific, "
                         "Caribbean, Alaska and US coasts. Elsewhere, also follow your national warning service.",
        "source": "US Tsunami Warning Centers" + (" and National Weather Service" if nws else ""),
    }


# --- heat and cold (Open-Meteo feels-like temperature) -------------------------

def heat_level(feels_max_c: Optional[float]) -> Optional[str]:
    """NWS heat index categories: caution 80°F (26.7°C), extreme caution 90°F
    (32.2°C), danger 103°F (39.4°C), extreme danger 125°F (51.7°C)."""
    if feels_max_c is None:
        return None
    if feels_max_c >= 51.7:
        return "severe"
    if feels_max_c >= 39.4:
        return "high"
    if feels_max_c >= 32.2:
        return "moderate"
    if feels_max_c >= 26.7:
        return "low"
    return "none"


def cold_level(feels_min_c: Optional[float]) -> Optional[str]:
    """Wind chill: frostbite risk rises below 0°F (-17.8°C); NWS cold warnings
    commonly start near -20°F (-28.9°C); -40°F (-40°C) is extreme."""
    if feels_min_c is None:
        return None
    if feels_min_c <= -40:
        return "severe"
    if feels_min_c <= -28.9:
        return "high"
    if feels_min_c <= -17.8:
        return "moderate"
    if feels_min_c <= -9.4:
        return "low"
    return "none"


def build_temperature(weather: Dict[str, Any], alerts: Optional[List[dict]]) -> Dict[str, Any]:
    nh = _nh()
    heat_alerts = _alerts(alerts, "heat")
    cold_alerts = _alerts(alerts, "cold")
    if not weather.get("available"):
        return {**weather, "heat_alerts": heat_alerts, "cold_alerts": cold_alerts}
    feels_max = weather.get("feels_like_max_today_c")
    feels_min = weather.get("feels_like_min_today_c")
    heat = nh.worst_level([heat_level(feels_max)] + [a["level"] for a in heat_alerts])
    cold = nh.worst_level([cold_level(feels_min)] + [a["level"] for a in cold_alerts])
    return {
        "available": True,
        "feels_like_max_today_c": feels_max,
        "feels_like_min_today_c": feels_min,
        "temp_max_today_c": weather.get("temp_max_today_c"),
        "temp_min_today_c": weather.get("temp_min_today_c"),
        "heat_level": heat,
        "cold_level": cold,
        "level": nh.worst_level([heat, cold]),
        "heat_alerts": heat_alerts,
        "cold_alerts": cold_alerts,
        "source": "Open-Meteo" + (" and National Weather Service" if heat_alerts or cold_alerts else ""),
    }
