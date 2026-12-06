"""Pollen and "should I open the windows?" advice from Open-Meteo.

Open-Meteo is open source (AGPL) and needs no key. Its public servers are
free for non-commercial use only. To stay free in a paid app, run your own
Open-Meteo server (https://github.com/open-meteo/open-meteo) and point these
two variables at it:

- OPEN_METEO_URL     default https://api.open-meteo.com/v1/forecast
- OPEN_METEO_AQ_URL  default https://air-quality-api.open-meteo.com/v1/air-quality

Pollen comes from the CAMS European forecast, so it only exists for Europe,
and only in pollen season. Everywhere else the pollen section says so instead
of showing a guess.
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx

DEFAULT_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DEFAULT_AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def forecast_url() -> str:
    return os.getenv("OPEN_METEO_URL") or DEFAULT_FORECAST_URL


def aq_url() -> str:
    return os.getenv("OPEN_METEO_AQ_URL") or DEFAULT_AQ_URL


# --- small cache -----------------------------------------------------------

_cache: Dict[Any, Tuple[float, Any]] = {}
CACHE_SECONDS = 1800


def clear_cache() -> None:
    _cache.clear()


async def _cached_get(client: httpx.AsyncClient, url: str, params: dict) -> dict:
    key = (url, tuple(sorted(params.items())))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_SECONDS:
        return hit[1]
    resp = await client.get(url, params=params)
    resp.raise_for_status()
    data = resp.json()
    _cache[key] = (time.monotonic(), data)
    return data


# --- pollen ----------------------------------------------------------------

# Open-Meteo variable -> (display name, group)
POLLEN_SPECIES = {
    "alder_pollen": ("Alder", "tree"),
    "birch_pollen": ("Birch", "tree"),
    "olive_pollen": ("Olive", "tree"),
    "grass_pollen": ("Grass", "grass"),
    "mugwort_pollen": ("Mugwort", "weed"),
    "ragweed_pollen": ("Ragweed", "weed"),
}

# National Allergy Bureau count scale, grains per cubic metre. Each tuple is
# the lowest count for low, moderate, high and very high.
POLLEN_THRESHOLDS = {
    "tree": (1, 15, 90, 1500),
    "grass": (1, 5, 20, 200),
    "weed": (1, 10, 50, 500),
}
LEVEL_NAMES = ["none", "low", "moderate", "high", "very_high"]

POLLEN_ONLY_EUROPE = (
    "Free pollen forecasts are only published for Europe, so pollen is not "
    "available for this location."
)
POLLEN_OFF_SEASON = "No pollen is forecast here today."


def pollen_level(group: str, grains: Optional[float]) -> int:
    """0 none, 1 low, 2 moderate, 3 high, 4 very high."""
    if grains is None:
        return 0
    level = 0
    for i, lowest in enumerate(POLLEN_THRESHOLDS[group], start=1):
        if grains >= lowest:
            level = i
    return level


def _hourly_values(data: dict, var: str) -> List[Optional[float]]:
    return list((data.get("hourly") or {}).get(var) or [])


def _local_now(data: dict, now: Optional[datetime] = None) -> datetime:
    """Current time in the location's own time zone, without tzinfo."""
    now = now or datetime.now(timezone.utc)
    offset = data.get("utc_offset_seconds") or 0
    return (now + timedelta(seconds=offset)).replace(tzinfo=None)


def _today_indexes(data: dict, now: Optional[datetime] = None) -> List[int]:
    times = _hourly_values(data, "time")
    today = _local_now(data, now).strftime("%Y-%m-%d")
    return [i for i, t in enumerate(times) if isinstance(t, str) and t.startswith(today)]


