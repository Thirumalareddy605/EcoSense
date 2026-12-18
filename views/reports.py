import streamlit as st
from src.report_generator import generate_pdf
from views.ui import section_heading
from views.ui import set_page


def _detailed_calculations_csv(result: dict) -> bytes:
    breakdown = result["breakdown"].copy()
    breakdown = breakdown.rename(columns={"Dataset source": "Emission Factor Source"})
    for column in ("Activity quantity", "Emission factor", "Annual kg CO2e"):
        if column in breakdown.columns:
            if column == "Emission factor":
                unavailable = breakdown["Factor unit"].astype(str).str.lower().isin(
                    {"not available", "unavailable"}
                )
                breakdown[column] = [
                    "Unavailable" if is_unavailable else f"{float(value):.6g}"
                    for value, is_unavailable in zip(breakdown[column], unavailable)
                ]
            else:
                breakdown[column] = breakdown[column].apply(
                    lambda value: f"{float(value):.2f}"
                )
    if "Emission Factor Source" in breakdown.columns:
        breakdown["Emission Factor Source"] = breakdown["Emission Factor Source"].fillna("Unavailable")
    if "Emission factor" in breakdown.columns:
        breakdown["Emission Factor Status"] = breakdown["Emission factor"].apply(
            lambda value: "Unavailable" if value == "Unavailable" else "Available"
        )
    if "Factor unit" in breakdown.columns:
        breakdown["Factor unit"] = breakdown["Factor unit"].fillna("Unavailable")
    return breakdown.to_csv(index=False).encode("utf-8")


def render():
    section_heading(
        "Your report",
        "A record of where you are.",
        "Preview your estimate and download a report you can keep, share or use in your project.",
    )
    result = st.session_state.get("result")
    if not result:
        st.info("Your personalised report will be ready after you complete the assessment.")
        return

    left, right = st.columns([1.2, 0.8], gap="large")
    with left:
        st.markdown('<div class="report-preview"><span class="eyebrow">ECOSENSE · PERSONAL SUMMARY</span><h2>Estimated carbon footprint</h2></div>', unsafe_allow_html=True)
        c1, c2, c3 = st.columns(3)
        c1.metric("Daily", f"{result['daily_kg']:.1f} kg CO2e")
        c2.metric("Monthly", f"{result['monthly_kg']:.0f} kg CO2e")
        c3.metric("Annual", f"{result['annual_tonnes']:.2f} tonnes")
        preview = result["breakdown"][["Category", "Activity", "Annual kg CO2e", "Emission Factor Source"]].copy() if "Emission Factor Source" in result["breakdown"].columns else result["breakdown"].rename(columns={"Dataset source": "Emission Factor Source"})[["Category", "Activity", "Annual kg CO2e", "Emission Factor Source"]]
        st.dataframe(preview, use_container_width=True, hide_index=True)
        scenario = st.session_state.get("scenario_applied_result")
        if scenario:
            st.markdown(
                f'<div class="impact-callout"><strong>Selected scenario:</strong> '
                f'{scenario["simulated"]["annual_tonnes"]:.2f} tonnes CO2e/year after selected changes; '
                f'estimated savings of {scenario["savings_kg"]:.0f} kg/year.</div>',
                unsafe_allow_html=True,
            )
    with right:
        st.markdown('<div class="insight-panel"><span class="eyebrow">Ready to take with you</span><h3>Download a personal report</h3><p>Your PDF includes category emissions, scenario comparison, recommendations, sources and limitations.</p></div>', unsafe_allow_html=True)
        pdf = generate_pdf(
            st.session_state.profile,
            result,
            st.session_state.get("scenario_applied_result"),
            st.session_state.get("recommendations"),
        )
        st.download_button(
            "Download Sustainability Report",
            data=pdf,
            file_name="EcoSense_Sustainability_Report.pdf",
            mime="application/pdf",
            type="secondary",
            use_container_width=True,
        )
        st.download_button(
            "Download Detailed Calculations",
            data=_detailed_calculations_csv(result),
            file_name="EcoSense_Detailed_Calculations.csv",
            mime="text/csv",
            use_container_width=True,
        )
    st.markdown('<div style="height: 12px"></div>', unsafe_allow_html=True)
    st.button(
        "Return to Home",
        type="primary",
        use_container_width=True,
        on_click=set_page,
        args=("Home",),
        key="reports_go_home",
    )
