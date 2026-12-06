"""Today's breathing risk, built on the US AQI so the two numbers always agree.

The old score added up its own weights for each pollutant. It read ozone in
ug/m3 as if it were ppb and filled missing readings with made-up defaults, so
a day with AQI 50 ("Good") could score 68 ("High").

The score now starts from the US EPA AQI, computed with the same function and
breakpoints as the AQI shown on the dashboard (utils/us_aqi.py). Each AQI
category maps to one risk band:

    AQI   0-50  Good                            -> risk  0-24  low
    AQI  51-100 Moderate                        -> risk 25-49  moderate
    AQI 101-150 Unhealthy for sensitive groups  -> risk 50-74  high
    AQI 151+    Unhealthy or worse              -> risk 75-100 very high

Measured conditions that make breathing harder can add a few points on top:
pollen (only where a real forecast exists), heat, cold, and active fires
nearby (only from NASA FIRMS detections). Each one is listed in the response
with the reading that caused it, and together they add at most
MAX_EXTRA_POINTS, so the risk can rise at most one band above what the AQI
alone says. A reading that is missing adds nothing and is listed as missing;
nothing is filled in with a guess.
"""
from typing import Any, Dict, List, Optional

from utils.us_aqi import aqi_category, us_aqi

# (AQI low, AQI high, risk low, risk high)
_AQI_TO_RISK = [
    (0, 50, 0, 24),
    (51, 100, 25, 49),
    (101, 150, 50, 74),
    (151, 200, 75, 84),
    (201, 300, 85, 94),
    (301, 500, 95, 100),
]

MAX_EXTRA_POINTS = 12

# Pollen levels follow the National Allergy Bureau scale used in air_outlook.py.
_POLLEN_POINTS = {"moderate": 4, "high": 8, "very_high": 12}

AQI_CATEGORY_LABELS = {
    "good": "Good",
    "moderate": "Moderate",
    "unhealthy_sensitive": "Unhealthy for sensitive groups",
    "unhealthy": "Unhealthy",
    "very_unhealthy": "Very unhealthy",
    "hazardous": "Hazardous",
}


def risk_level(score: Optional[float]) -> str:
    if score is None:
        return "unknown"
    if score < 25:
        return "low"
    if score < 50:
        return "moderate"
    if score < 75:
        return "high"
    return "very_high"


def _base_from_aqi(aqi: int) -> float:
    for a_lo, a_hi, r_lo, r_hi in _AQI_TO_RISK:
        if aqi <= a_hi:
            aqi = max(aqi, a_lo)
            return r_lo + (r_hi - r_lo) * (aqi - a_lo) / (a_hi - a_lo)
    return 100.0


def aqi_from_pollutants(env: Dict[str, Any]) -> Optional[int]:
    """US AQI from app-style keys (pm25, pm10, ozone, no2), all in ug/m3."""
    return us_aqi({
        "pm2_5": env.get("pm25"),
        "pm10": env.get("pm10"),
        "o3": env.get("ozone"),
        "no2": env.get("no2"),
    })


def calculate(env: Dict[str, Any]) -> Dict[str, Any]:
    """Breathing risk for one moment.

    env uses the app's keys: pm25, pm10, ozone, no2 (ug/m3), temperature (C),
    pollen_risk (none/low/moderate/high/very_high), fires_nearby (count from
    NASA FIRMS). Missing keys or None values are treated as not measured.
    """
    aqi = env.get("aqi")
    if aqi is None:
        aqi = aqi_from_pollutants(env)

    if aqi is None:
        return {
            "risk_score": None,
            "risk_level": "unknown",
            "aqi": None,
            "aqi_category": None,
            "top_factors": [],
            "missing": ["air quality readings"],
            "basis": "No air quality readings were available, so there is no risk score.",
        }

    base = _base_from_aqi(int(aqi))
    category = aqi_category(int(aqi))
    factors: List[Dict[str, Any]] = [{
        "factor": f"AQI {int(aqi)} ({AQI_CATEGORY_LABELS[category]})",
        "impact": round(base, 1),
        "level": int(aqi),
    }]
    missing: List[str] = []
    extra = 0.0

    pollen = env.get("pollen_risk")
    if pollen in _POLLEN_POINTS:
        pts = _POLLEN_POINTS[pollen]
        extra += pts
        factors.append({"factor": f"Pollen {pollen.replace('_', ' ')}", "impact": pts, "level": pollen})
    elif pollen is None:
        missing.append("pollen")

    temp = env.get("temperature")
    if temp is None:
        missing.append("temperature")
    elif temp >= 35:
        extra += 6
        factors.append({"factor": f"Heat ({temp:.0f}°C)", "impact": 6, "level": temp})
    elif temp >= 30:
        extra += 3
        factors.append({"factor": f"Heat ({temp:.0f}°C)", "impact": 3, "level": temp})
    elif temp <= -5:
        extra += 6
        factors.append({"factor": f"Cold air ({temp:.0f}°C)", "impact": 6, "level": temp})
    elif temp <= 5:
        extra += 3
        factors.append({"factor": f"Cold air ({temp:.0f}°C)", "impact": 3, "level": temp})

    fires = env.get("fires_nearby")
    if fires is None:
        missing.append("fire detections")
    elif fires > 0:
        extra += 5
        factors.append({"factor": f"{fires} fire(s) within 100 km", "impact": 5, "level": fires})

    extra = min(MAX_EXTRA_POINTS, extra)
    score = round(min(100.0, base + extra), 1)

    return {
        "risk_score": score,
        "risk_level": risk_level(score),
        "aqi": int(aqi),
        "aqi_category": category,
        "top_factors": factors,
        "missing": missing,
        "basis": (
            f"Starts from AQI {int(aqi)} ({AQI_CATEGORY_LABELS[category]}), "
            f"which sets a {risk_level(base)} risk of {base:.0f}."
            + (f" Other measured conditions add {extra:.0f}." if extra else "")
        ),
    }