def parse_pollen(data: dict, now: Optional[datetime] = None) -> Dict[str, Any]:
    """Today's peak count per species, grouped into tree, grass and weed.

    Keeps the older keys (tree, grass, weed, mold, overall_risk) so the
    briefing and prediction code that read them keep working. Their scale is
    0 none to 4 very high.
    """
    idx = _today_indexes(data, now)
    species = []
    any_value = False
    groups = {"tree": 0, "grass": 0, "weed": 0}
    for var, (name, group) in POLLEN_SPECIES.items():
        values = _hourly_values(data, var)
        today = [values[i] for i in idx if i < len(values) and values[i] is not None]
        if today:
            any_value = True
        peak = round(max(today), 1) if today else None
        level = pollen_level(group, peak)
        groups[group] = max(groups[group], level)
        species.append({
            "name": name,
            "group": group,
            "grains_per_m3": peak,
            "level": LEVEL_NAMES[level],
        })

    base = {
        "source": "Open-Meteo (CAMS European pollen forecast)",
        "species": species,
        "mold": None,
        "forecast_date": _local_now(data, now).strftime("%Y-%m-%d"),
        "scale": "0 none, 1 low, 2 moderate, 3 high, 4 very high (National Allergy Bureau counts)",
    }
    if not any_value:
        # Open-Meteo returns all nulls outside its European pollen domain.
        return {**base, "available": False, "note": POLLEN_ONLY_EUROPE, "species": [],
                "tree": None, "grass": None, "weed": None, "overall_risk": None}

    worst = max(groups.values())
    return {
        **base,
        "available": True,
        "note": POLLEN_OFF_SEASON if worst == 0 else None,
        "tree": groups["tree"],
        "grass": groups["grass"],
        "weed": groups["weed"],
        "overall_risk": LEVEL_NAMES[worst],
    }


AQ_HOURLY = "pm2_5,ozone,us_aqi," + ",".join(POLLEN_SPECIES)


async def fetch_air_quality_hourly(client: httpx.AsyncClient, lat: float, lon: float) -> dict:
    params = {
        "latitude": round(lat, 2),
        "longitude": round(lon, 2),
        "hourly": AQ_HOURLY,
        "timezone": "auto",
        "forecast_days": 2,
    }
    return await _cached_get(client, aq_url(), params)


async def fetch_weather_hourly(client: httpx.AsyncClient, lat: float, lon: float) -> dict:
    params = {
        "latitude": round(lat, 2),
        "longitude": round(lon, 2),
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "wind_speed_unit": "ms",
        "timezone": "auto",
        "forecast_days": 2,
    }
    return await _cached_get(client, forecast_url(), params)


