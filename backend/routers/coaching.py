"""
Ultra-Lean Coaching Router for $14.99/month SaaS
Consolidated endpoints - NO duplicates
"""

from fastapi import APIRouter, HTTPException, status, Query, Depends
from typing import Dict, Any
from datetime import datetime
import logging
from services.premium_lean_engine import premium_lean_engine
from services import breathing_risk

logger = logging.getLogger(__name__)
router = APIRouter(tags=["coaching"])

@router.get("/daily-briefing", response_model=Dict[str, Any])
async def get_daily_briefing_test(
    lat: float = Query(..., description="Latitude"),
    lon: float = Query(..., description="Longitude")
):
    """SINGLE daily briefing endpoint - consolidation of duplicates"""
    try:
        # Get real environmental data from air quality service
        from routers.air_quality import get_air_quality_service
        air_service = get_air_quality_service()
        comprehensive_data = await air_service.get_comprehensive_environmental_data(lat, lon)
        
        if not comprehensive_data:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Environmental data unavailable")
        
        # Extract environmental data from comprehensive response
        # Real readings only; missing values are left out, not guessed.
        environmental_data = breathing_risk.environment_from_comprehensive(comprehensive_data)
        
        # Debug logging
        logger.info(f"Location: {lat}, {lon}")
        logger.info(f"Environmental data: {environmental_data}")
        
        user_profile = {}
        
        briefing = await premium_lean_engine.generate_premium_briefing(environmental_data, user_profile)
        risk_analysis = premium_lean_engine.calculate_daily_risk_score(environmental_data)
        risk_score = risk_analysis['risk_score']
        top_factors = risk_analysis.get('top_factors', [])
        
        return {
            "briefing": briefing,
            "risk_score": risk_score,
            "risk_level": risk_analysis['risk_level'],
            "top_factors": top_factors,
            "timestamp": datetime.utcnow().isoformat(),
            "engine": "premium-lean-unified"
        }
        
    except Exception as e:
        logger.error(f"Error generating briefing: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate briefing"
        )
