import pandas as pd
import pytest
from src.preprocessing import preprocess_emission_factors
from src.carbon_calculator import calculate_footprint, validate_profile
from src.scenario_simulator import simulate_scenario


@pytest.fixture
def factors():
    factors, _ = preprocess_emission_factors()
    return factors


def base_profile():
    return {
        "transport_mode": "Petrol car", "daily_distance": 10, "travel_days": 5,
        "public_transport_km": 0, "public_transport_mode": "Bus",
        "monthly_electricity": 100, "household_members": 2, "monthly_gas": 0,
        "renewable_percent": 0, "electricity_tariff": 0.30,
        "food_kg": {"Beef": 1.0}, "waste_kg": 0,
        "recycling_percent": 0, "food_waste_kg": 0,
    }


def test_transport_calculation(factors):
    result = calculate_footprint(base_profile(), factors)
    expected = 10 * 5 * 52 * 0.17082
    transport = result["category_totals"]["Transportation"]
    assert abs(transport - expected) < 0.01


def test_shared_electricity_calculation(factors):
    profile = base_profile()
    result = calculate_footprint(profile, factors)
    expected = 100 * 12 * 0.20705 / 2
    assert abs(result["category_totals"]["Household Energy"] - expected) < 0.01


def test_food_calculation(factors):
    profile = base_profile()
    result = calculate_footprint(profile, factors)
    expected = 1.0 * 52 * 27.0
    assert abs(result["category_totals"]["Food"] - expected) < 0.01


def test_zero_input_scenario(factors):
    profile = base_profile()
    profile.update({
        "transport_mode": "Walking", "daily_distance": 0, "travel_days": 0,
        "monthly_electricity": 0, "monthly_gas": 0, "household_members": 1,
        "food_kg": {}, "waste_kg": 0, "food_waste_kg": 0,
    })
    result = calculate_footprint(profile, factors)
    assert result["annual_kg"] == 0


def test_percentage_reduction_safe(factors):
    profile = base_profile()
    profile.update({"transport_mode": "Walking", "daily_distance": 0,
                    "monthly_electricity": 0, "monthly_gas": 0,
                    "food_kg": {}, "waste_kg": 0, "food_waste_kg": 0})
    scenario = {"electricity_reduction_percent": 100}
    result = simulate_scenario(profile, scenario, factors)
    assert result["percentage_reduction"] == 0


def test_negative_input_validation():
    profile = base_profile()
    profile["daily_distance"] = -1
    validation = validate_profile(profile)
    assert not validation.valid
