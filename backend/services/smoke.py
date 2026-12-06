"""Wildfire smoke overhead, from NOAA's Hazard Mapping System (HMS).

NOAA analysts draw smoke plumes on GOES satellite images several times a day
and publish them free, with no key, as one KML file per day:
https://satepsanone.nesdis.noaa.gov/pub/FIRE/web/HMS/Smoke_Polygons/KML/YYYY/MM/hms_smokeYYYYMMDD.kml

Each plume is marked Light, Medium or Heavy. The satellites see the whole
column of air, so smoke on the map can be high above the ground. PM2.5 says
how much of it reaches the air people breathe.

Coverage is North America and nearby waters.
"""
from __future__ import annotations

import re
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

HMS_KML_URL = "https://satepsanone.nesdis.noaa.gov/pub/FIRE/web/HMS/Smoke_Polygons/KML/{y}/{m}/hms_smoke{y}{m}{d}.kml"

DENSITY_RANK = {"Light": 1, "Medium": 2, "Heavy": 3}
DENSITY_LEVEL = {None: "none", "Light": "low", "Medium": "moderate", "Heavy": "high"}
NEARBY_KM = 150

# Rough HMS analysis area: North America, Central America and the Caribbean.
COVERAGE = {"south": 10.0, "north": 75.0, "west": -170.0, "east": -50.0}
NOT_COVERED = ("NOAA smoke maps only cover North America, so smoke is not "
               "available for this location.")
ALOFT_NOTE = ("Satellites see smoke at any height, so it may be high above the "
              "ground. PM2.5 shows how much reaches the air you breathe.")

_KML = "{http://www.opengis.net/kml/2.2}"
_cache: Dict[str, Tuple[float, Any]] = {}
CACHE_SECONDS = 1800


def clear_cache() -> None:
    _cache.clear()


def in_coverage(lat: float, lon: float) -> bool:
    c = COVERAGE
    return c["south"] <= lat <= c["north"] and c["west"] <= lon <= c["east"]


def _ring(text: Optional[str]) -> List[List[float]]:
    ring = []
    for chunk in (text or "").split():
        parts = chunk.split(",")
        if len(parts) >= 2:
            try:
                ring.append([float(parts[0]), float(parts[1])])
            except ValueError:
                continue
    return ring


def _density(placemark: ET.Element) -> Optional[str]:
    desc = placemark.findtext(f"{_KML}description") or ""
    m = re.search(r"Density:\s*(Light|Medium|Heavy)", desc)
    if m:
        return m.group(1)
    style = placemark.findtext(f"{_KML}styleUrl") or ""
    for name in DENSITY_RANK:
        if name.lower() in style.lower():
            return name
    return None


def _times(placemark: ET.Element) -> Tuple[Optional[str], Optional[str]]:
    desc = placemark.findtext(f"{_KML}description") or ""
    start = re.search(r"Start Time:\s*(\d{7}\s*\d{4})", desc)
    end = re.search(r"End Time:\s*(\d{7}\s*\d{4})", desc)

    def iso(raw):
        if not raw:
            return None
        try:
            # HMS writes year + day of year, then HHMM UTC: "2026334 1300"
            dt = datetime.strptime(raw.group(1).replace(" ", ""), "%Y%j%H%M")
            return dt.replace(tzinfo=timezone.utc).isoformat()
        except ValueError:
            return None

    return iso(start), iso(end)


def parse_hms_kml(text: str) -> List[Dict[str, Any]]:
    """Every smoke polygon as {density, start, end, rings}. rings[0] is the
    outer edge and any others are holes, each a list of [lon, lat]."""
    root = ET.fromstring(text)
    plumes = []
    for pm in root.iter(f"{_KML}Placemark"):
        density = _density(pm)
        if density is None:
            continue
        start, end = _times(pm)
        for poly in pm.iter(f"{_KML}Polygon"):
            outer = _ring(poly.findtext(f"{_KML}outerBoundaryIs/{_KML}LinearRing/{_KML}coordinates"))
            if len(outer) < 4:
                continue
            holes = [_ring(r.text) for r in poly.findall(
                f"{_KML}innerBoundaryIs/{_KML}LinearRing/{_KML}coordinates")]
            plumes.append({
                "density": density,
                "start": start,
                "end": end,
                "rings": [outer] + [h for h in holes if len(h) >= 4],
            })
    return plumes