async def get_pollen(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    return parse_pollen(await fetch_air_quality_hourly(client, lat, lon))


# --- window advice ---------------------------------------------------------

# An hour is "good" for open windows when every check passes, "fair" when
# airing out briefly is fine, otherwise "closed". Limits:
#   US AQI: good up to 50, fair up to 100 (EPA "moderate").
#   Pollen: good below high, fair below very high. Ignored where there is no pollen data.
#   Temperature: good 10 to 26 C, fair 5 to 30 C.
#   Rain: good under 0.2 mm in the hour, fair under 1 mm.
GOOD_AQI, FAIR_AQI = 50, 100
GOOD_TEMP, FAIR_TEMP = (10.0, 26.0), (5.0, 30.0)
GOOD_RAIN, FAIR_RAIN = 0.2, 1.0
HOURS_AHEAD = 24


def _at(values: List[Optional[float]], i: int) -> Optional[float]:
    return values[i] if i < len(values) else None


def rate_hour(aqi: Optional[float], pollen: Optional[int], temp: Optional[float],
              rain: Optional[float]) -> Tuple[str, Optional[str]]:
    """Return (rating, main reason it is not good)."""
    reasons: List[Tuple[int, str]] = []  # (severity 1 fair / 2 closed, text)

    if aqi is not None:
        if aqi > FAIR_AQI:
            reasons.append((2, "outdoor air is unhealthy"))
        elif aqi > GOOD_AQI:
            reasons.append((1, "outdoor air is only moderate"))
    if pollen is not None:
        if pollen >= 4:
            reasons.append((2, "pollen is very high"))
        elif pollen >= 3:
            reasons.append((1, "pollen is high"))
    if temp is not None:
        if temp < FAIR_TEMP[0]:
            reasons.append((2, "it is too cold outside"))
        elif temp > FAIR_TEMP[1]:
            reasons.append((2, "it is too hot outside"))
        elif temp < GOOD_TEMP[0]:
            reasons.append((1, "it is chilly outside"))
        elif temp > GOOD_TEMP[1]:
            reasons.append((1, "it is warm outside"))
    if rain is not None:
        if rain >= FAIR_RAIN:
            reasons.append((2, "it is raining"))
        elif rain >= GOOD_RAIN:
            reasons.append((1, "there is light rain"))

    if not reasons:
        return "good", None
    worst = max(r[0] for r in reasons)
    reason = next(text for sev, text in reasons if sev == worst)
    return ("closed" if worst == 2 else "fair"), reason


def _hour_pollen(aq: dict, i: int) -> Optional[int]:
    level = None
    for var, (_, group) in POLLEN_SPECIES.items():
        v = _at(_hourly_values(aq, var), i)
        if v is not None:
            level = max(level or 0, pollen_level(group, v))
    return level


def _clock(t: str) -> str:
    """'2026-12-06T19:00' -> '7pm'."""
    dt = datetime.strptime(t, "%Y-%m-%dT%H:%M")
    hour = dt.hour % 12 or 12
    return f"{hour}{'am' if dt.hour < 12 else 'pm'}"


def build_window_advice(aq: dict, wx: dict, now: Optional[datetime] = None) -> Dict[str, Any]:
    times = _hourly_values(wx, "time") or _hourly_values(aq, "time")
    if not times:
        return {"available": False, "note": "No hourly forecast for this location."}

    current = _local_now(wx or aq, now).strftime("%Y-%m-%dT%H:00")
    try:
        start = times.index(current)
    except ValueError:
        start = 0

    aq_times = _hourly_values(aq, "time")
    aq_index = {t: i for i, t in enumerate(aq_times)}
    has_pollen = any(_hour_pollen(aq, i) is not None for i in range(len(aq_times)))

    hours = []
    for i in range(start, min(start + HOURS_AHEAD, len(times))):
        t = times[i]
        j = aq_index.get(t)
        aqi = _at(_hourly_values(aq, "us_aqi"), j) if j is not None else None
        pm25 = _at(_hourly_values(aq, "pm2_5"), j) if j is not None else None
        pollen = _hour_pollen(aq, j) if j is not None and has_pollen else None
        temp = _at(_hourly_values(wx, "temperature_2m"), i)
        rain = _at(_hourly_values(wx, "precipitation"), i)
        rating, reason = rate_hour(aqi, pollen, temp, rain)
        hours.append({
            "time": t,
            "rating": rating,
            "reason": reason,
            "us_aqi": aqi,
            "pm25": round(pm25, 1) if pm25 is not None else None,
            "pollen_level": LEVEL_NAMES[pollen] if pollen is not None else None,
            "temperature_c": temp,
            "precipitation_mm": rain,
        })

    if not hours:
        return {"available": False, "note": "No hourly forecast for this location."}

    def first_run(rating: str) -> Optional[Dict[str, Any]]:
        begin = None
        for k, h in enumerate(hours):
            if h["rating"] == rating and begin is None:
                begin = k
            elif h["rating"] != rating and begin is not None:
                return {"start": hours[begin]["time"], "end": h["time"], "hours": k - begin}
        if begin is not None:
            return {"start": hours[begin]["time"], "end": None, "hours": len(hours) - begin}
        return None

    now_hour = hours[0]
    best = first_run("good") or first_run("fair")
    best_rating = None
    if best:
        best_rating = "good" if first_run("good") == best else "fair"

    if now_hour["rating"] == "good":
        verdict = "open_now"
        until = best["end"] if best and best["start"] == now_hour["time"] else None
        message = "Open the windows now." + (f" Conditions stay good until {_clock(until)}." if until else "")
    elif now_hour["rating"] == "fair":
        verdict = "air_briefly"
        message = f"Airing out for 10 to 15 minutes is fine now, but {now_hour['reason']}."
        if best_rating == "good":
            message += f" Better from {_clock(best['start'])}."
    else:
        verdict = "keep_closed"
        message = f"Keep the windows closed for now: {now_hour['reason']}."
        if best:
            word = "Open them" if best_rating == "good" else "Air out briefly"
            message += f" {word} from {_clock(best['start'])}."
        else:
            message += " No better time in the next 24 hours."

    return {
        "available": True,
        "verdict": verdict,
        "message": message,
        "now": now_hour,
        "best_window": {**best, "rating": best_rating} if best else None,
        "pollen_considered": has_pollen,
        "pollen_note": None if has_pollen else POLLEN_ONLY_EUROPE,
        "hours": hours,
        "rules": "Good: US AQI up to 50, pollen below high, 10 to 26 C, no rain. "
                 "Fair: US AQI up to 100, pollen below very high, 5 to 30 C, under 1 mm rain.",
        "source": "Open-Meteo forecast and air quality (CAMS)",
    }


async def get_window_advice(client: httpx.AsyncClient, lat: float, lon: float) -> Dict[str, Any]:
    import asyncio
    aq, wx = await asyncio.gather(
        fetch_air_quality_hourly(client, lat, lon),
        fetch_weather_hourly(client, lat, lon),
        return_exceptions=True,
    )
    if isinstance(wx, Exception):
        return {"available": False, "note": "The weather forecast did not respond. Try again in a few minutes."}
    if isinstance(aq, Exception):
        return {"available": False, "note": "The air quality forecast did not respond. Try again in a few minutes."}
    return build_window_advice(aq, wx)
