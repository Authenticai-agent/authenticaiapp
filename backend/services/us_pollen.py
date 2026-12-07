"""Pollen outside Europe, from the Google Pollen API.

Open-Meteo's free CAMS pollen covers Europe only. For everywhere else Google
is the one source a paid app may use at no cost: the first 5,000 calls a
month are free (Pollen Usage SKU, Pro tier), then $10 per 1,000.

To keep it free, cap the "Pollen API" quota in Google Cloud. Google sets
these caps per day and per minute, not per month, so 160 requests a day
stays under 5,000 a month. Once a cap is hit, or if a cap is set to 0,
Google answers 429 and the card says the pollen limit is reached instead
of billing. The 429 reason Google gives is logged, so a cap of 0 shows up
in the server log.

Google's terms say:
- Pollen data may not be cached or stored, so nothing here is cached.
- Show "Source: Includes pollen data from Google" next to the data.
- Pollen may not be drawn on a non-Google map, so it stays off /map.

This is only called from the pollen card (GET /air-quality/pollen), never
from background jobs or the comprehensive data, so each call is a person
looking at the card.

Set GOOGLE_POLLEN_API_KEY to switch it on.
https://developers.google.com/maps/documentation/pollen/forecast
"""
from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger(__name__)

GOOGLE_POLLEN_URL = "https://pollen.googleapis.com/v1/forecast:lookup"
SOURCE = "Includes pollen data from Google"

# Universal Pollen Index 0-5 -> the app's 0 none .. 4 very high scale.
UPI_TO_LEVEL = {0: 0, 1: 1, 2: 1, 3: 2, 4: 3, 5: 4}
LEVEL_NAMES = ["none", "low", "moderate", "high", "very_high"]

# Google plant codes by group. Unknown codes are still listed, as "tree".
PLANT_GROUP = {
    "GRAMINALES": "grass",
    "RAGWEED": "weed",
    "MUGWORT": "weed",
}

NO_KEY = "US pollen is not switched on yet: the Google Pollen API key is not set."
USED_UP = ("Pollen lookups have reached the free limit set for this app. "
           "Pollen comes back when the limit resets.")
NOT_COVERED = "Pollen forecasts are not published for this location."
DOWN = "The pollen forecast did not respond. Try again in a few minutes."


def api_key() -> Optional[str]:
    return os.getenv("GOOGLE_POLLEN_API_KEY") or None


def _upi(entry: Dict[str, Any]) -> Optional[int]:
    info = entry.get("indexInfo") or {}
    value = info.get("value")
    return int(value) if isinstance(value, (int, float)) else None


def parse_google_pollen(data: Dict[str, Any]) -> Dict[str, Any]:
    """Today's forecast in the same shape as services.air_outlook.parse_pollen."""
    days = data.get("dailyInfo") or []
    if not days:
        return {"available": False, "note": NOT_COVERED, "source": SOURCE,
                "tree": None, "grass": None, "weed": None, "overall_risk": None, "species": []}
    today = days[0]
    date = today.get("date") or {}
    forecast_date = (f"{date.get('year'):04d}-{date.get('month'):02d}-{date.get('day'):02d}"
                     if all(isinstance(date.get(k), int) for k in ("year", "month", "day")) else None)

    groups = {"tree": 0, "grass": 0, "weed": 0}
    advice: List[str] = []
    worst_type_level = -1
    for t in today.get("pollenTypeInfo") or []:
        group = (t.get("code") or "").lower()
        if group not in groups:
            continue
        upi = _upi(t)
        level = UPI_TO_LEVEL.get(upi, 0) if upi is not None else 0
        groups[group] = level
        recs = t.get("healthRecommendations") or []
        if recs and level > worst_type_level and level >= 2:
            worst_type_level = level
            advice = recs[:2]

    species = []
    for p in today.get("plantInfo") or []:
        upi = _upi(p)
        if upi is None:
            continue  # out of season and low: Google leaves the index out
        level = UPI_TO_LEVEL.get(upi, 0)
        species.append({
            "name": p.get("displayName") or (p.get("code") or "").title(),
            "group": PLANT_GROUP.get(p.get("code") or "", "tree"),
            "grains_per_m3": None,
            "level": LEVEL_NAMES[level],
            "index": upi,
            "category": (p.get("indexInfo") or {}).get("category"),
        })
    species.sort(key=lambda s: s["index"], reverse=True)

    worst = max(groups.values())
    return {
        "available": True,
        "note": "No pollen is forecast here today." if worst == 0 else None,
        "source": SOURCE,
        "tree": groups["tree"],
        "grass": groups["grass"],
        "weed": groups["weed"],
        "mold": None,
        "overall_risk": LEVEL_NAMES[worst],
        "forecast_date": forecast_date,
        "species": species,
        "advice": advice,
        "region": data.get("regionCode"),
        "scale": "Google Universal Pollen Index 0 to 5, shown as none, low, moderate, high, very high",
    }


async def get_google_pollen(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    key = api_key()
    if not key:
        return {"available": False, "note": NO_KEY, "source": None, "species": []}
    params = {
        "key": key,
        "location.latitude": round(lat, 4),
        "location.longitude": round(lon, 4),
        "days": 1,
        "languageCode": "en",
        "plantsDescription": "false",
    }
    try:
        resp = await client.get(GOOGLE_POLLEN_URL, params=params)
    except httpx.HTTPError:
        return {"available": False, "note": DOWN, "source": SOURCE, "species": []}
    if resp.status_code == 429:
        # Google's reason tells a spent quota from a cap of 0. It never holds the key.
        try:
            reason = (resp.json().get("error") or {}).get("message")
        except ValueError:
            reason = None
        logger.warning("Google Pollen API answered 429: %s", reason or "no reason given")
        return {"available": False, "note": USED_UP, "source": SOURCE, "species": [], "quota_exhausted": True}
    if resp.status_code == 400:
        return {"available": False, "note": NOT_COVERED, "source": SOURCE, "species": []}
    if resp.status_code >= 400:
        # Never log the URL: it carries the key.
        logger.warning("Google Pollen API answered %s", resp.status_code)
        return {"available": False, "note": DOWN, "source": SOURCE, "species": []}
    return parse_google_pollen(resp.json())
