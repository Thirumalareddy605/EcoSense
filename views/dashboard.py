import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from views.ui import section_heading, set_page

CATEGORY_COLORS = {
    "Transportation": "#174C3C",
    "Household Energy": "#A8C5A0",
    "Food": "#D98E62",
    "Waste": "#708A73",
}


def _footprint_chart(result: dict) -> go.Figure:
    labels = list(result["category_totals"])
    values = [result["category_totals"][label] for label in labels]
    fig = go.Figure(go.Pie(
        labels=labels,
        values=values,
        hole=0.76,
        sort=False,
        marker={"colors": [CATEGORY_COLORS.get(label, "#8FA993") for label in labels],
                "line": {"color": "#F5F3EA", "width": 5}},
        textinfo="none",
        hovertemplate="%{label}<br>%{value:,.1f} kg CO2e/year<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(
        showlegend=False,
        height=390,
        margin={"l": 8, "r": 8, "t": 8, "b": 8},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        annotations=[{
            "text": f"<b>{result['annual_tonnes']:.2f}</b><br><span style='font-size:12px'>tonnes CO2e<br>per year</span>",
            "x": 0.5, "y": 0.5, "showarrow": False,
            "font": {"family": "DM Sans, sans-serif", "size": 28, "color": "#174C3C"},
        }],
    )
    return fig


def render():
    section_heading(
        "Your footprint",
        "A clearer picture of your impact.",
        "An estimate built from your activity and published emission factors. Select a category to explore its calculation details.",
    )
    result = st.session_state.get("result")
    if not result:
        st.markdown('<div class="impact-callout">Your personal estimate will appear here after you complete the assessment.</div>', unsafe_allow_html=True)
        if st.button("Start your assessment", type="primary"):
            set_page("Assessment")
        return

    left, right = st.columns([1.05, 0.95], gap="large", vertical_alignment="center")
    with left:
        st.plotly_chart(_footprint_chart(result), use_container_width=True, config={"displayModeBar": False})
        st.caption(
            f"{result['daily_kg']:.2f} kg/day  ·  {result['monthly_kg']:.1f} kg/month  ·  "
            f"{result['annual_kg']:,.0f} kg/year"
        )
    with right:
        st.markdown('<span class="eyebrow">Where it comes from</span>', unsafe_allow_html=True)
        totals = result["category_totals"]
        largest_category = max(totals, key=totals.get) if totals else None
        total = result["annual_kg"]
        ordered = sorted(totals.items(), key=lambda item: item[1], reverse=True)
        for category, emissions in ordered:
            share = emissions / total * 100 if total else 0
            color = CATEGORY_COLORS.get(category, "#8FA993")
            st.markdown(
                f'<div class="contribution"><div class="contribution-label">'
                f'<span><i style="background:{color}"></i>{category}</span>'
                f'<strong>{emissions:,.0f} kg · {share:.0f}%</strong></div>'
                f'<div class="contribution-track"><span style="width:{share:.2f}%;background:{color}"></span></div></div>',
                unsafe_allow_html=True,
            )

        if largest_category:
            st.markdown(
                f'<div class="insight-panel"><span class="eyebrow">A useful place to begin</span>'
                f'<p><strong>{largest_category}</strong> is the largest estimated contributor in this profile. '
                f'The highest activity is <strong>{result["highest_activity"]}</strong>. '
                f'Explore a scenario to see how selected changes affect the estimate.</p></div>',
                unsafe_allow_html=True,
            )

    st.write("")
    cta, note = st.columns([1, 2], vertical_alignment="center")
    with cta:
        if st.button("Explore ways to reduce", type="primary", use_container_width=True):
            set_page("Simulator")
    with note:
        st.caption("Scenario reductions are estimates based on selected assumptions. They are not observed behavioural changes.")

    with st.expander("See the activity-level calculation"):
        breakdown = result["breakdown"].sort_values("Annual kg CO2e", ascending=False)
        st.dataframe(breakdown, use_container_width=True, hide_index=True)
        st.caption("Annualisation uses 52 weeks per year for weekly activity and 12 months per year for monthly activity.")

    st.markdown('<div class="section-heading"><span class="eyebrow">Your estimate at a glance</span><h2>Activity breakdown</h2></div>', unsafe_allow_html=True)
    activity_df = result["breakdown"].sort_values("Annual kg CO2e", ascending=False).head(8)
    st.dataframe(
        activity_df[["Category", "Activity", "Activity quantity", "Activity unit", "Annual kg CO2e"]],
        use_container_width=True, hide_index=True,
    )
