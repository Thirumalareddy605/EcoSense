from dataclasses import dataclass
from typing import Dict, Iterable
import pandas as pd


@dataclass
class ValidationResult:
    valid: bool
    errors: list[str]


def validate_profile(profile: dict) -> ValidationResult:
    errors = []
    numeric_fields = [
        "daily_distance", "travel_days", "public_transport_km",
        "monthly_electricity", "household_members",
        "monthly_gas", "waste_kg", "recycling_percent", "food_waste_kg",
    ]
    for field in numeric_fields:
        value = profile.get(field, 0)
        if value is None or not isinstance(value, (int, float)):
            errors.append(f"{field} must be numeric")
        elif value < 0:
            errors.append(f"{field} cannot be negative")

    for field in ["travel_days"]:
        if profile.get(field, 0) > 7:
            errors.append("Travel days cannot exceed 7 per week")
    if not 0 <= profile.get("recycling_percent", 0) <= 100:
        errors.append("Recycling percentage must be between 0 and 100")
    if profile.get("household_members", 1) < 1:
        errors.append("Household members must be at least 1")
    if profile.get("renewable_percent", 0) and not 0 <= profile["renewable_percent"] <= 100:
        errors.append("Renewable percentage must be between 0 and 100")

    food = profile.get("food_kg", {})
    if isinstance(food, dict):
        for name, quantity in food.items():
            if quantity is None or not isinstance(quantity, (int, float)):
                errors.append(f"{name} food quantity must be numeric")
            elif quantity < 0:
                errors.append(f"{name} food quantity cannot be negative")
    return ValidationResult(not errors, errors)


def _factor(df: pd.DataFrame, category: str, activity: str) -> tuple[float, str, str]:
    matches = df[(df["category"] == category) & (df["activity"] == activity)]
    if matches.empty:
        return 0.0, "Missing emission factor", "Not available"
    row = matches.iloc[0]
    return float(row["emission_factor"]), str(row["unit"]), str(row["source"])


def calculate_footprint(profile: dict, factors: pd.DataFrame) -> dict:
    validation = validate_profile(profile)
    if not validation.valid:
        raise ValueError("; ".join(validation.errors))

    breakdown = []

    def add(category, activity, quantity, unit, emissions, factor, factor_unit, source):
        breakdown.append({
            "Category": category,
            "Activity": activity,
            "Activity quantity": quantity,
            "Activity unit": unit,
            "Emission factor": factor,
            "Factor unit": factor_unit,
            "Annual kg CO2e": emissions,
            "Dataset source": source,
        })

    mode = profile.get("transport_mode", "Walking")
    car_modes = {"Petrol car", "Diesel car", "Electric vehicle", "Motorcycle"}
    daily_distance = float(profile.get("daily_distance", 0))
    travel_days = float(profile.get("travel_days", 0))
    annual_travel_km = daily_distance * travel_days * 52

    if mode in car_modes or mode in {"Bus", "Train"}:
        factor, factor_unit, source = _factor(factors, "Transportation", mode)
        transport_emissions = annual_travel_km * factor
        add("Transportation", mode, annual_travel_km, "vehicle-km/year",
            transport_emissions, factor, factor_unit, source)
    elif mode in {"Bicycle", "Walking"}:
        factor, factor_unit, source = _factor(factors, "Transportation", mode)
        transport_emissions = annual_travel_km * factor
        add("Transportation", mode, annual_travel_km, "vehicle-km/year",
            transport_emissions, factor, factor_unit, source)
    else:
        transport_emissions = 0.0

    public_km = float(profile.get("public_transport_km", 0))
    if public_km > 0:
        public_mode = profile.get("public_transport_mode", "Bus")
        factor, factor_unit, source = _factor(factors, "Transportation", public_mode)
        emissions = public_km * 52 * factor
        add("Transportation", public_mode, public_km * 52, "passenger-km/year",
            emissions, factor, factor_unit, source)
        transport_emissions += emissions

    members = max(float(profile.get("household_members", 1)), 1)
    electricity_kwh = float(profile.get("monthly_electricity", 0))
    renewable_percent = float(profile.get("renewable_percent", 0))
    effective_kwh = electricity_kwh * (1 - renewable_percent / 100)
    factor, factor_unit, source = _factor(factors, "Household Energy", "Electricity")
    electricity_emissions = effective_kwh * 12 * factor / members
    add("Household Energy", "Electricity", effective_kwh * 12 / members,
        "kWh/person/year", electricity_emissions, factor, factor_unit, source)

    gas_kwh = float(profile.get("monthly_gas", 0))
    gas_factor, gas_unit, gas_source = _factor(factors, "Household Energy", "Natural gas")
    gas_emissions = gas_kwh * 12 * gas_factor / members
    add("Household Energy", "Natural gas", gas_kwh * 12 / members,
        "kWh/person/year", gas_emissions, gas_factor, gas_unit, gas_source)
    household_emissions = electricity_emissions + gas_emissions

    food_emissions = 0.0
    for food, kg_per_week in profile.get("food_kg", {}).items():
        factor, factor_unit, source = _factor(factors, "Food", food)
        annual_quantity = float(kg_per_week) * 52
        emissions = annual_quantity * factor
        add("Food", food, annual_quantity, "kg/person/year",
            emissions, factor, factor_unit, source)
        food_emissions += emissions

    waste_kg = float(profile.get("waste_kg", 0))
    recycling_percent = float(profile.get("recycling_percent", 0))
    general_kg = waste_kg * (1 - recycling_percent / 100)
    waste_factor, waste_unit, waste_source = _factor(factors, "Waste", "General waste")
    waste_emissions = general_kg * 52 * waste_factor
    add("Waste", "Residual waste", general_kg * 52, "kg/person/year",
        waste_emissions, waste_factor, waste_unit, waste_source)

    food_waste_kg = float(profile.get("food_waste_kg", 0))
    food_waste_emissions = food_waste_kg * 52 * waste_factor
    if food_waste_kg > 0:
        add("Waste", "Food waste", food_waste_kg * 52, "kg/person/year",
            food_waste_emissions, waste_factor, waste_unit, waste_source)
    waste_emissions += food_waste_emissions

    breakdown_df = pd.DataFrame(breakdown)
    category_totals = breakdown_df.groupby("Category", as_index=False)["Annual kg CO2e"].sum()
    category_map = dict(zip(category_totals["Category"], category_totals["Annual kg CO2e"]))
    annual_kg = sum(category_map.values())
    annual_tonnes = annual_kg / 1000

    highest_activity = ""
    if not breakdown_df.empty:
        highest_activity = breakdown_df.sort_values("Annual kg CO2e", ascending=False).iloc[0]["Activity"]

    return {
        "daily_kg": annual_kg / 365,
        "monthly_kg": annual_kg / 12,
        "annual_kg": annual_kg,
        "annual_tonnes": annual_tonnes,
        "category_totals": category_map,
        "highest_activity": highest_activity,
        "breakdown": breakdown_df,
    }
