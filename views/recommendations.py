import streamlit as st
import pandas as pd
from src.ai_recommendations import (
    GEMINI_REQUEST_TIMEOUT_SECONDS,
    generate_gemini_recommendations,
)
from src.rule_based_recommendations import generate_rule_recommendations
from src.data_loader import load_processed_factors
from src.scenario_simulator import simulate_scenario
from views.ui import section_heading
from views.ui import set_page


def _gemini_failure_reason(error: Exception) -> str:
    if str(error) == "Missing GEMINI_API_KEY":
        return "GEMINI_API_KEY is not configured in the app's deployment secrets"
    if str(error) == "Google GenAI SDK is not installed":
        return "Google GenAI SDK is missing from the deployed dependencies"
    if isinstance(error, TimeoutError) or type(error).__name__ in {"DeadlineExceeded", "Timeout"}:
        return f"request timed out after {GEMINI_REQUEST_TIMEOUT_SECONDS} seconds"

    status_code = getattr(error, "code", None)
    if not isinstance(status_code, int):
        status_code = getattr(getattr(error, "response", None), "status_code", None)
    if status_code == 404:
        return "404 Not Found; check that the model is available to this API key"
    if status_code == 429:
        return "API rate or quota limit reached (429)"
    if status_code == 503:
        return "temporarily unavailable (503)"
    if status_code == 504:
        return "gateway timed out (504); try again later"
    if status_code in {401, 403}:
        return f"API key authorization failed ({status_code})"
    if isinstance(status_code, int) and 500 <= status_code < 600:
        return f"server error ({status_code}); try again later"
    return f"request failed ({type(error).__name__})"


def _build_gemini_context(profile: dict, result: dict, applied_scenario: dict | None) -> dict:
    breakdown = result.get("breakdown")
    largest_activity = {}
    if isinstance(breakdown, pd.DataFrame) and not breakdown.empty:
        row = breakdown.loc[breakdown["Annual kg CO2e"].idxmax()]
        largest_activity = {
            "category": str(row["Category"]),
            "activity": str(row["Activity"]),
        }
    elif result.get("highest_activity"):
        largest_activity = {"activity": str(result["highest_activity"])}

    food_quantities = profile.get("food_kg", {})
    selected_foods = {
        food: round(float(quantity), 1)
        for food, quantity in food_quantities.items()
        if float(quantity) > 0
    } if isinstance(food_quantities, dict) else {}

    applied_changes = []
    if applied_scenario:
        changes = applied_scenario.get("changes")
        if isinstance(changes, pd.DataFrame) and "Lifestyle change" in changes:
            applied_changes = changes["Lifestyle change"].astype(str).tolist()

    return {
        "largest_activity": largest_activity,
        "transport": {
            "primary_mode": profile.get("transport_mode"),
            "distance_km_per_travel_day": round(float(profile.get("daily_distance", 0)), 1),
            "travel_days_per_week": int(profile.get("travel_days", 0)),
            "additional_public_transport_mode": profile.get("public_transport_mode"),
            "additional_public_transport_km_per_week": round(
                float(profile.get("public_transport_km", 0)), 1,
            ),
        },
        "home": {
            "electricity_kwh_per_month": round(float(profile.get("monthly_electricity", 0)), 1),
            "natural_gas_kwh_per_month": round(float(profile.get("monthly_gas", 0)), 1),
            "people_sharing_home": int(profile.get("household_members", 1)),
            "renewable_electricity_percent": int(profile.get("renewable_percent", 0)),
        },
        "food_kg_per_week": selected_foods,
        "waste": {
            "general_kg_per_week": round(float(profile.get("waste_kg", 0)), 1),
            "recycled_percent": int(profile.get("recycling_percent", 0)),
            "food_waste_kg_per_week": round(float(profile.get("food_waste_kg", 0)), 1),
        },
        "already_selected_changes": applied_changes,
    }


def _recommendations_for_profile(result: dict) -> dict:
    current = st.session_state.get("recommendations")
    if current:
        return current
    current = generate_rule_recommendations(result)
    st.session_state.recommendations = current
    return current


def _save_recommendation_completion(index: int) -> None:
    completed = set(st.session_state.get("recommendation_completion", set()))
    key = f"recommendation_done_{index}"
    if st.session_state.get(key, False):
        completed.add(index)
    else:
        completed.discard(index)
    st.session_state.recommendation_completion = completed


def _save_challenge_completion(index: int) -> None:
    completed = set(st.session_state.get("challenge_completion", set()))
    key = f"challenge_day_{index}"
    if st.session_state.get(key, False):
        completed.add(index)
    else:
        completed.discard(index)
    st.session_state.challenge_completion = completed


def _action_saving(item: dict, profile: dict, factors: pd.DataFrame) -> tuple[float, str] | None:
    text = f"{item.get('title', '')} {item.get('explanation', '')}".lower()
    if any(word in text for word in ("transport", "car travel", "commute", "journey")):
        scenario = {"car_reduction_percent": 20}
        assumption = "20% less primary travel"
    elif any(word in text for word in ("electricity", "energy", "heating", "household")):
        scenario = {"electricity_reduction_percent": 20}
        assumption = "20% less electricity use"
    elif any(word in text for word in ("waste", "recycl", "reusable")):
        scenario = {"recycling_increase_percent": 10, "food_waste_reduction_percent": 20}
        assumption = "10 points more recycling and 20% less food waste"
    elif any(word in text for word in ("food", "meat", "diet", "meal")):
        scenario = {"meat_reduction_percent": 20}
        assumption = "20% less meat and fish"
    else:
        return None

    estimate = simulate_scenario(profile, scenario, factors)
    return estimate["savings_kg"], assumption