def environment_from_comprehensive(data: Dict[str, Any]) -> Dict[str, Any]:
    """Flatten AirQualityService.get_comprehensive_environmental_data.

    Only readings that are actually present are included. A missing reading
    is left out, never replaced with a typical value.
    """
    aq = data.get("air_quality") or {}
    weather = data.get("weather") or {}
    pollen = data.get("pollen") or {}
    fires = data.get("fires") or data.get("forest_fires") or {}
    solar = data.get("solar") or data.get("solar_magnetic") or {}
    precip = data.get("precipitation") or {}
    purpleair = data.get("purpleair") or {}
    uv = data.get("uv") or {}

    env: Dict[str, Any] = {
        "aqi": aq.get("aqi"),
        "pm25": aq.get("pm25"),
        "pm10": aq.get("pm10"),
        "ozone": aq.get("ozone"),
        "no2": aq.get("no2"),
        "so2": aq.get("so2"),
        "co": aq.get("co"),
        "nh3": aq.get("nh3"),
        "temperature": weather.get("temperature"),
        "humidity": weather.get("humidity"),
        "pressure": weather.get("pressure"),
        "wind_speed": weather["wind_speed"] * 3.6 if weather.get("wind_speed") is not None else None,  # m/s -> km/h
        "wind_direction": weather.get("wind_direction"),
        "visibility": weather.get("visibility"),
        "uv_index": data.get("uv_index", uv.get("value")),
        "precipitation": precip.get("total_rain_24h_mm"),
        "kp_index": solar.get("kp_index"),
        "solar_wind_speed": solar.get("solar_wind_speed"),
        "voc_level": purpleair.get("avg_voc"),
    }
    if pollen.get("available") and pollen.get("overall_risk"):
        env["pollen_risk"] = pollen["overall_risk"]
        # 0-4 National Allergy Bureau level of the worst pollen group
        env["pollen_level"] = max((v for v in (pollen.get("tree"), pollen.get("grass"), pollen.get("weed")) if v is not None), default=None)
    if fires.get("data_source") == "nasa_firms":
        env["fires_nearby"] = fires.get("fires_within_100km")
        env["fire_risk_level"] = fires.get("fire_risk_level")
    return {k: v for k, v in env.items() if v is not None}


async def fetch_hourly_forecast(lat: float, lon: float) -> List[Dict[str, Any]]:
    """Hourly breathing risk for the next ~4 days from OpenWeather's free forecasts.

    Air quality comes from the Air Pollution forecast (hourly, about 4 days).
    Temperature comes from the 5 day / 3 hour weather forecast, matched to the
    nearest 3 hour step. Each hour gets the same calculate() as today, so a
    forecast hour and the current reading are scored the same way. Returns an
    empty list when the forecast is not available.
    """
    import os
    from datetime import datetime, timedelta, timezone
    from utils.http_retry import retrying_client

    key = os.getenv("OPENWEATHER_API_KEY")
    if not key:
        return []
    params = {"lat": lat, "lon": lon, "appid": key}
    async with retrying_client() as client:
        aq = await client.get("https://api.openweathermap.org/data/2.5/air_pollution/forecast", params=params)
        aq.raise_for_status()
        aq_list = (aq.json() or {}).get("list") or []
        try:
            wx = await client.get("https://api.openweathermap.org/data/2.5/forecast",
                                  params={**params, "units": "metric"})
            wx.raise_for_status()
            wx_json = wx.json() or {}
        except Exception:
            wx_json = {}

    wx_steps = [(s["dt"], (s.get("main") or {}).get("temp")) for s in wx_json.get("list") or [] if "dt" in s]
    offset = (wx_json.get("city") or {}).get("timezone")  # seconds from UTC, None if unknown

    hours = []
    for item in aq_list:
        dt = item.get("dt")
        c = item.get("components") or {}
        env = {"pm25": c.get("pm2_5"), "pm10": c.get("pm10"), "ozone": c.get("o3"), "no2": c.get("no2")}
        if wx_steps:
            nearest = min(wx_steps, key=lambda s: abs(s[0] - dt))
            if abs(nearest[0] - dt) <= 3 * 3600 and nearest[1] is not None:
                env["temperature"] = nearest[1]
        result = calculate({k: v for k, v in env.items() if v is not None})
        utc = datetime.fromtimestamp(dt, tz=timezone.utc)
        local = utc + timedelta(seconds=offset) if offset is not None else None
        hours.append({
            "dt": dt,
            "time_utc": utc.isoformat(),
            "local_date": local.strftime("%Y-%m-%d") if local else utc.strftime("%Y-%m-%d"),
            "local_hour": local.hour if local else None,
            "aqi": result["aqi"],
            "risk_score": result["risk_score"],
            "risk_level": result["risk_level"],
            "top_factors": result["top_factors"],
            "pm25": c.get("pm2_5"),
            "ozone": c.get("o3"),
            "temperature": env.get("temperature"),
        })
    return hours


def daily_from_hourly(hours: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Worst hour of each local day."""
    days: Dict[str, Dict[str, Any]] = {}
    for h in hours:
        if h["risk_score"] is None:
            continue
        d = days.get(h["local_date"])
        if d is None or h["risk_score"] > d["risk_score"]:
            days[h["local_date"]] = h
    return [
        {
            "date": date,
            "risk_score": h["risk_score"],
            "risk_level": h["risk_level"],
            "peak_aqi": h["aqi"],
            "peak_hour_local": h["local_hour"],
            "top_factors": h["top_factors"],
        }
        for date, h in sorted(days.items())
    ]
