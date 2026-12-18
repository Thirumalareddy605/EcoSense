import streamlit as st
from src.data_loader import load_processed_factors
from src.carbon_calculator import calculate_footprint
from views.ui import choice_illustration, section_heading, set_page

STEPS = ["Travel", "Home", "Food", "Waste", "Review"]
TRANSPORT_MODES = [
    "Petrol car", "Diesel car", "Electric vehicle", "Bus",
    "Train", "Motorcycle", "Bicycle", "Walking",
]
FOOD_OPTIONS = [
    "Beef", "Chicken", "Fish", "Dairy", "Vegetables", "Rice",
    "Plant-based alternatives",
]


def _step_controls(step: int, total: int) -> None:
    st.markdown(
        f'<div class="assessment-progress"><span style="width:{step / total * 100:.0f}%"></span></div>',
        unsafe_allow_html=True,
    )
    st.caption(f"STEP {step} OF {total}  ·  {STEPS[step - 1]}")


def _transport_step(profile: dict) -> None:
    st.markdown("#### How do you usually get around?")
    st.caption("Choose your primary mode. Add public transport activity below if relevant.")
    current = profile.get("transport_mode", "Petrol car")
    for row in range(2):
        cols = st.columns(4)
        for col, mode in zip(cols, TRANSPORT_MODES[row * 4:(row + 1) * 4]):
            with col:
                st.markdown(
                    f'<div class="choice-illustration"><img src="{choice_illustration(mode)}" alt=""></div>',
                    unsafe_allow_html=True,
                )
                if st.button(
                    mode,
                    key=f"assessment_transport_{mode}",
                    type="primary" if current == mode else "secondary",
                    use_container_width=True,
                ):
                    profile["transport_mode"] = mode
                    st.rerun()

    c1, c2 = st.columns(2)
    profile["daily_distance"] = c1.slider(
        "Average distance on a travel day", 0.0, 250.0,
        float(profile.get("daily_distance", 0)), 1.0, format="%.0f km",
    )
    profile["travel_days"] = c2.slider(
        "Travel days each week", 0, 7, int(profile.get("travel_days", 0)),
    )
    c1, c2 = st.columns(2)
    profile["public_transport_mode"] = c1.selectbox(
        "Additional public transport", ["Bus", "Train"],
        index=0 if profile.get("public_transport_mode", "Bus") == "Bus" else 1,
    )
    profile["public_transport_km"] = c2.slider(
        "Public transport distance each week", 0.0, 500.0,
        float(profile.get("public_transport_km", 0)), 1.0, format="%.0f km",
    )
def _home_step(profile: dict) -> None:
    st.markdown("#### What does energy use look like at home?")
    st.caption("Shared household use is allocated across the number of people in your home.")
    tile_left, tile_right = st.columns(2)
    home_choices = [
        ("Grid electricity", "Grid electricity"),
        ("Renewable electricity", "Renewable electricity"),
    ]
    for column, (choice, key) in zip((tile_left, tile_right), home_choices):
        with column:
            st.markdown(
                f'<div class="choice-illustration"><img src="{choice_illustration(choice)}" alt=""></div>',
                unsafe_allow_html=True,
            )
            renewable = int(profile.get("renewable_percent", 0))
            selected = renewable == 0 if choice == "Grid electricity" else renewable == 100
            if st.button(
                choice, key=f"home_choice_{key}",
                type="primary" if selected else "secondary",
                use_container_width=True,
            ):
                profile["renewable_percent"] = 0 if choice == "Grid electricity" else 100
                st.rerun()

    c1, c2 = st.columns(2)
    profile["monthly_electricity"] = c1.slider(
        "Monthly electricity", 0.0, 2000.0,
        float(profile.get("monthly_electricity", 0)), 10.0, format="%.0f kWh",
    )
    profile["household_members"] = c2.slider(
        "People sharing this home", 1, 12, int(profile.get("household_members", 1)),
    )
    c1, c2 = st.columns(2)
    profile["monthly_gas"] = c1.slider(
        "Monthly natural gas", 0.0, 5000.0,
        float(profile.get("monthly_gas", 0)), 25.0, format="%.0f kWh",
    )
    profile["renewable_percent"] = c2.slider(
        "Renewable electricity contribution",
        0, 100, int(profile.get("renewable_percent", 0)), format="%d%%",
    )
    profile["electricity_tariff"] = st.slider(
        "Optional electricity tariff", 0.0, 2.0,
        float(profile.get("electricity_tariff", 0.30)), 0.01,
        format="%.2f per kWh",
    )
    st.caption("Tariff is only used to estimate possible electricity cost savings in the simulator.")


