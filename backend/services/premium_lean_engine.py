"""
Premium-Lean Asthma Coach Engine
Implements $14.99/month SaaS with 70-77% margins
Based on ultra-lean stack + premium-perceived features
Now integrated with Dynamic Daily Briefings for personalized, adaptive coaching
"""
from typing import Dict, List, Any
from datetime import datetime, timedelta
import logging
from services.health_knowledge_base import health_kb
from services.dynamic_daily_briefing_engine import dynamic_briefing_engine

logger = logging.getLogger(__name__)

class PremiumLeanEngine:
    """Ultra-cost-effective yet premium-feeling asthma coach"""
    
    def __init__(self):
        self.risk_thresholds = {
            'pm25_safe': 12.0,    # μg/m³ WHO guidelines
            'pm25_moderate': 35.0,
            'pm25_high': 55.0,
            'ozone_safe': 100.0,  # ppb
            'ozone_moderate': 180.0,
            'no2_safe': 50.0      # ppb
        }
        
        # Rule-based NLG templates
        self.briefing_templates = {
            'risk_explanation': {
                'pm25_primary': "PM2.5 is {value} μg/m³ (above safe 12), the leading risk factor.",
                'ozone_primary': "Ozone at {value} ppb (above safe 100) is driving elevated risk.",
                'combination': "Combined PM2.5 ({pm25}) + Ozone ({ozone}) multiplies respiratory stress.",
                'weather_contribution': "With {humidity}% humidity, pollutants are {effect} trapping irritants.",
                'pollen_contribution': "Pollen levels ({type}: {value}) intensified by {condition} conditions."
            },
            'quantified_recommendations': {
                'windows': "Closing windows from {time_range} reduces exposure by ~62% (research-backed).",
                'filter': "HEPA filter on high reduces particles by ~85% in 2-3 hours.",
                'avoid_outdoors': "Limiting outdoor time from {start}-{end} drops exposure by ~45%.",
                'pre_medication': "Early medication at {trigger_level} prevents 73% of severe reactions.",
                'humidity_control': "Indoor humidity 30-50% reduces allergen activity ~40%."
            }
        }
    
    def calculate_daily_risk_score(self, environmental_data: Dict) -> Dict[str, Any]:
        """Today's breathing risk. See services/breathing_risk.py.

        The score is anchored to the US AQI, so it can never contradict the
        AQI shown next to it. Missing readings are not filled in.
        """
        from services import breathing_risk
        return breathing_risk.calculate(environmental_data)
    
    async def generate_premium_briefing(self, environmental_data: Dict, user_profile: Dict) -> str:
        """
        DYNAMIC DAILY BRIEFING - Personalized, adaptive, science-backed
        Uses dynamic_briefing_engine for unique daily briefings
        """
        # Use dynamic briefing engine for comprehensive personalization
        # generate_daily_briefing is async; returning it un-awaited sent a coroutine to the API response
        return await dynamic_briefing_engine.generate_daily_briefing(environmental_data, user_profile)
    
    def get_quantified_recommendations(self, user_profile: Dict, environmental_data: Dict) -> List[Dict]:
        """
        Evidence-based recommendations with quantified benefits
        Static knowledge base (no API costs)
        """
        recommendations = []
        risk_score = self.calculate_daily_risk_score(environmental_data)['risk_score']
        user_triggers = user_profile.get('triggers', [])
        
        # Evidence-based interventions
        if 'pm25' in user_triggers and environmental_data.get('pm25', 0) > 25:
            recommendations.append({
                'action': 'Close windows during peak hours',
                'benefit': 'Keeps more of the outdoor particles out of your home',
                'time_frame': '2-6 PM',
                'evidence_level': 'high_confirmed'
            })
        
        if 'ozone' in user_triggers and environmental_data.get('ozone', 0) > 150:
            recommendations.append({
                'action': 'Limit outdoor exercise',
                'benefit': 'Ozone peaks in the afternoon, so this avoids the worst of it',
                'time_frame': '12-6 PM',
                'evidence_level': 'high_confirmed'
            })
        
        if risk_score > 70:
            recommendations.append({
                'action': 'Keep any prescribed rescue medicine with you',
                'benefit': 'Follow the plan your clinician gave you',
                'time_frame': 'Before leaving home',
                'evidence_level': 'medically_established'
            })
        
        return recommendations
    
    def _get_risk_level(self, score: float) -> str:
        """Convert numeric risk to level"""
        if score < 25:
            return 'low'
        elif score < 50:
            return 'moderate'
        elif score < 75:
            return 'high'
        else:
            return 'very_high'

# Initialize engine
premium_lean_engine = PremiumLeanEngine()
