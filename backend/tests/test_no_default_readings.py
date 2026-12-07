"""Missing readings must never be replaced with assumed values."""
from services.action_variations import action_variations
from services.daily_briefing_engine import daily_briefing_engine
from services.dynamic_daily_briefing_engine import dynamic_briefing_engine
from services.education_engine import education_engine
from services.engagement_engine import engagement_engine
from services.personalized_action_engine import personalized_action_engine


def test_briefing_features_leave_out_missing_readings():
    features = daily_briefing_engine._extract_features({
        "air_quality": {"pm25": 12.0},
        "weather": {},
    })
    assert features == {"pm25": 12.0}


def test_no_interactions_without_humidity_or_temperature():
    result = daily_briefing_engine.analyze_pollutant_interactions(
        {"air_quality": {"pm25": 10.0}, "pollen": {"tree": 4, "grass": 4}}, {}
    )
    assert result["interactions"] == {}


def test_explanation_without_readings_says_not_available():
    text = dynamic_briefing_engine._build_explanation({}, {})
    assert text == "Air quality readings are not available right now."


def test_primary_risk_needs_real_readings():
    assert dynamic_briefing_engine._determine_primary_risk({}) is None


def test_action_plan_skips_humidity_and_temperature_advice_when_missing():
    for _ in range(20):
        actions = action_variations.get_action_plan("weather", {}, {})
        for action in actions:
            assert "humidity" not in action.lower()
            assert "🥶" not in action and "🥵" not in action


def test_action_context_has_no_assumed_values():
    context = personalized_action_engine._extract_environmental_context({"air_quality": {"aqi": 80}})
    assert context == {"aqi": 80}


def test_education_skips_weather_factors_when_missing():
    factors = education_engine._extract_key_factors({"air_quality": {"pm25": 5.0}})
    assert factors == []


def test_no_aqi_alerts_without_an_aqi_reading():
    assert engagement_engine._generate_opportunity_alerts({"air_quality": {}}, {}) == []
    safety = engagement_engine._generate_safety_alerts({"air_quality": {}}, {})
    assert not any("AQI" in alert["message"] for alert in safety)


def test_no_timezone_without_a_saved_location():
    from services.dynamic_daily_briefing_engine import _local_timezone
    assert _local_timezone({}) is None
    assert _local_timezone({"lat": 51.5, "lon": -0.12}) == "Europe/London"


def test_missing_asthma_severity_is_not_assumed_moderate():
    context = personalized_action_engine._extract_user_context({}, "u1")
    assert context["asthma_severity"] == "unknown"
    assert context["age"] is None
    assert personalized_action_engine._get_user_cluster(context) == "general_population"


def test_action_plan_has_no_unsourced_percentages():
    import re
    plan = daily_briefing_engine._generate_personalized_action_plan(
        {"air_quality": {"pm25": 60.0}, "weather": {"humidity": 80}},
        {"triggers": ["pm25"]},
        {},
    )
    assert "estimated_benefit" not in plan
    assert plan["actions"]
    for action in plan["actions"]:
        assert not re.search(r"\d+%", action["benefit"])


def test_wellness_tips_quote_no_unsourced_percentages():
    import re
    from services.wellness_variations import wellness_variations
    allowed = re.compile(r"99\.97%|30-50%")
    for tips in vars(wellness_variations).values():
        if isinstance(tips, list):
            for tip in tips:
                assert not re.search(r"\d+%", allowed.sub("", tip)), tip


def test_explanation_quotes_no_effect_sizes():
    import re
    text = dynamic_briefing_engine._build_explanation({
        "pm25": 40.0, "pm10": 80.0, "ozone": 90.0, "no2": 60.0, "so2": 80.0,
        "pollen_level": 70.0, "humidity": 80.0, "temperature": 33.0,
        "wind_speed": 5.0, "precipitation": 6.0, "uv_index": 9.0, "pressure": 1025.0,
    }, {})
    # Readings themselves may be shown ("80%" humidity); no other percentages
    assert not re.search(r"\d+%", text.replace("80%", "")), text