async def fetch_hms(client: httpx.AsyncClient, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Today's smoke file (UTC), or yesterday's when today's is not out yet.
    Returns {'date': 'YYYY-MM-DD', 'plumes': [...]}."""
    now = now or datetime.now(timezone.utc)
    for days_back in (0, 1):
        day = now - timedelta(days=days_back)
        key = day.strftime("%Y%m%d")
        hit = _cache.get(key)
        if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
            return hit[1]
        url = HMS_KML_URL.format(y=day.strftime("%Y"), m=day.strftime("%m"), d=day.strftime("%d"))
        resp = await client.get(url)
        if resp.status_code == 404:
            continue
        resp.raise_for_status()
        result = {"date": day.strftime("%Y-%m-%d"), "plumes": parse_hms_kml(resp.text)}
        _cache[key] = (time.monotonic(), result)
        return result
    return {"date": None, "plumes": []}


def _point_in_plume(lat: float, lon: float, plume: Dict[str, Any]) -> bool:
    from services.natural_hazards import point_in_geometry
    return point_in_geometry(lat, lon, {"type": "Polygon", "coordinates": plume["rings"]})


def _distance_to_plume_km(lat: float, lon: float, plume: Dict[str, Any]) -> float:
    from services.natural_hazards import haversine_km
    # Nearest vertex: close enough for "smoke within about 150 km".
    return min(haversine_km(lat, lon, p[1], p[0]) for p in plume["rings"][0])


def build_smoke(hms: Optional[Dict[str, Any]], lat: float, lon: float) -> Dict[str, Any]:
    if not in_coverage(lat, lon):
        return {"available": False, "level": None, "note": NOT_COVERED, "coverage": "north_america"}
    if hms is None:
        return {"available": False, "level": None,
                "note": "This data source did not respond. Try again in a few minutes."}
    if hms.get("date") is None:
        return {"available": False, "level": None,
                "note": "NOAA has not published a smoke map for today or yesterday yet."}

    overhead = None
    nearest_km = None
    nearest_density = None
    for plume in hms["plumes"]:
        if _point_in_plume(lat, lon, plume):
            if overhead is None or DENSITY_RANK[plume["density"]] > DENSITY_RANK[overhead]:
                overhead = plume["density"]
        elif overhead is None:
            d = _distance_to_plume_km(lat, lon, plume)
            if d <= NEARBY_KM and (nearest_km is None or d < nearest_km):
                nearest_km, nearest_density = round(d), plume["density"]

    return {
        "available": True,
        "level": DENSITY_LEVEL[overhead],
        "overhead": overhead,
        "nearby_km": None if overhead else nearest_km,
        "nearby_density": None if overhead else nearest_density,
        "map_date": hms["date"],
        "plumes_mapped": len(hms["plumes"]),
        "note": ALOFT_NOTE if overhead else None,
        "source": "NOAA Hazard Mapping System",
    }


def _simplify(ring: List[List[float]], max_points: int = 80) -> List[List[float]]:
    if len(ring) <= max_points:
        return ring
    step = len(ring) / max_points
    out = [ring[int(i * step)] for i in range(max_points)]
    out.append(ring[-1])
    return out


def plumes_near(hms: Dict[str, Any], lat: float, lon: float, span_deg: float = 15.0) -> List[Dict[str, Any]]:
    """Plumes with any point within span_deg of the location, for the map."""
    out = []
    for plume in hms.get("plumes") or []:
        outer = plume["rings"][0]
        if not any(abs(p[1] - lat) <= span_deg and abs(p[0] - lon) <= span_deg * 1.5 for p in outer):
            continue
        out.append({
            "density": plume["density"],
            "start": plume["start"],
            "end": plume["end"],
            "rings": [_simplify(r) for r in plume["rings"]],
        })
    return out
