"""
Ultra-Lean Authenticai Backend for $14.99/month SaaS
Clean, consolidated endpoints without duplicates
"""

from fastapi import FastAPI, Query, Body, Request, Depends, HTTPException
from admin_endpoints import create_admin_endpoints
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import uvicorn
import os
import asyncio
from contextlib import asynccontextmanager
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from typing import Dict, Any, List
import httpx
from utils.auth_utils import get_current_user as require_user, require_user_scope
from models.schemas import User


logger = logging.getLogger(__name__)


def _require_same_user(user_id: str, current_user: User) -> None:
    """Reject requests for another user's data."""
    if str(current_user.id) != str(user_id):
        raise HTTPException(status_code=403, detail="Forbidden")

load_dotenv()

from utils.errors import configure_logging, public_error
configure_logging()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # The old background "intelligence" service filled gaps with random
    # readings and invented user profiles. It was removed; nothing else
    # needs to start here yet.
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Authenticai Ultra-Lean API",
    description="Optimized for $14.99/month SaaS with 87% margins",
    version="1.0.0-lean"
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Never return stack traces or internal error text to clients."""
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=500, content={"detail": public_error(exc)})

# CORS middleware - MUST BE FIRST (added first, runs last in FastAPI)
# Configure for production
allowed_origins_str = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,https://authenticai-app.netlify.app,https://authenticai.app")
allowed_origins = [origin.strip() for origin in allowed_origins_str.split(",")]
logger.info(f"✅ CORS allowed origins: {allowed_origins}")

# CORS middleware is added further down so it is the outermost layer.

# Rate Limiting Middleware (protects against brute force and API abuse)
from middleware.rate_limit import rate_limit_middleware
from utils.http_retry import retrying_client
app.middleware("http")(rate_limit_middleware)

# Security Headers Middleware
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        # Content Security Policy
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline';"
        return response

app.add_middleware(SecurityHeadersMiddleware)

# CORS must be added last so it wraps everything, including 429s from the
# rate limiter and 500s; otherwise browsers report those as CORS errors.
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,  # Includes Netlify domain
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=3600,  # Cache preflight requests for 1 hour
)

# Include routers
from routers.air_quality import router as air_quality_router
from routers.auth import router as auth_router
from routers.users import router as users_router
from routers.predictions import router as predictions_router
from routers.coaching import router as coaching_router
from routers.feedback import router as feedback_router
from routers.outcome_tracking import router as outcome_tracking_router
from routers.payments import router as payments_router
from routers.daily_briefing import router as daily_briefing_router
from routers.location_tracking import router as location_tracking_router
from routers.smart_home import router as smart_home_router
from routers.forecast import router as forecast_router
from routers.stripe_donations import router as stripe_router
from routers.monitoring import router as monitoring_router
from routers.wellness import router as wellness_router
from routers.admin import router as admin_router
from routers.inspirations import router as inspirations_router
from routers.affirmations import router as affirmations_router
from routers.challenges import router as challenges_router
from routers.wellness_reports import router as wellness_reports_router
from routers.contact import router as contact_router
from routers.pollution_defense import router as pollution_defense_router
from routers.calendar_integration import router as calendar_router
from routers.locations import router as locations_router
from routers.history import router as history_router
from routers.notifications import router as notifications_router

app.include_router(air_quality_router, prefix="/api/v1/air-quality", tags=["air-quality"])
app.include_router(auth_router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(users_router, prefix="/api/v1/users", tags=["users"])
app.include_router(predictions_router, prefix="/api/v1/predictions", tags=["predictions"])
app.include_router(coaching_router, prefix="/api/v1/coaching", tags=["coaching"])
app.include_router(feedback_router, prefix="/api/v1/feedback", tags=["feedback"])
app.include_router(outcome_tracking_router, prefix="/api/v1/outcome-tracking", tags=["outcome-tracking"])
app.include_router(payments_router, prefix="/api/v1/payments", tags=["payments"])
app.include_router(daily_briefing_router, prefix="/api/v1/daily-briefing", tags=["daily-briefing"])
app.include_router(location_tracking_router, prefix="/api/v1/location", tags=["location-tracking"])
app.include_router(smart_home_router, prefix="/api/v1/smart-home", tags=["smart-home"])
app.include_router(forecast_router, prefix="/api/v1", tags=["forecast"])
app.include_router(stripe_router, prefix="/api/v1/stripe", tags=["stripe"])
app.include_router(monitoring_router, prefix="/api/v1/monitoring", tags=["monitoring"])
app.include_router(wellness_router, prefix="/api/v1/wellness", tags=["wellness"], dependencies=[Depends(require_user_scope)])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["admin"])
app.include_router(inspirations_router, prefix="/api/v1/inspirations", tags=["inspirations"])
app.include_router(affirmations_router, prefix="/api/v1/affirmations", tags=["affirmations"])
app.include_router(challenges_router, prefix="/api/v1/challenges", tags=["challenges"])
app.include_router(wellness_reports_router, prefix="/api/v1/wellness-reports", tags=["wellness-reports"], dependencies=[Depends(require_user_scope)])
app.include_router(contact_router, prefix="/api/v1/contact", tags=["contact"])
app.include_router(pollution_defense_router, prefix="/api/v1/pollution-defense", tags=["pollution-defense"], dependencies=[Depends(require_user_scope)])
app.include_router(calendar_router, prefix="/api/v1/calendar", tags=["calendar"])
app.include_router(locations_router, prefix="/api/v1", tags=["locations"])
app.include_router(history_router, prefix="/api/v1", tags=["history"])
app.include_router(notifications_router, prefix="/api/v1", tags=["notifications"])

@app.get("/")
async def root():
    return {
        "message": "Authenticai Ultra-Lean API",
        "version": "1.0.0",
        "pricing": "$14.99/month",
        "status": "healthy"
    }

@app.get("/health")
async def health_check():
    """Liveness: the process is up. Used by Railway for deploys."""
    return {"status": "healthy", "optimized": True}


@app.get("/health/ready")
async def readiness_check():
    """Readiness: the database answers. Point uptime monitoring here."""
    from fastapi.responses import JSONResponse
    from database import get_admin_db

    def ping():
        get_admin_db().table("users").select("id").limit(1).execute()

    try:
        await asyncio.wait_for(asyncio.to_thread(ping), timeout=5)
        return {"status": "ready", "database": "ok"}
    except Exception as e:
        public_error(e)  # logs the redacted cause
        return JSONResponse(status_code=503, content={"status": "unavailable", "database": "error"})

@app.get("/api/v1/coaching/sessions")
async def get_coaching_sessions(limit: int = Query(10, description="Number of sessions to return")):
    """Coaching sessions are not stored anywhere yet, so there is nothing to list."""
    return {
        "sessions": [],
        "total_sessions": 0,
        "note": "Coaching sessions are not recorded yet.",
        "context": "coaching_sessions"
    }

@app.post("/api/v1/coaching/education-snippet")
async def get_education_snippet(request_data: Dict[str, Any]):
    """Get educational content snippet"""
    try:
        from datetime import datetime
        
        topic = request_data.get('topic', 'general')
        
        # Educational content snippets
        content_map = {
            'pollen': {
                "title": "Understanding Pollen and Asthma",
                "content": "Pollen grains are microscopic particles released by plants. When inhaled by people with asthma or allergies, they can trigger inflammatory responses in the airways.",
                "key_facts": [
                    "Thunderstorms can break pollen into smaller pieces that reach deeper into the lungs",
                    "Tree pollen peaks in spring, grass pollen in summer",
                    "Rain temporarily clears pollen but increases mold spores", 
                    "Wind speed affects pollen transport distance"
                ],
                "practical_tips": [
                    "Check pollen count before outdoor activities",
                    "Wear sunglasses to protect eyes from pollen contact",
                    "Change clothes after outdoor exposure",
                    "Keep windows closed during high pollen periods"
                ]
            },
            'ozone': {
                "title": "Ozone and Respiratory Health",
                "content": "Ground-level ozone forms when vehicle emissions react with sunlight. Unlike the protective ozone layer, ground ozone is harmful to breathe.",
                "key_facts": [
                    "Peak ozone levels occur 2-6 PM on sunny days",
                    "Ozone + PM2.5 creates synergistic health effects", 
                    "Children and elderly are most vulnerable",
                    "Breathing harder during exercise pulls more ozone into the lungs"
                ],
                "practical_tips": [
                    "Schedule outdoor activities before 10 AM",
                    "Use filtered air conditioning on high ozone days",
                    "Monitor local air quality forecasts",
                    "Reduce vehicle emissions when possible"
                ]
            },
            'pm25': {
                "title": "PM2.5 Fine Particles and Lung Health",
                "content": "PM2.5 particles are 30x smaller than human hair diameter. They penetrate deep into lungs and bloodstream, causing systemic inflammation.",
                "key_facts": [
                    "WHO 2021 guideline: 15 μg/m³ as a 24-hour average",
                    "Outdoor particles get indoors through windows, doors and ventilation",
                    "Wood stoves and fireplaces are a large source of PM2.5 in winter",
                    "Traffic pollution peaks during rush hours"
                ],
                "practical_tips": [
                    "Use high-efficiency air filters (HEPA/MERV 13+)",
                    "Avoid outdoor exercise during traffic rush",
                    "Create clean zones in bedrooms",
                    "Monitor indoor air quality with sensors"
                ]
            }
        }
        
        content = content_map.get(topic.lower(), content_map['pm25'])
        
        return {
            "education_snippet": content,
            "topic": topic,
            "context": "educational_content"
        }
        
    except Exception as e:
        return {"error": f"Failed to get education snippet: {public_error(e)}"}

@app.post("/api/v1/coaching/sessions/{session_id}/feedback")
async def submit_session_feedback(session_id: str, feedback_data: Dict[str, Any]):
    """Submit feedback for a coaching session"""
    try:
        from datetime import datetime
        
        feedback = feedback_data.get('feedback', 0)
        
        return {
            "session_id": session_id,
            "feedback_submitted": feedback,
            "timestamp": datetime.utcnow().isoformat(),
            "thank_you_message": "Thank you for your feedback! This helps us improve your coaching experience.",
            "context": "session_feedback"
        }
        
    except Exception as e:
        return {"error": f"Failed to submit feedback: {public_error(e)}"}

@app.get("/api/v1/location/travel-summary/{user_id}")
async def get_travel_summary(user_id: str, days: int = Query(7, description="Days to analyze"), current_user: User = Depends(require_user)):
    """Get comprehensive travel summary for user's location history"""
    _require_same_user(user_id, current_user)
    try:
        from services.location_intelligence import location_intelligence
        
        travel_summary = await location_intelligence.get_user_travel_summary(user_id, days)
        
        return travel_summary
        
    except Exception as e:
        return {"error": f"Travel summary failed: {public_error(e)}"}

