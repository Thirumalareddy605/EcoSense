import streamlit as st
import plotly.graph_objects as go
from src.data_loader import load_processed_factors
from src.scenario_simulator import simulate_scenario
from views.ui import section_heading

CONTROL_DEFAULTS = {
    "sim_car_reduction": 20,
    "sim_switch_transport": "No change",
    "sim_active_travel": 10,
    "sim_electricity_reduction": 10,
    "sim_meat_reduction": 20,
    "sim_recycling_increase": 10,
    "sim_food_waste_reduction": 20,
}


def _comparison_chart(scenario: dict) -> go.Figure:
    categories = list(scenario["original"]["category_totals"])
    original = scenario["original"]["category_totals"]
    simulated = scenario["simulated"]["category_totals"]
    fig = go.Figure()
    fig.add_bar(name="Your current estimate", x=categories, y=[original.get(c, 0) for c in categories],
                marker_color="#A8C5A0")
    fig.add_bar(name="With selected changes", x=categories, y=[simulated.get(c, 0) for c in categories],
                marker_color="#174C3C")
    fig.update_layout(
        barmode="group", height=330, margin={"l": 8, "r": 8, "t": 24, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "DM Sans, sans-serif", "color": "#26332D"},
        yaxis_title="kg CO2e per year", legend={"orientation": "h", "y": 1.12},
    )
    return fig


def _navigate_to(page: str) -> None:
    st.session_state.page = page


def render():
    if st.session_state.pop("sim_reset_pending", False):
        for key, value in CONTROL_DEFAULTS.items():
            st.session_state[key] = value
        st.session_state.simulation_values = CONTROL_DEFAULTS.copy()
        st.session_state.scenario_applied = False
        st.session_state.pop("scenario_applied_result", None)
    saved_controls = st.session_state.setdefault("simulation_values", CONTROL_DEFAULTS.copy())
    for key, default in CONTROL_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = saved_controls.get(key, default)

    section_heading(
        "Explore possibilities",
        "What if you changed one thing?",
        "Adjust the controls and see how your estimated footprint could shift. Your original assessment stays unchanged.",
    )
    if not st.session_state.get("result"):
        st.info("Complete your assessment to explore personalised scenarios.")
        return

    factors = load_processed_factors()
    profile = st.session_state.profile
    controls, impact = st.columns([0.9, 1.1], gap="large")
    with controls:
        st.markdown('<span class="eyebrow">Lifestyle adjustments</span>', unsafe_allow_html=True)
        st.slider("Reduce car travel", 0, 100, CONTROL_DEFAULTS["sim_car_reduction"], format="%d%%", key="sim_car_reduction")
        st.selectbox("Replace private travel with", ["No change", "Bus", "Train", "Bicycle", "Walking"], key="sim_switch_transport", index=0)
        st.slider("Replace car travel with active travel", 0, 100, CONTROL_DEFAULTS["sim_active_travel"], format="%d%%", key="sim_active_travel")
        st.slider("Reduce electricity use", 0, 100, CONTROL_DEFAULTS["sim_electricity_reduction"], format="%d%%", key="sim_electricity_reduction")
        st.slider("Reduce meat and fish consumption", 0, 100, CONTROL_DEFAULTS["sim_meat_reduction"], format="%d%%", key="sim_meat_reduction")
        st.slider("Increase recycling", 0, 100, CONTROL_DEFAULTS["sim_recycling_increase"], format="+%d points", key="sim_recycling_increase")
        st.slider("Reduce food waste", 0, 100, CONTROL_DEFAULTS["sim_food_waste_reduction"], format="%d%%", key="sim_food_waste_reduction")

    switch_transport = st.session_state.sim_switch_transport
    active_travel_percent = 0 if switch_transport != "No change" else st.session_state.sim_active_travel
    scenario_inputs = {
        "car_reduction_percent": st.session_state.sim_car_reduction,
        "switch_transport": switch_transport,
        "active_travel_percent": active_travel_percent,
        "electricity_reduction_percent": st.session_state.sim_electricity_reduction,
        "meat_reduction_percent": st.session_state.sim_meat_reduction,
        "recycling_increase_percent": st.session_state.sim_recycling_increase,
        "food_waste_reduction_percent": st.session_state.sim_food_waste_reduction,
    }
    st.session_state.simulation_values = {
        key: st.session_state[key] for key in CONTROL_DEFAULTS
    }
    current = simulate_scenario(profile, scenario_inputs, factors)
    st.session_state.scenario = current

    with impact:
        st.markdown('<span class="eyebrow">Your possible impact</span>', unsafe_allow_html=True)
        if current["savings_kg"] > 0:
            st.markdown(
                f'<div class="savings-display"><span>Estimated annual carbon savings</span>'
                f'<strong>{current["savings_kg"]:,.0f}</strong><em>kg CO2e / year</em></div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="savings-display"><span>Estimated annual carbon savings</span>'
                '<strong>0</strong><em>kg CO2e / year</em></div>',
                unsafe_allow_html=True,
            )
        before, after = st.columns(2)
        before.markdown(
            f'<div class="compare-number"><span>Current estimate</span><strong>{current["original"]["annual_tonnes"]:.2f}</strong><small>tonnes CO2e / year</small></div>',
            unsafe_allow_html=True,
        )
        after.markdown(
            f'<div class="compare-number after"><span>With these changes</span><strong>{current["simulated"]["annual_tonnes"]:.2f}</strong><small>tonnes CO2e / year</small></div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(_comparison_chart(current), use_container_width=True, config={"displayModeBar": False})
        st.caption(
            f"Estimated reduction: {current['percentage_reduction']:.1f}% · "
            f"Estimated electricity bill saving: {current['electricity_cost_savings_year']:.2f} currency units/year."
        )
        st.caption("Financial savings use the electricity tariff entered in your assessment. Currency units follow the tariff you provided.")

    left, right = st.columns([1, 3])
    with left:
        if st.button("Reset changes", use_container_width=True):
            st.session_state.sim_reset_pending = True
            st.rerun()
    with right:
        if st.button("Apply this scenario", type="primary", use_container_width=True):
            st.session_state.scenario_applied = True
            st.session_state.scenario_applied_result = current
    if st.session_state.get("scenario_applied"):
        st.success("Scenario saved for your action plan and sustainability report. Your original assessment remains unchanged.")
        st.button(
            "View my action plan",
            type="primary",
            use_container_width=True,
            on_click=_navigate_to,
            args=("Action Plan",),
            key="scenario_go_action_plan",
        )

    if not current["changes"].empty:
        with st.expander("See selected lifestyle changes"):
            st.dataframe(current["changes"], use_container_width=True, hide_index=True)
