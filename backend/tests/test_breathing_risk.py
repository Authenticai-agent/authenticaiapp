"""Today's breathing risk must agree with the AQI shown next to it."""
import pytest

from services import breathing_risk
from utils.us_aqi import us_aqi


def test_good_aqi_gives_low_risk():
    # Readings like the Yuma report: AQI 50 "Good" used to score 68 "High".
    env = {"pm25": 8.0, "pm10": 20.0, "ozone": 100.0, "no2": 4.0, "temperature": 22}
    result = breathing_risk.calculate(env)
    assert result["aqi"] <= 50
    assert result["risk_level"] == "low"
    assert result["risk_score"] < 25


@pytest.mark.parametrize("aqi,level", [(0, "low"), (50, "low"), (51, "moderate"), (100, "moderate"),
                                       (101, "high"), (150, "high"), (151, "very_high"), (400, "very_high")])
def test_each_aqi_category_maps_to_one_risk_band(aqi, level):
    assert breathing_risk.calculate({"aqi": aqi})["risk_level"] == level


def test_uses_the_same_aqi_as_the_dashboard():
    components = {"pm2_5": 30.0, "pm10": 40.0, "o3": 120.0, "no2": 20.0}
    env = {"pm25": 30.0, "pm10": 40.0, "ozone": 120.0, "no2": 20.0}
    assert breathing_risk.calculate(env)["aqi"] == us_aqi(components)


def test_extra_conditions_raise_at_most_one_band():
    env = {"aqi": 50, "temperature": 40, "fires_nearby": 3, "pollen_risk": "very_high"}
    result = breathing_risk.calculate(env)
    assert result["risk_level"] == "moderate"
    assert result["risk_score"] <= 24 + breathing_risk.MAX_EXTRA_POINTS
    assert any("Heat" in f["factor"] for f in result["top_factors"])


def test_missing_readings_are_not_guessed():
    result = breathing_risk.calculate({"aqi": 30})
    assert set(result["missing"]) == {"pollen", "temperature", "fire detections"}
    assert len(result["top_factors"]) == 1


def test_no_air_quality_means_no_score():
    result = breathing_risk.calculate({"temperature": 25})
    assert result["risk_score"] is None
    assert result["risk_level"] == "unknown"


def test_environment_skips_unavailable_pollen_and_estimated_fires():
    data = {
        "air_quality": {"aqi": 42, "pm25": 5.0},
        "weather": {"temperature": 20, "humidity": None},
        "pollen": {"available": False, "overall_risk": None},
        "fires": {"data_source": None, "fires_within_100km": None},
    }
    env = breathing_risk.environment_from_comprehensive(data)
    assert env == {"aqi": 42, "pm25": 5.0, "temperature": 20}
