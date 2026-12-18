import streamlit as st
from views.ui import image_data_uri, set_page

SAMPLE_PROFILE = {
    "transport_mode": "Petrol car", "daily_distance": 18, "travel_days": 5,
    "public_transport_km": 5, "public_transport_mode": "Bus",
    "monthly_electricity": 220, "household_members": 3, "monthly_gas": 300,
    "renewable_percent": 15, "electricity_tariff": 0.30,
    "food_kg": {"Beef": 0.8, "Chicken": 1.0, "Dairy": 1.5, "Rice": 0.7, "Vegetables": 3.5},
    "waste_kg": 5, "recycling_percent": 35, "food_waste_kg": 1.0,
}


def render():
    artwork = image_data_uri("eco-city.svg")
    st.markdown(
        f'<section class="hero-grid"><div class="hero-copy">'
        f'<span class="eyebrow">A more thoughtful way to live</span>'
        f'<h1>Your footprint.<br>Your future.</h1>'
        f'<p>Understand the everyday choices behind your estimated carbon footprint, '
        f'and find practical ways to make a difference.</p>'
        f'</div><img class="hero-art" src="{artwork}" alt="Illustrated sustainable neighborhood with homes, trees, a bicycle and wind turbines"></section>',
        unsafe_allow_html=True,
    )
    primary, secondary, _ = st.columns([1.5, 1.6, 4])
    with primary:
        if st.button("Calculate My Footprint", type="primary", use_container_width=True):
            st.session_state.sample_profile = False
            st.session_state.assessment_step = 0
            st.session_state.pop("result", None)
            st.session_state.pop("scenario", None)
            st.session_state.pop("recommendations", None)
            set_page("Assessment")
    with secondary:
        if st.button("Explore Sample Profile", use_container_width=True):
            st.session_state.profile = SAMPLE_PROFILE.copy()
            st.session_state.profile["food_kg"] = SAMPLE_PROFILE["food_kg"].copy()
            st.session_state.food_selected = {
                food for food, quantity in SAMPLE_PROFILE["food_kg"].items() if quantity > 0
            }
            st.session_state.sample_profile = True
            st.session_state.assessment_step = 4
            st.session_state.pop("result", None)
            st.session_state.pop("scenario", None)
            st.session_state.pop("recommendations", None)
            set_page("Assessment")

    st.markdown('<div class="section-heading"><span class="eyebrow">Your journey</span><h2>Small steps, a clearer picture.</h2><p>From the choices you make today to the changes you could try tomorrow.</p></div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="step-strip">'
        '<div class="step-item"><span class="step-number">01</span><strong>Share your routine</strong><p>A few lifestyle details help create a personal estimate across travel, home, food and waste.</p></div>'
        '<div class="step-item"><span class="step-number">02</span><strong>See what shapes it</strong><p>Explore a transparent breakdown based on published emission factors and your activity data.</p></div>'
        '<div class="step-item"><span class="step-number">03</span><strong>Try a different path</strong><p>Test possible lifestyle changes and build an action plan that fits your priorities.</p></div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<footer class="site-footer">EcoSense is an educational sustainability tool. '
        'Footprints and scenario savings are estimates, not measured outcomes.</footer>',
        unsafe_allow_html=True,
    )
