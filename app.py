import streamlit as st
from pathlib import Path

from src.preprocessing import preprocess_emission_factors
from views.home import render as render_home
from views.assessment import render as render_assessment
from views.dashboard import render as render_dashboard
from views.simulator import render as render_simulator
from views.recommendations import render as render_recommendations
from views.analytics import render as render_analytics
from views.reports import render as render_reports
from views.about import render as render_about, render_methodology

st.set_page_config(page_title="EcoSense | Your footprint. Your future.", layout="wide")

css_path = Path(__file__).parent / "assets" / "style.css"
st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

DEFAULT_PROFILE = {
    "transport_mode": "Petrol car",
    "daily_distance": 20,
    "travel_days": 5,
    "public_transport_km": 0,
    "public_transport_mode": "Bus",
    "monthly_electricity": 180,
    "household_members": 2,
    "monthly_gas": 300,
    "renewable_percent": 10,
    "electricity_tariff": 0.30,
    "food_kg": {
        "Beef": 0.5, "Chicken": 1.0, "Fish": 0.5, "Dairy": 1.5,
        "Vegetables": 3.0, "Rice": 0.8, "Plant-based alternatives": 0.0,
    },
    "waste_kg": 5,
    "recycling_percent": 30,
    "food_waste_kg": 0.8,
}

if "profile" not in st.session_state:
    st.session_state.profile = DEFAULT_PROFILE.copy()
    st.session_state.profile["food_kg"] = DEFAULT_PROFILE["food_kg"].copy()

legacy_pages = {
    "Lifestyle Assessment": "Assessment",
    "Carbon Footprint Dashboard": "Dashboard",
    "What-If Simulator": "Simulator",
    "AI Recommendations": "Action Plan",
    "Sustainability Report": "Reports",
    "Analytics and Evaluation": "Evaluation",
}
st.session_state.page = legacy_pages.get(st.session_state.get("page", "Home"), st.session_state.get("page", "Home"))
if st.session_state.page not in {
    "Home", "Assessment", "Dashboard", "Simulator", "Action Plan",
    "Reports", "Methodology", "Evaluation", "About the Project",
}:
    st.session_state.page = "Home"


def _navigate(page: str) -> None:
    st.session_state.page = page


preprocess_emission_factors()

with st.container():
    nav_columns = st.columns([1.2, 0.65, 0.95, 1.0, 0.86, 0.95, 0.75, 1.1], vertical_alignment="center")
    with nav_columns[0]:
        st.button("EcoSense", key="nav_brand", help="Go to EcoSense home", on_click=_navigate, args=("Home",))
    nav_items = [
        ("Home", "Home"),
        ("Assessment", "Assessment"),
        ("Dashboard", "Dashboard"),
        ("Simulator", "Simulator"),
        ("Action Plan", "Action Plan"),
        ("Reports", "Reports"),
    ]
    for column, (label, destination) in zip(nav_columns[1:7], nav_items):
        with column:
            st.button(
                label,
                key=f"nav_{destination}",
                type="primary" if st.session_state.page == destination else "secondary",
                on_click=_navigate,
                args=(destination,),
            )
    with nav_columns[7]:
        with st.popover("Insights", use_container_width=True):
            st.button("Methodology & sources", use_container_width=True, on_click=_navigate, args=("Methodology",), key="insight_methodology")
            st.button("Evaluation", use_container_width=True, on_click=_navigate, args=("Evaluation",), key="insight_evaluation")
            st.button("About EcoSense", use_container_width=True, on_click=_navigate, args=("About the Project",), key="insight_about")

st.markdown('<div class="nav-rule"></div>', unsafe_allow_html=True)

renderers = {
    "Home": render_home,
    "Assessment": render_assessment,
    "Dashboard": render_dashboard,
    "Simulator": render_simulator,
    "Action Plan": render_recommendations,
    "Reports": render_reports,
    "Methodology": render_methodology,
    "Evaluation": render_analytics,
    "About the Project": render_about,
}
renderers[st.session_state.page]()