# Initialize admin endpoints
create_admin_endpoints(app)

@app.get("/api/v1/history/predictions/{user_id}")
async def get_user_prediction_history(user_id: str, days: int = Query(3, description="Days of history to retrieve"), current_user: User = Depends(require_user)):
    """Get user's prediction history for review"""
    _require_same_user(user_id, current_user)
    try:
        from services.history_storage import history_storage
        
        history = history_storage.get_prediction_history(user_id, days)
        
        return {
            "user_id": user_id,
            "prediction_history": history,
            "total_predictions": len(history),
            "history_period_days": days,
            "context": "prediction_history_review"
        }
        
    except Exception as e:
        return {"error": f"Failed to get prediction history: {public_error(e)}"}

@app.get("/api/v1/history/recommendations/{user_id}")
async def get_user_recommendation_history(user_id: str, days: int = Query(3, description="Days of history to retrieve"), current_user: User = Depends(require_user)):
    """Get user's recommendation history for review"""
    _require_same_user(user_id, current_user)
    try:
        from services.history_storage import history_storage
        
        history = history_storage.get_recommendation_history(user_id, days)
        
        return {
            "user_id": user_id,
            "recommendation_history": history,
            "total_recommendations": len(history),
            "history_period_days": days,
            "context": "recommendation_history_review"
        }
        
    except Exception as e:
        return {"error": f"Failed to get recommendation history: {public_error(e)}"}

@app.get("/api/v1/history/summary/{user_id}")
async def get_user_history_summary(user_id: str, current_user: User = Depends(require_user)):
    """Get comprehensive 3-day history summary"""
    _require_same_user(user_id, current_user)
    try:
        from services.history_storage import history_storage
        
        summary = history_storage.get_history_summary(user_id)
        
        return summary
        
    except Exception as e:
        return {"error": f"Failed to get history summary: {public_error(e)}"}

@app.get("/api/v1/auth/logout")
async def logout_user():
    """Logout a user"""
    try:
        return {
            "status": "success",
            "message": "User logged out successfully",
            "auth_status": "logged_out"
        }
        
    except Exception as e:
        return {"error": f"Logout failed: {public_error(e)}"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        reload=True
    )