def _food_step(profile: dict) -> None:
    st.markdown("#### What foods are part of your week?")
    st.caption("Select the food groups you consume, then estimate an average weekly amount.")
    if "food_selected" not in st.session_state:
        st.session_state.food_selected = {
            food for food, quantity in profile.get("food_kg", {}).items() if quantity > 0
        }

    cols = st.columns(4)
    for index, food in enumerate(FOOD_OPTIONS):
        with cols[index % 4]:
            selected = food in st.session_state.food_selected
            st.markdown(
                f'<div class="choice-illustration"><img src="{choice_illustration(food)}" alt=""></div>',
                unsafe_allow_html=True,
            )
            if st.button(
                food,
                key=f"food_tile_{food}",
                type="primary" if selected else "secondary",
                use_container_width=True,
            ):
                if selected:
                    st.session_state.food_selected.remove(food)
                    profile.setdefault("food_kg", {})[food] = 0.0
                else:
                    st.session_state.food_selected.add(food)
                    profile.setdefault("food_kg", {}).setdefault(food, 0.0)
                st.rerun()

    food_quantities = profile.setdefault("food_kg", {})
    selected_items = list(st.session_state.food_selected)
    if not selected_items:
        st.info("No food categories selected. Your food emissions will be zero in this estimate.")
    for food in FOOD_OPTIONS:
        if food in selected_items:
            food_quantities[food] = st.slider(
                f"{food} per week", 0.0, 20.0,
                float(food_quantities.get(food, 0.1)), 0.1, format="%.1f kg",
                key=f"food_amount_{food}",
            )
        else:
            food_quantities[food] = 0.0


def _waste_step(profile: dict) -> None:
    st.markdown("#### How do you handle household waste?")
    st.caption("Food waste is entered separately from general residual waste to make the estimate clearer.")
    profile["waste_kg"] = st.slider(
        "General waste each week", 0.0, 100.0,
        float(profile.get("waste_kg", 0)), 0.5, format="%.1f kg",
    )
    profile["recycling_percent"] = st.slider(
        "Approximate share recycled", 0, 100,
        int(profile.get("recycling_percent", 0)), format="%d%%",
    )
    profile["food_waste_kg"] = st.slider(
        "Food waste each week", 0.0, 30.0,
        float(profile.get("food_waste_kg", 0)), 0.1, format="%.1f kg",
    )


def _review(profile: dict) -> None:
    st.markdown("#### A quick look at your routine")
    summary = [
        ("Travel", f"{profile['transport_mode']} · {profile['daily_distance']:.0f} km on {profile['travel_days']} days/week"),
        ("Home", f"{profile['monthly_electricity']:.0f} kWh electricity/month · {profile['household_members']} people"),
        ("Food", f"{sum(float(v) for v in profile.get('food_kg', {}).values()):.1f} kg/week across selected categories"),
        ("Waste", f"{profile['waste_kg']:.1f} kg/week · {profile['recycling_percent']}% recycled"),
    ]
    for title, detail in summary:
        st.markdown(f'<div class="review-line"><span>{title}</span><strong>{detail}</strong></div>', unsafe_allow_html=True)
    st.caption("Your inputs remain editable in the earlier steps. Calculation uses published factors and a consistent annualisation.")


def render():
    section_heading("Lifestyle assessment", "A picture of your everyday.", "A few thoughtful questions. Move through each part at your own pace.")
    step = int(st.session_state.get("assessment_step", 0))
    step = max(0, min(step, len(STEPS) - 1))
    st.session_state.assessment_step = step
    profile = st.session_state.profile

    if st.session_state.get("sample_profile"):
        st.info("Sample profile loaded — this is an illustrative demonstration, not real user data.")

    with st.container(border=True):
        _step_controls(step + 1, len(STEPS))
        if step == 0:
            _transport_step(profile)
        elif step == 1:
            _home_step(profile)
        elif step == 2:
            _food_step(profile)
        elif step == 3:
            _waste_step(profile)
        else:
            _review(profile)

    st.write("")
    back, spacer, forward = st.columns([1, 4, 1.5])
    with back:
        if step > 0 and st.button("Back", use_container_width=True):
            st.session_state.assessment_step = step - 1
            st.rerun()
        elif step == 0 and st.button("Cancel", use_container_width=True):
            set_page("Home")
    with forward:
        if step < len(STEPS) - 1:
            if st.button("Continue", type="primary", use_container_width=True):
                st.session_state.assessment_step = step + 1
                st.rerun()
        elif st.button("Calculate my footprint", type="primary", use_container_width=True):
            try:
                factors = load_processed_factors()
                st.session_state.result = calculate_footprint(profile, factors)
                st.session_state.pop("scenario", None)
                st.session_state.pop("scenario_applied_result", None)
                st.session_state.pop("recommendations", None)
                st.session_state.pop("recommendation_fallback_reason", None)
                st.session_state.pop("recommendation_completion", None)
                st.session_state.pop("challenge_completion", None)
                st.session_state.assessment_step = 0
                set_page("Dashboard")
            except ValueError as exc:
                st.error(str(exc))
