import subprocess
import sys
from pathlib import Path
import streamlit as st
import plotly.express as px
from src.data_loader import load_processed_factors, load_original_factors, load_owid_electricity
from src.preprocessing import preprocess_emission_factors
from src.evaluation import run_profile_evaluation
from views.ui import section_heading

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _dataset_analysis():
    st.markdown('<span class="eyebrow">The data behind the estimate</span>', unsafe_allow_html=True)
    factors, report = preprocess_emission_factors()
    original = load_original_factors()
    owid = load_owid_electricity()
    st.markdown(
        f"**{report['processed_size']} emission factors** across "
        f"**{factors['category'].nunique()} categories**, prepared from the documented source records."
    )
    a, b = st.columns(2)
    with a:
        st.markdown("#### Preprocessing checks")
        st.write({
            "Source-note records": report["raw_size"],
            "Processed records": report["processed_size"],
            "Missing values after processing": report["missing_after"],
            "Duplicate records after processing": report["duplicates_after"],
            "OWID electricity dataset rows": len(owid),
        })
    with b:
        st.markdown("#### Processing steps")
        for operation in report["operations"]:
            st.markdown(f"- {operation}")
    st.markdown("#### Explore comparable published factors")
    units = sorted(factors["unit"].dropna().unique())
    unit = st.selectbox("Measurement unit", units, key="factor_unit_filter")
    unit_factors = factors[factors["unit"] == unit]
    fig = px.bar(
        unit_factors, x="activity", y="emission_factor", color="category",
        title=f"Factors expressed as {unit}",
        color_discrete_sequence=["#174C3C", "#A8C5A0", "#D98E62", "#708A73"],
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "DM Sans, sans-serif", "color": "#26332D"},
        yaxis_title="kg CO2e per stated unit", xaxis_title="Activity",
        legend_title="Category",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.dataframe(
        factors[["category", "activity", "emission_factor", "unit", "source", "reference_year", "geographic_region"]],
        use_container_width=True, hide_index=True,
    )
    st.caption(f"Raw factor rows: {len(original)}. Unit filtering avoids comparing incompatible functional units.")


def _profile_evaluation():
    st.markdown('<span class="eyebrow">Scenario-based evaluation</span>', unsafe_allow_html=True)
    st.markdown("#### Five hypothetical profiles, calculated by the same engine")
    st.caption("Profiles are illustrative test inputs, not measurements of actual people. Results are recomputed from published factors.")
    evaluation = run_profile_evaluation(load_processed_factors())
    st.session_state.evaluation = evaluation
    st.dataframe(evaluation, use_container_width=True, hide_index=True)

    fig = px.bar(
        evaluation,
        x="Profile",
        y=["Annual tonnes CO2e", "Simulated tonnes CO2e"],
        barmode="group",
        color_discrete_sequence=["#A8C5A0", "#174C3C"],
        title="Calculated footprint before and after the documented scenario",
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "DM Sans, sans-serif", "color": "#26332D"},
        yaxis_title="Tonnes CO2e per year",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption("Percentage reductions describe simulated opportunities and do not imply observed behavioural change.")


def _calculation_tests():
    st.markdown('<span class="eyebrow">Calculation validation</span>', unsafe_allow_html=True)
    st.markdown("#### Run the focused calculation test suite")
    st.caption("These are executable assertions comparing the calculation engine to independently computed expected values.")
    if st.button("Run calculation tests", type="primary"):
        try:
            completed = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "tests/test_calculations.py", "tests/test_scenarios.py"],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                timeout=90,
                check=False,
            )
            st.session_state.test_output = completed.stdout + completed.stderr
            st.session_state.test_returncode = completed.returncode
        except subprocess.TimeoutExpired:
            st.session_state.test_output = "Calculation tests exceeded the 90-second limit."
            st.session_state.test_returncode = 1
        except OSError as exc:
            st.session_state.test_output = f"Could not launch the test runner: {exc}"
            st.session_state.test_returncode = 1

    if "test_output" in st.session_state:
        if st.session_state.test_returncode == 0:
            st.success("Test run completed successfully.")
        else:
            st.error("Test run did not complete successfully.")
        st.code(st.session_state.test_output or "No test output was returned.")
    else:
        st.info("No test run has been recorded in this session.")


def render():
    section_heading(
        "Insights · Evaluation",
        "How the estimate is built.",
        "Explore the data preparation, scenario profiles and executable calculation checks that support this educational prototype.",
    )
    data_tab, profiles_tab, tests_tab = st.tabs(["Dataset & factors", "Hypothetical profiles", "Calculation tests"])
    with data_tab:
        _dataset_analysis()
    with profiles_tab:
        _profile_evaluation()
    with tests_tab:
        _calculation_tests()
