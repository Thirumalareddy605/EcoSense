import json
import pandas as pd
import streamlit as st
from google.genai.errors import ServerError

from src.ai_recommendations import (
    GEMINI_REQUEST_TIMEOUT_MS,
    GEMINI_REQUEST_TIMEOUT_SECONDS,
    _get_setting,
    generate_gemini_recommendations,
)
from views.recommendations import _build_gemini_context, _gemini_failure_reason


def test_gemini_request_uses_finite_timeout(monkeypatch):
    from google import genai
    from google.genai import types

    captured = {}
    response_data = {
        "recommendations": [
            {
                "title": f"Make a practical change {index}",
                "priority": "medium",
                "explanation": "This fits an activity in your routine.",
                "short_term": "Try one manageable change this week.",
                "long_term": "Build the change into a regular habit.",
            }
            for index in range(3)
        ],
        "seven_day_plan": [f"Day {index}: Try one practical action." for index in range(1, 8)],
    }

    class FakeModel:
        def generate_content(self, **kwargs):
            captured["request"] = kwargs
            return type("Response", (), {"text": json.dumps(response_data)})()

    class FakeClient:
        def __init__(self, **kwargs):
            captured["client"] = kwargs
            self.models = FakeModel()

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.setattr(genai, "Client", FakeClient)
    monkeypatch.setattr(types, "HttpOptions", lambda **kwargs: kwargs)
    monkeypatch.setattr(types, "HttpRetryOptions", lambda **kwargs: kwargs)
    monkeypatch.setattr(types, "GenerateContentConfig", lambda **kwargs: kwargs)

    result = generate_gemini_recommendations({"food_kg_per_week": {"Beef": 0.8}})

    assert result["source"] == "gemini"
    assert captured["client"]["http_options"]["timeout"] == GEMINI_REQUEST_TIMEOUT_MS
    assert captured["client"]["http_options"]["retry_options"]["attempts"] == 1
    assert GEMINI_REQUEST_TIMEOUT_MS == GEMINI_REQUEST_TIMEOUT_SECONDS * 1000
    assert captured["request"]["model"] == "test-model"
    assert "Do not include a summary" in captured["request"]["contents"]


def test_gemini_settings_fall_back_to_streamlit_secrets(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setattr(st, "secrets", {"GEMINI_MODEL": "deployed-model"})

    assert _get_setting("GEMINI_MODEL", "default-model") == "deployed-model"
    assert _get_setting("UNSET_SETTING", "default-model") == "default-model"


def test_gemini_context_sends_lifestyle_details_without_emission_totals():
    profile = {
        "transport_mode": "Petrol car",
        "daily_distance": 18,
        "travel_days": 5,
        "public_transport_mode": "Bus",
        "public_transport_km": 5,
        "monthly_electricity": 220,
        "monthly_gas": 300,
        "household_members": 3,
        "renewable_percent": 15,
        "food_kg": {"Beef": 0.8, "Vegetables": 3.5, "Rice": 0},
        "waste_kg": 5,
        "recycling_percent": 35,
        "food_waste_kg": 1,
    }
    result = {
        "annual_kg": 3000,
        "highest_activity": "Beef",
        "breakdown": pd.DataFrame([
            {"Category": "Food", "Activity": "Beef", "Annual kg CO2e": 1800},
        ]),
    }
    applied_scenario = {
        "savings_kg": 500,
        "changes": pd.DataFrame([
            {
                "Lifestyle change": "Reduce meat and fish consumption by 20%",
                "Estimated annual reduction kg CO2e": 200,
            },
        ]),
    }

    context = _build_gemini_context(profile, result, applied_scenario)

    assert context["largest_activity"] == {"category": "Food", "activity": "Beef"}
    assert context["food_kg_per_week"] == {"Beef": 0.8, "Vegetables": 3.5}
    assert context["already_selected_changes"] == ["Reduce meat and fish consumption by 20%"]
    assert "annual_kg" not in context
    assert "savings_kg" not in context
    assert "Annual kg CO2e" not in str(context)


def test_gemini_errors_explain_not_found_service_unavailable_and_timeout():
    not_found = type("ApiError", (Exception,), {"code": 404})()
    unavailable = type("ApiError", (Exception,), {"code": 503})()
    gateway_timeout = type("ApiError", (Exception,), {"code": 504})()
    server_error = ServerError(500, {"status": "INTERNAL", "message": "Temporary failure"})

    assert "404 Not Found" in _gemini_failure_reason(not_found)
    assert "temporarily unavailable (503)" in _gemini_failure_reason(unavailable)
    assert "gateway timed out (504)" in _gemini_failure_reason(gateway_timeout)
    assert "server error (500)" in _gemini_failure_reason(server_error)
    assert "timed out after 60 seconds" in _gemini_failure_reason(TimeoutError())
    assert "deployment secrets" in _gemini_failure_reason(RuntimeError("Missing GEMINI_API_KEY"))
