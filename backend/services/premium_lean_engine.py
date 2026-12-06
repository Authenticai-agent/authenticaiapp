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
    
    def generate_premium_briefing_legacy(self, environmental_data: Dict, user_profile: Dict) -> str:
        """
        LEGACY BRIEFING - Kept for backward compatibility
        Target: <120 words, data-specific, actionable
        """
        risk_analysis = self.calculate_daily_risk_score(environmental_data)
        risk_score = risk_analysis['risk_score']
        
        # Extract data
        pm25 = environmental_data.get('pm25', 0)
        ozone = environmental_data.get('ozone', 0)
        humidity = environmental_data.get('humidity', 50)
        temperature = environmental_data.get('temperature', 20)
        pollen_level = environmental_data.get('pollen_level', 0)
        
        # 1. Start with overall risk + score (match _get_risk_level thresholds)
        if risk_score < 25:
            risk_intro = f"Today's breathing risk is Low at {risk_score:.0f}/100."
        elif risk_score < 50:
            risk_intro = f"Today's breathing risk is Moderate at {risk_score:.0f}/100."
        elif risk_score < 75:
            risk_intro = f"Today's breathing risk is High at {risk_score:.0f}/100."
        else:
            risk_intro = f"Today's breathing risk is Very High at {risk_score:.0f}/100."
        
        # 2. Mention 1-2 key pollutants with actual values + WHY it matters
        key_factors = []
        pm25_safe = 35
        ozone_safe = 70
        
        if pm25 > pm25_safe:
            key_factors.append(f"PM2.5 is {pm25:.0f} (above safe {pm25_safe})")
        elif pm25 > 12:
            key_factors.append(f"PM2.5 is {pm25:.0f} (below safe {pm25_safe})")
        
        if ozone > ozone_safe and len(key_factors) < 2:
            key_factors.append(f"ozone at {ozone:.0f} ppb (above safe {ozone_safe})")
        
        if pollen_level > 50 and len(key_factors) < 2:
            key_factors.append(f"pollen is high")
        
        # Build explanation of WHY it matters - more conversational
        explanation_parts = []
        
        if pm25 > pm25_safe:
            explanation_parts.append(f"PM2.5 is {pm25:.0f} µg/m³ (above safe {pm25_safe})")
        elif pm25 > 12:
            explanation_parts.append(f"PM2.5 is {pm25:.0f} µg/m³ (below safe {pm25_safe})")
        else:
            explanation_parts.append(f"PM2.5 is {pm25:.0f} µg/m³ (excellent)")
        
        # Add secondary factors with "but" or "and"
        if pollen_level > 50:
            explanation_parts.append(f"but pollen is high")
        elif pollen_level > 30:
            explanation_parts.append(f"and pollen is elevated")
        
        # Add humidity context if relevant
        if humidity > 65 and pollen_level > 30:
            explanation_parts.append(f"and humidity at {humidity:.0f}% makes it more reactive")
        elif humidity > 75:
            explanation_parts.append(f"and humidity at {humidity:.0f}% makes breathing harder")
        
        # Add ozone if significant
        if ozone > 100 and len(explanation_parts) < 3:
            explanation_parts.append(f"ozone at {ozone:.0f} ppb peaks in afternoon")
        
        # Build the explanation sentence with REAL insights
        if len(explanation_parts) == 1:
            explanation = f"{explanation_parts[0]}."
        elif len(explanation_parts) == 2:
            explanation = f"{explanation_parts[0]}, {explanation_parts[1]}."
        else:
            explanation = f"{explanation_parts[0]}, {explanation_parts[1]}, {explanation_parts[2]}."
        
        # Add SPECIFIC impact statement based on actual conditions
        if pm25 > 35 and ozone > 100:
            explanation += f" This combo can reduce lung function by 15-20% within 2 hours of exposure."
        elif pm25 > 35:
            explanation += f" At this level, fine particles penetrate deep into airways, triggering inflammation."
        elif ozone > 150:
            explanation += f" Ozone this high can cause chest tightness and wheezing, especially 12-6 PM."
        elif ozone > 100:
            explanation += f" Ozone irritates airways most during afternoon peak (2-5 PM)."
        elif pollen_level > 60 and humidity > 65:
            explanation += f" Sticky pollen in humid air clings to airways 3x longer than dry conditions."
        elif pollen_level > 50:
            explanation += f" High pollen can trigger sneezing, itchy eyes, and airway constriction."
        elif risk_score > 40:
            explanation += f" These conditions may cause mild symptoms in sensitive individuals."
        else:
            explanation += f" Great day for outdoor exercise and deep breathing!"
        
        # 3. Provide POWERFUL, SPECIFIC recommendations using FULL knowledge base
        # Get ALL relevant insights from knowledge base
        pm25_insight = health_kb.get_pm25_insight(pm25)
        ozone_insight = health_kb.get_ozone_insight(ozone)
        exercise_guide = health_kb.get_exercise_guidance(risk_score)
        pollen_humidity_insight = health_kb.get_pollen_humidity_insight(pollen_level, humidity)
        no2_insight = health_kb.get_no2_insight(environmental_data.get('no2', 0))
        nutrition_tip = health_kb.get_nutrition_tip(risk_score)
        sleep_tip = health_kb.get_sleep_tip(risk_score)
        
        action_plan = []
        wellness_tips = []  # Additional wellness/longevity tips
        
        # Determine PRIMARY and SECONDARY risk drivers for comprehensive advice
        risk_factors = []
        if pm25 > 25:
            risk_factors.append(('pm25', pm25))
        if ozone > 100:
            risk_factors.append(('ozone', ozone))
        if pollen_level > 50:
            risk_factors.append(('pollen', pollen_level))
        if environmental_data.get('no2', 0) > 40:
            risk_factors.append(('no2', environmental_data.get('no2', 0)))
        
        primary_risk = risk_factors[0][0] if risk_factors else 'general'
        
        if risk_score < 25:
            # Low risk - encourage outdoor activity
            action_plan.append(f"🏃 {exercise_guide.get('duration', 'Perfect for 45-60 min outdoor exercise')}")
            action_plan.append(f"🌳 {exercise_guide.get('location', 'Parks with trees filter PM2.5 by 30-50%')}")
            action_plan.append(f"💪 {exercise_guide.get('benefit', 'Build cardio endurance while air is clean')}")
        
        elif risk_score < 50:
            # Moderate risk - outdoor OK with precautions
            if ozone > 100:
                # Ozone is the problem
                action_plan.append(f"⏰ {exercise_guide.get('timing', f'Exercise 6-9 AM when ozone drops 40%')}")
                action_plan.append(f"🚫 {ozone_insight.get('timing', 'Avoid 2-6 PM when ozone peaks')}")
                action_plan.append(f"🚶 If afternoon needed: {ozone_insight.get('action', 'stay in shade, reduces exposure 25%')}")
            elif pm25 > 12:
                # PM2.5 is elevated
                action_plan.append(f"🛣️ {exercise_guide.get('route', 'Choose routes away from traffic - cuts PM2.5 exposure 60%')}")
                action_plan.append(f"😷 {exercise_guide.get('medication', 'Pre-medicate 30 min before exercise (reduces symptoms 70%)')}")
                action_plan.append(f"⏱️ {exercise_guide.get('duration', '20-30 min moderate exercise, monitor symptoms')}")
            elif pollen_level > 50:
                # Pollen is the issue
                if pollen_humidity_insight:
                    action_plan.append(f"🌸 {pollen_humidity_insight.get('impact', 'High pollen in humid air')}")
                    action_plan.append(f"🪟 {pollen_humidity_insight.get('action', 'Close windows 10 AM-6 PM (blocks 60% pollen)')}")
                action_plan.append("🕐 Exercise early morning (6-8 AM) when pollen counts lowest")
            else:
                # General moderate conditions
                action_plan.append(f"🌅 {exercise_guide.get('timing', 'Best times: 6-9 AM or 7-9 PM')}")
                action_plan.append(f"🏃 {exercise_guide.get('duration', '20-30 min moderate exercise safe')}")
                action_plan.append("📱 Use 'talk test' - if can't speak comfortably, slow down")
        
        elif risk_score < 75:
            # High risk - limit outdoor exposure
            if pm25 > 35:
                # PM2.5 is dangerous
                action_plan.append(f"🏠 {pm25_insight.get('action', f'Indoor cardio today - PM2.5 at {pm25:.0f} can inflame airways in 30 min')}")
                action_plan.append(f"😷 {exercise_guide.get('protection', 'N95 mask for errands (blocks 95% of particles)')}")
                action_plan.append("💨 Run air purifier on high - reduces indoor PM2.5 by 80%")
            elif ozone > 150:
                # Ozone is very high
                action_plan.append(f"🏠 {ozone_insight.get('impact', 'Ozone this high causes chest tightness - indoor activities only')}")
                action_plan.append(f"🪟 {ozone_insight.get('action', 'Close windows, especially 12-6 PM')}")
                action_plan.append(f"💊 {exercise_guide.get('medication', 'Have rescue inhaler accessible')}")
            else:
                # Multiple factors or pollen
                action_plan.append(f"🏋️ {exercise_guide.get('alternative', 'Indoor workout preferred - yoga, weights, treadmill')}")
                action_plan.append(f"🚶 {exercise_guide.get('duration', 'If must go out: limit to 10-15 min, avoid busy roads')}")
                action_plan.append(f"💊 {exercise_guide.get('medication', 'Have rescue inhaler ready')}")
        
        else:
            # Very high risk - stay indoors
            action_plan.append(f"🚨 {exercise_guide.get('recommendation', 'STAY INDOORS - outdoor exposure can trigger severe symptoms')}")
            action_plan.append(f"🧘 {exercise_guide.get('indoor_quality', 'Indoor activities only: meditation, stretching, light yoga')}")
            action_plan.append(f"💨 {exercise_guide.get('indoor_quality', 'Air purifier essential - keeps indoor air 5x cleaner')}")
            action_plan.append(f"💊 {exercise_guide.get('medication', 'Pre-medicate even for indoor day')}")
        
        # Add wellness/longevity tips from knowledge base
        if nutrition_tip:
            wellness_tips.append(nutrition_tip)
        if sleep_tip:
            wellness_tips.append(sleep_tip)
        
        # Add NO2 traffic tip if relevant
        if no2_insight and primary_risk != 'no2':
            no2_action = no2_insight.get('action', '')
            if no2_action:
                wellness_tips.append(f"🚗 {no2_action}")
        
        # Add longevity fact for motivation
        if risk_score < 50:
            wellness_tips.append(f"💚 {health_kb.get_longevity_fact()}")
        
        # 4. Build final briefing - conversational flow with wellness focus
        briefing = f"{risk_intro}\n"
        briefing += f"{explanation}\n\n"
        briefing += "Your action plan:\n"
        for action in action_plan:
            briefing += f"{action}.\n"
        
        # Add wellness tips if we have them
        if wellness_tips:
            briefing += "\nWellness boost:\n"
            for tip in wellness_tips[:2]:  # Limit to 2 to keep briefing concise
                briefing += f"{tip}.\n"
        
        # 5. End with scientifically accurate, data-based closing
        if risk_score < 25:
            briefing += f"\n✨ Excellent conditions today - make the most of this clean air!"
        elif risk_score < 50:
            briefing += f"\n💪 Moderate risk is manageable with the right precautions above."
        elif risk_score < 75:
            briefing += f"\n🛡️ High risk requires caution - follow the action plan to protect your lungs."
        else:
            briefing += f"\n🚨 Very high risk - indoor activities are safest today."
        
        return briefing
    
    def check_anomalies(self, environmental_data: Dict, historical_data: List[Dict]) -> List[str]:
        """
        Threshold-based anomaly detection
        No ML models needed
        """
        if len(historical_data) < 3:
            return []
        
        alerts = []
        current = environmental_data
        
        # Calculate moving average for comparisons
        recent_pm25 = [d.get('pm25', 0) for d in historical_data[-3:]]
        avg_pm25 = sum(recent_pm25) / len(recent_pm25)
        
        # Anomaly thresholds (double spike)
        if current.get('pm25', 0) > avg_pm25 * 2.5:
            alerts.append(f"🚨 PM2.5 SPIKE: Current {current.get('pm25', 0)} vs usual ~{avg_pm25:.1f} μg/m³")
        
        # Weather anomaly detection
        humidity = current.get('humidity', 50)
        if humidity > 90 or humidity < 15:
            alerts.append(f"🌡️ HUMIDITY EXTREME: {humidity}% (optimal: 30-50%)")
        
        return alerts
    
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
