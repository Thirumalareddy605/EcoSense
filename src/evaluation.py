import time
import pandas as pd
from src.carbon_calculator import calculate_footprint
from src.scenario_simulator import simulate_scenario


SAMPLE_PROFILES = {
    "Car-dependent individual": {
        "transport_mode": "Petrol car", "daily_distance": 35, "travel_days": 5,
        "public_transport_km": 0, "public_transport_mode": "Bus",
        "monthly_electricity": 180, "household_members": 2, "monthly_gas": 400,
        "renewable_percent": 10, "electricity_tariff": 0.30,
        "food_kg": {"Beef": 1.2, "Chicken": 0.8, "Vegetables": 3.0, "Rice": 0.5},
        "waste_kg": 5, "recycling_percent": 20, "food_waste_kg": 1.0,
    },
    "Public transport commuter": {
        "transport_mode": "Bus", "daily_distance": 25, "travel_days": 5,
        "public_transport_km": 15, "public_transport_mode": "Train",
        "monthly_electricity": 140, "household_members": 2, "monthly_gas": 300,
        "renewable_percent": 30, "electricity_tariff": 0.30,
        "food_kg": {"Beef": 0.5, "Chicken": 0.8, "Vegetables": 4.0, "Rice": 0.5},
        "waste_kg": 4, "recycling_percent": 45, "food_waste_kg": 0.7,
    },
    "High household electricity consumer": {
        "transport_mode": "Walking", "daily_distance": 3, "travel_days": 5,
        "public_transport_km": 5, "public_transport_mode": "Bus",
        "monthly_electricity": 500, "household_members": 1, "monthly_gas": 100,
        "renewable_percent": 5, "electricity_tariff": 0.30,
        "food_kg": {"Chicken": 1.0, "Dairy": 1.5, "Vegetables": 3.0},
        "waste_kg": 4, "recycling_percent": 25, "food_waste_kg": 0.8,
    },
    "Meat-intensive dietary profile": {
        "transport_mode": "Diesel car", "daily_distance": 10, "travel_days": 4,
        "public_transport_km": 0, "public_transport_mode": "Bus",
        "monthly_electricity": 160, "household_members": 2, "monthly_gas": 250,
        "renewable_percent": 10, "electricity_tariff": 0.30,
        "food_kg": {"Beef": 2.5, "Chicken": 1.5, "Dairy": 2.0, "Vegetables": 2.0, "Rice": 0.8},
        "waste_kg": 5, "recycling_percent": 20, "food_waste_kg": 1.2,
    },
    "Environmentally conscious individual": {
        "transport_mode": "Bicycle", "daily_distance": 10, "travel_days": 5,
        "public_transport_km": 10, "public_transport_mode": "Train",
        "monthly_electricity": 80, "household_members": 1, "monthly_gas": 100,
        "renewable_percent": 100, "electricity_tariff": 0.30,
        "food_kg": {"Plant-based alternatives": 2.0, "Vegetables": 4.0, "Rice": 1.0},
        "waste_kg": 2, "recycling_percent": 90, "food_waste_kg": 0.2,
    },
}


def run_profile_evaluation(factors: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, profile in SAMPLE_PROFILES.items():
        original = calculate_footprint(profile, factors)
        largest_category = max(original["category_totals"], key=original["category_totals"].get)
        scenario = {
            "car_reduction_percent": 30,
            "electricity_reduction_percent": 15,
            "meat_reduction_percent": 30,
            "recycling_increase_percent": 20,
            "food_waste_reduction_percent": 30,
            "switch_transport": "No change",
            "active_travel_percent": 10,
        }
        simulated = simulate_scenario(profile, scenario, factors)
        rows.append({
            "Profile": name,
            "Annual tonnes CO2e": round(original["annual_tonnes"], 3),
            "Largest category": largest_category,
            "Simulated tonnes CO2e": round(simulated["simulated"]["annual_tonnes"], 3),
            "Percentage reduction": round(simulated["percentage_reduction"], 2),
        })
    return pd.DataFrame(rows)