def render():
    section_heading(
        "Your action plan",
        "A more sustainable week, your way.",
        "Practical ideas shaped around your footprint. Choose what feels manageable and track your progress as you go.",
    )
    result = st.session_state.get("result")
    if not result:
        st.info("Complete your assessment to receive a personalised action plan.")
        return

    controls, status = st.columns([1.3, 2], vertical_alignment="center")
    with controls:
        generate_ai = st.button("Personalise with Gemini", type="primary", use_container_width=True)
    if generate_ai:
        payload = _build_gemini_context(
            st.session_state.profile,
            result,
            st.session_state.get("scenario_applied_result"),
        )
        with st.status("Connecting to Gemini", expanded=True) as request_status:
            request_status.write(
                "Sending your lifestyle details to create tailored actions and a seven-day plan."
            )
            request_status.write(
                f"The request will stop after {GEMINI_REQUEST_TIMEOUT_SECONDS} seconds if Gemini does not respond."
            )
            try:
                recommendations = generate_gemini_recommendations(payload)
            except Exception as exc:
                st.session_state.recommendations = generate_rule_recommendations(result)
                reason = _gemini_failure_reason(exc)
                st.session_state.recommendation_fallback_reason = reason
                request_status.update(
                    label="Gemini did not respond; showing rule-based recommendations.",
                    state="error",
                    expanded=True,
                )
                request_status.write(f"Reason: {reason}. Your assessment and recommendations are still available.")
            else:
                st.session_state.recommendations = recommendations
                st.session_state.pop("recommendation_fallback_reason", None)
                request_status.update(
                    label=f"Gemini responded in {recommendations['response_time_seconds']:.1f} seconds.",
                    state="complete",
                    expanded=False,
                )

    data = _recommendations_for_profile(result)
    with status:
        if data.get("source") == "gemini":
            elapsed = data.get("response_time_seconds")
            st.success(
                f"Personalised response generated by Gemini in {elapsed:.1f} seconds."
                if elapsed is not None
                else "Personalised response generated by Gemini."
            )
        else:
            reason = st.session_state.get("recommendation_fallback_reason")
            label = (
                f"Deterministic rule-based action plan. Gemini {reason}; using this plan instead."
                if reason
                else "Deterministic rule-based action plan. Generate with Gemini to request an AI response."
            )
            st.info(label)

    recommendations = data["recommendations"]
    factors = load_processed_factors()
    profile = st.session_state.profile
    st.markdown('<span class="eyebrow">Your roadmap</span>', unsafe_allow_html=True)
    if data.get("source") == "gemini":
        st.caption(
            "Suggestions are tailored to your routine. Emissions and savings remain calculated by EcoSense."
        )
    completed = 0
    saved_completion = st.session_state.get("recommendation_completion", set())
    for index, item in enumerate(recommendations):
        key = f"recommendation_done_{index}"
        if key not in st.session_state:
            st.session_state[key] = index in saved_completion
        with st.container(key=f"recommendation_item_{index}"):
            top, check = st.columns([5, 1], vertical_alignment="center")
            with top:
                st.markdown(f"**{item['title']}** · `{item['priority'].title()} priority`")
            with check:
                st.checkbox(
                    "Done", key=key, label_visibility="collapsed",
                    on_change=_save_recommendation_completion, args=(index,),
                )
            if st.session_state.get(key):
                completed += 1
            with st.expander("Why this fits · See actions"):
                st.write(item["explanation"])
                saving = _action_saving(item, profile, factors)
                if saving is not None:
                    amount, assumption = saving
                    st.caption(
                        f"Independent scenario estimate: about {amount:,.0f} kg CO2e/year "
                        f"for {assumption}. This is calculated separately from other actions "
                        "and is not a guaranteed or cumulative saving."
                    )
                short, long = st.columns(2)
                short.markdown(f"**Try soon**  \n{item['short_term']}")
                long.markdown(f"**Build over time**  \n{item['long_term']}")

    st.markdown('<div class="progress-label"><span>Your roadmap progress</span><strong>{}/{}</strong></div>'.format(completed, len(recommendations)), unsafe_allow_html=True)
    st.progress(completed / len(recommendations) if recommendations else 0)

    scenario = st.session_state.get("scenario_applied_result")
    if scenario:
        st.markdown(
            f'<div class="insight-panel"><span class="eyebrow">Scenario estimate</span>'
            f'<p>The combination of changes currently selected in the simulator could reduce this estimate by '
            f'<strong>{scenario["savings_kg"]:,.0f} kg CO2e per year</strong>. '
            f'This is an overall scenario estimate, not a saving assigned to any individual recommendation.</p></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<div class="section-heading"><span class="eyebrow">A seven-day challenge</span><h2>One small action a day.</h2><p>Mark each day complete as you try it. This tracks your intentions, not verified environmental savings.</p></div>', unsafe_allow_html=True)
    plan = data.get("seven_day_plan", [])
    saved_days = st.session_state.get("challenge_completion", set())
    for index in range(len(plan)):
        key = f"challenge_day_{index}"
        if key not in st.session_state:
            st.session_state[key] = index in saved_days
    daily_done = sum(index in saved_days for index in range(len(plan)))
    if plan:
        st.caption(f"{daily_done} of {len(plan)} actions marked complete")
        for index, action in enumerate(plan):
            st.checkbox(
                action, key=f"challenge_day_{index}",
                on_change=_save_challenge_completion, args=(index,),
            )
    st.caption("Recommendations are educational estimates. Simulated reductions do not guarantee changes in actual emissions.")
    st.markdown('<div style="height: 8px"></div>', unsafe_allow_html=True)
    st.button(
        "View Sustainability Report",
        type="primary",
        use_container_width=True,
        on_click=set_page,
        args=("Reports",),
        key="action_plan_go_report",
    )
