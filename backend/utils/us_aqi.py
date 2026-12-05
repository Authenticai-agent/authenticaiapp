"""US EPA Air Quality Index from pollutant concentrations.

OpenWeather's own `aqi` field is a 1-5 European-style index driven mostly by
ozone, so mapping 3 -> 150 labelled clean air "Unhealthy for Sensitive
Groups". This computes the US AQI from the concentrations instead, using the
EPA breakpoints (PM2.5 as revised in 2024). Concentrations are current
readings, not 24 h or 8 h averages, so the result is an estimate of the
official AQI.
"""
from typing import Optional

# (concentration low, high, AQI low, high)
_PM25 = [(0.0, 9.0, 0, 50), (9.1, 35.4, 51, 100), (35.5, 55.4, 101, 150),
         (55.5, 125.4, 151, 200), (125.5, 225.4, 201, 300), (225.5, 325.4, 301, 500)]
_PM10 = [(0, 54, 0, 50), (55, 154, 51, 100), (155, 254, 101, 150),
         (255, 354, 151, 200), (355, 424, 201, 300), (425, 604, 301, 500)]
_O3_PPB = [(0, 54, 0, 50), (55, 70, 51, 100), (71, 85, 101, 150),
           (86, 105, 151, 200), (106, 200, 201, 300)]
_NO2_PPB = [(0, 53, 0, 50), (54, 100, 51, 100), (101, 360, 101, 150),
            (361, 649, 151, 200), (650, 1249, 201, 300), (1250, 2049, 301, 500)]

# ug/m3 -> ppb at 25 C: ppb = ug/m3 * 24.45 / molecular weight
_O3_FACTOR = 24.45 / 48.00
_NO2_FACTOR = 24.45 / 46.01


def _sub_index(value: Optional[float], table, decimals: int) -> Optional[int]:
    if value is None or value < 0:
        return None
    c = round(value, decimals) if decimals else float(int(value))
    for c_lo, c_hi, i_lo, i_hi in table:
        if c <= c_hi:
            c = max(c, c_lo)
            return round((i_hi - i_lo) / (c_hi - c_lo) * (c - c_lo) + i_lo)
    return 500


def us_aqi(components: dict) -> Optional[int]:
    """Highest sub-index of PM2.5, PM10, O3 and NO2 (OpenWeather ug/m3 keys)."""
    o3 = components.get("o3")
    no2 = components.get("no2")
    subs = [
        _sub_index(components.get("pm2_5"), _PM25, 1),
        _sub_index(components.get("pm10"), _PM10, 0),
        _sub_index(o3 * _O3_FACTOR if o3 is not None else None, _O3_PPB, 0),
        _sub_index(no2 * _NO2_FACTOR if no2 is not None else None, _NO2_PPB, 0),
    ]
    subs = [s for s in subs if s is not None]
    return max(subs) if subs else None


def aqi_category(aqi: int) -> str:
    if aqi <= 50:
        return "good"
    if aqi <= 100:
        return "moderate"
    if aqi <= 150:
        return "unhealthy_sensitive"
    if aqi <= 200:
        return "unhealthy"
    if aqi <= 300:
        return "very_unhealthy"
    return "hazardous"
