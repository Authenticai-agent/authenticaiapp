"""Breathing risk predictions.

Every number here comes from a live reading or a published forecast, scored
with services/breathing_risk.py, the same function the dashboard uses. When a
source does not answer, the endpoint says so instead of filling in values.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Dict, Any
from datetime import datetime, timezone
import logging

from services import breathing_risk
from utils.auth_utils import get_current_user
from models.schemas import User

logger = logging.getLogger(__name__)
router = APIRouter(tags=["predictions"])


async def current_risk(lat: float, lon: float) -> Dict[str, Any]:
    """Risk for right now, from the same readings as the comprehensive endpoint."""
    from routers.air_quality import get_air_quality_service
    data = await get_air_quality_service().get_comprehensive_environmental_data(lat, lon)
    if not data:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Environmental data is not available right now")
    env = breathing_risk.environment_from_comprehensive(data)
    return {"env": env, "risk": breathing_risk.calculate(env)}


def _factor_names(factors) -> list:
    return [f["factor"] for f in factors]


@router.get("/daily-forecast-test", response_model=Dict[str, Any])
async def get_daily_forecast(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    days: int = Query(4, description="Days to return. OpenWeather's free forecast covers about 4."),
    current_user: User = Depends(get_current_user)
):
    """Today's risk plus the worst hour of each forecast day."""
    try:
        now = await current_risk(lat, lon)
        try:
            hours = await breathing_risk.fetch_hourly_forecast(lat, lon)
        except Exception as e:
            logger.warning(f"Air quality forecast unavailable: {type(e).__name__}")
            hours = []
        daily = breathing_risk.daily_from_hourly(hours)

        risk = now["risk"]
        today_date = daily[0]["date"] if daily else datetime.now(timezone.utc).strftime("%Y-%m-%d")
        predictions = [{
            "date": today_date,
            "time_horizon": "Now",
            "prediction_time": datetime.now(timezone.utc).isoformat(),
            "risk_score": risk["risk_score"],
            "risk_level": risk["risk_level"],
            "aqi": risk["aqi"],
            "contributing_factors": _factor_names(risk["top_factors"]),
            "personalized_recommendations": [],
            "confidence_level": None,
            "emergency_indicators": [],
        }]
        for i, d in enumerate(daily[1:days], start=1):
            predictions.append({
                "date": d["date"],
                "time_horizon": f"+{i}d",
                "prediction_time": d["date"],
                "risk_score": d["risk_score"],
                "risk_level": d["risk_level"],
                "aqi": d["peak_aqi"],
                "peak_hour_local": d["peak_hour_local"],
                "contributing_factors": _factor_names(d["top_factors"]),
                "personalized_recommendations": [],
                "confidence_level": None,
                "emergency_indicators": [],
            })

        return {
            "summary": {
                "today_risk_score": risk["risk_score"],
                "today_risk_level": risk["risk_level"],
                "aqi": risk["aqi"],
                "basis": risk["basis"],
            },
            "daily_predictions": predictions,
            "forecast_available": bool(daily),
            "source": "OpenWeather current readings and Air Pollution forecast",
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error building daily forecast: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Forecast is not available right now")


@router.get("/risk-factors", response_model=Dict[str, Any])
async def get_risk_factors(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """What is driving today's risk, with the reading behind each factor."""
    now = await current_risk(lat, lon)
    risk = now["risk"]
    return {
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
        "aqi": risk["aqi"],
        "contributing_factors": risk["top_factors"],
        "not_measured": risk["missing"],
        "environmental_data": now["env"],
        "location": {"lat": lat, "lon": lon},
        "explanation": risk["basis"],
    }


async def flareup_risk_response(lat: float, lon: float) -> Dict[str, Any]:
    now = await current_risk(lat, lon)
    risk = now["risk"]
    if risk["risk_score"] is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                            detail="Air quality readings are not available, so there is no risk score")
    return {
        "risk_score": risk["risk_score"],
        "risk_level": risk["risk_level"],
        "aqi": risk["aqi"],
        "aqi_category": risk["aqi_category"],
        "top_factors": risk["top_factors"],
        "not_measured": risk["missing"],
        "basis": risk["basis"],
        "environmental_summary": now["env"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/flareup-risk", response_model=Dict[str, Any])
@router.post("/flareup-risk", response_model=Dict[str, Any])
async def get_flareup_risk(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """Today's breathing risk for the dashboard."""
    return await flareup_risk_response(lat, lon)


@router.get("/hourly-predictions", response_model=Dict[str, Any])
async def get_hourly_predictions(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude"),
    current_user: User = Depends(get_current_user)
):
    """Risk 6, 12 and 24 hours ahead and 2 and 3 days ahead, from the forecast."""
    now = await current_risk(lat, lon)
    try:
        hours = await breathing_risk.fetch_hourly_forecast(lat, lon)
    except Exception as e:
        logger.warning(f"Air quality forecast unavailable: {type(e).__name__}")
        hours = []

    predictions = []
    if hours:
        start = hours[0]["dt"]
        for label, ahead in (("6h", 6), ("12h", 12), ("24h", 24), ("2d", 48), ("3d", 72)):
            target = start + ahead * 3600
            h = min(hours, key=lambda x: abs(x["dt"] - target))
            if abs(h["dt"] - target) > 3600:
                continue  # beyond the forecast range
            predictions.append({
                "time_horizon": label,
                "risk_score": h["risk_score"],
                "risk_level": h["risk_level"],
                "aqi": h["aqi"],
                "key_factors": _factor_names(h["top_factors"]),
                "time": h["time_utc"],
            })

    scored = [h for h in hours if h["risk_score"] is not None]
    peak = max(scored, key=lambda h: h["risk_score"]) if scored else None
    low = min(scored, key=lambda h: h["risk_score"]) if scored else None
    return {
        "current_risk": {"score": now["risk"]["risk_score"], "level": now["risk"]["risk_level"],
                         "aqi": now["risk"]["aqi"]},
        "hourly_predictions": predictions,
        "executive_summary": {
            "peak_risk_time": peak["time_utc"] if peak else None,
            "lowest_risk_time": low["time_utc"] if low else None,
        },
        "forecast_available": bool(hours),
        "environmental_current": now["env"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
