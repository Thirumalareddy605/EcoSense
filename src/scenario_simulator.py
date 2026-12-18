import copy
import pandas as pd
from src.carbon_calculator import calculate_footprint


def simulate_scenario(original_profile: dict, scenario: dict, factors: pd.DataFrame) -> dict:
    profile = copy.deepcopy(original_profile)
    changes = []
    car_modes = {"Petrol car", "Diesel car", "Electric vehicle", "Motorcycle"}

    car_reduction = float(scenario.get("car_reduction_percent", 0))
    if car_reduction > 0 and profile.get("transport_mode") in car_modes:
        old_km = float(profile.get("daily_distance", 0))
        new_km = old_km * (1 - car_reduction / 100)
        profile["daily_distance"] = new_km
        changes.append({
            "Lifestyle change": f"Reduce car travel by {car_reduction:.0f}%",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "car_reduction_percent",
        })

    switch_to = scenario.get("switch_transport")
    if switch_to and switch_to != "No change" and profile.get("transport_mode") in car_modes:
        if switch_to in {"Bus", "Train"}:
            profile["transport_mode"] = switch_to
        elif switch_to in {"Bicycle", "Walking"}:
            profile["transport_mode"] = switch_to
            profile["daily_distance"] = 0
        changes.append({
            "Lifestyle change": f"Switch private vehicle travel to {switch_to}",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "switch_transport",
        })

    active_modes = 0 if switch_to and switch_to != "No change" else scenario.get("active_travel_percent", 0)
    if active_modes > 0:
        original_km = float(profile.get("daily_distance", 0))
        replaced = original_km * active_modes / 100
        profile["daily_distance"] = max(0.0, original_km - replaced)
        changes.append({
            "Lifestyle change": f"Replace {active_modes:.0f}% of private travel with walking/cycling",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "active_travel_percent",
        })

    electricity_reduction = float(scenario.get("electricity_reduction_percent", 0))
    if electricity_reduction > 0:
        old_kwh = float(profile.get("monthly_electricity", 0))
        profile["monthly_electricity"] = old_kwh * (1 - electricity_reduction / 100)
        changes.append({
            "Lifestyle change": f"Reduce electricity use by {electricity_reduction:.0f}%",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "electricity_reduction_percent",
        })

    meat_reduction = float(scenario.get("meat_reduction_percent", 0))
    if meat_reduction > 0:
        for food in ("Beef", "Chicken", "Fish"):
            if food in profile["food_kg"]:
                old = float(profile["food_kg"][food])
                profile["food_kg"][food] = old * (1 - meat_reduction / 100)
        changes.append({
            "Lifestyle change": f"Reduce meat and fish consumption by {meat_reduction:.0f}%",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "meat_reduction_percent",
        })

    recycling_increase = float(scenario.get("recycling_increase_percent", 0))
    if recycling_increase > 0:
        profile["recycling_percent"] = min(
            100.0,
            float(profile.get("recycling_percent", 0)) + recycling_increase,
        )
        changes.append({
            "Lifestyle change": f"Increase recycling by {recycling_increase:.0f} percentage points",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "recycling_increase_percent",
        })

    food_waste_reduction = float(scenario.get("food_waste_reduction_percent", 0))
    if food_waste_reduction > 0:
        profile["food_waste_kg"] = float(profile.get("food_waste_kg", 0)) * (
            1 - food_waste_reduction / 100
        )
        changes.append({
            "Lifestyle change": f"Reduce food waste by {food_waste_reduction:.0f}%",
            "Estimated annual reduction kg CO2e": 0.0,
            "_scenario_key": "food_waste_reduction_percent",
        })

    baseline = calculate_footprint(original_profile, factors)
    simulated = calculate_footprint(profile, factors)
    savings = max(0.0, baseline["annual_kg"] - simulated["annual_kg"])
    percentage = (savings / baseline["annual_kg"] * 100) if baseline["annual_kg"] > 0 else 0.0

    for change in changes:
        isolated_profile = copy.deepcopy(original_profile)
        scenario_key = change["_scenario_key"]

        if scenario_key == "car_reduction_percent":
            isolated_profile["daily_distance"] = float(original_profile.get("daily_distance", 0)) * (
                1 - car_reduction / 100
            )
        elif scenario_key == "switch_transport":
            isolated_profile["transport_mode"] = switch_to
            if switch_to in {"Bicycle", "Walking"}:
                isolated_profile["daily_distance"] = 0
        elif scenario_key == "active_travel_percent":
            original_km = float(original_profile.get("daily_distance", 0))
            isolated_profile["daily_distance"] = max(
                0.0,
                original_km * (1 - active_modes / 100),
            )
        elif scenario_key == "electricity_reduction_percent":
            isolated_profile["monthly_electricity"] = float(
                original_profile.get("monthly_electricity", 0)
            ) * (1 - electricity_reduction / 100)
        elif scenario_key == "meat_reduction_percent":
            for food in ("Beef", "Chicken", "Fish"):
                if food in isolated_profile["food_kg"]:
                    isolated_profile["food_kg"][food] *= 1 - meat_reduction / 100
        elif scenario_key == "recycling_increase_percent":
            isolated_profile["recycling_percent"] = min(
                100.0,
                float(original_profile.get("recycling_percent", 0)) + recycling_increase,
            )
        elif scenario_key == "food_waste_reduction_percent":
            isolated_profile["food_waste_kg"] = float(
                original_profile.get("food_waste_kg", 0)
            ) * (1 - food_waste_reduction / 100)

        isolated_result = calculate_footprint(isolated_profile, factors)
        isolated_savings = max(
            0.0,
            baseline["annual_kg"] - isolated_result["annual_kg"],
        )
        change["Estimated annual reduction kg CO2e"] = round(isolated_savings, 2)
        change.pop("_scenario_key", None)

    monthly_kwh_saved = max(
        0.0,
        float(original_profile.get("monthly_electricity", 0))
        - float(profile.get("monthly_electricity", 0)),
    )
    tariff = float(original_profile.get("electricity_tariff", 0))

    return {
        "original": baseline,
        "simulated": simulated,
        "savings_kg": savings,
        "percentage_reduction": percentage,
        "electricity_savings_kwh_month": monthly_kwh_saved,
        "electricity_cost_savings_year": monthly_kwh_saved * 12 * tariff,
        "changes": pd.DataFrame(changes),
        "profile": profile,
    }
