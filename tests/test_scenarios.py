from src.preprocessing import preprocess_emission_factors
from src.carbon_calculator import calculate_footprint
from src.scenario_simulator import simulate_scenario


def test_transport_switch_replaces_vehicle_activity():
    factors, _ = preprocess_emission_factors()
    profile = {
        "transport_mode": "Petrol car", "daily_distance": 20, "travel_days": 5,
        "public_transport_km": 0, "public_transport_mode": "Bus",
        "monthly_electricity": 100, "household_members": 2, "monthly_gas": 0,
        "renewable_percent": 0, "electricity_tariff": 0.30,
        "food_kg": {}, "waste_kg": 0, "recycling_percent": 0,
        "food_waste_kg": 0,
    }
    scenario = {"switch_transport": "Bus", "active_travel_percent": 0}
    original = calculate_footprint(profile, factors)
    changed = simulate_scenario(profile, scenario, factors)
    assert changed["profile"]["transport_mode"] == "Bus"
    assert changed["simulated"]["annual_kg"] <= original["annual_kg"]


def test_change_breakdown_has_independent_estimates():
    factors, _ = preprocess_emission_factors()
    profile = {
        "transport_mode": "Petrol car", "daily_distance": 20, "travel_days": 5,
        "public_transport_km": 0, "public_transport_mode": "Bus",
        "monthly_electricity": 100, "household_members": 2, "monthly_gas": 0,
        "renewable_percent": 0, "electricity_tariff": 0.30,
        "food_kg": {"Beef": 1.0, "Chicken": 1.0, "Fish": 0.5},
        "waste_kg": 5, "recycling_percent": 30,
        "food_waste_kg": 1.0,
    }
    scenario = {
        "car_reduction_percent": 20,
        "switch_transport": "Walking",
        "active_travel_percent": 10,
        "electricity_reduction_percent": 10,
        "meat_reduction_percent": 20,
        "recycling_increase_percent": 10,
        "food_waste_reduction_percent": 20,
    }
    result = simulate_scenario(profile, scenario, factors)
    estimates = result["changes"]["Estimated annual reduction kg CO2e"].tolist()

    assert len(estimates) == 6
    assert len(set(estimates)) > 1
