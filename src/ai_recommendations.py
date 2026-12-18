import json
import time
import os
from dotenv import load_dotenv
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

load_dotenv()

GEMINI_REQUEST_TIMEOUT_SECONDS = 60
GEMINI_REQUEST_TIMEOUT_MS = GEMINI_REQUEST_TIMEOUT_SECONDS * 1000


def _get_setting(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name, default)
    except StreamlitSecretNotFoundError:
        return default


def generate_gemini_recommendations(payload: dict) -> dict:
    api_key = _get_setting("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY")

    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise RuntimeError("Google GenAI SDK is not installed") from exc

    model_name = _get_setting("GEMINI_MODEL", "gemini-3.8-flash")
    prompt = (
        "Act as a practical sustainability coach, not a calculator. Use the supplied "
        "lifestyle context to create specific, useful advice that fits this person's "
        "existing routine. Do not repeat profile measurements, summarize the data, "
        "calculate or mention emissions, percentages, carbon savings, or financial "
        "savings. Do not recommend an action already listed under "
        "already_selected_changes. Only recommend changes relevant to the supplied "
        "activities; do not assume location, budget, health needs, or access to services. "
        "Return strict JSON with exactly these keys: recommendations (three to five "
        "distinct objects with title, priority, explanation, short_term, long_term), "
        "seven_day_plan (seven distinct strings). Each explanation must connect the "
        "suggestion to a lifestyle detail without repeating its number. Make short_term "
        "a concrete action that can be tried this week, and long_term a realistic habit "
        "or follow-up. Make the seven-day actions varied, specific, and not duplicates "
        "of one another. Use only high, medium, or low priority. Do not include a summary. "
        f"Lifestyle context: {json.dumps(payload, ensure_ascii=False)}"
    )
    started = time.perf_counter()
    with genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=GEMINI_REQUEST_TIMEOUT_MS,
            retry_options=types.HttpRetryOptions(attempts=1),
        ),
    ) as client:
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
    elapsed = time.perf_counter() - started
    text = response.text.strip()
    data = json.loads(text)

    required = {"recommendations", "seven_day_plan"}
    if not required.issubset(data):
        raise ValueError("Gemini response is missing required fields")
    recommendations = data["recommendations"]
    if not isinstance(recommendations, list) or not 3 <= len(recommendations) <= 5:
        raise ValueError("Gemini recommendations are invalid")
    required_recommendation_fields = {
        "title", "priority", "explanation", "short_term", "long_term",
    }
    for recommendation in recommendations:
        if not isinstance(recommendation, dict) or not required_recommendation_fields.issubset(recommendation):
            raise ValueError("Gemini recommendation is missing required fields")
        if recommendation["priority"].lower() not in {"high", "medium", "low"}:
            raise ValueError("Gemini recommendation priority is invalid")
        if any(not isinstance(recommendation[field], str) or not recommendation[field].strip()
               for field in required_recommendation_fields - {"priority"}):
            raise ValueError("Gemini recommendation text is invalid")

    seven_day_plan = data["seven_day_plan"]
    if (not isinstance(seven_day_plan, list) or len(seven_day_plan) != 7
            or any(not isinstance(action, str) or not action.strip() for action in seven_day_plan)):
        raise ValueError("Gemini action plan is invalid")
    data.pop("summary", None)
    data["source"] = "gemini"
    data["response_time_seconds"] = elapsed
    return data
