from pathlib import Path

import streamlit as st
from src.data_loader import load_processed_factors
from src.preprocessing import preprocess_emission_factors
from views.ui import section_heading


def render_methodology():
    section_heading(
        "Insights · Methodology",
        "Transparent by design.",
        "EcoSense combines published environmental data, deterministic calculations, scenario analysis and an optional pre-trained generative AI model.",
    )
    factors = load_processed_factors()
    _, report = preprocess_emission_factors()
    c1, c2 = st.columns(2, gap="large")
    with c1:
        st.markdown("### Calculation method")
        st.markdown(
            "For each activity, estimated emissions use **activity data × compatible published emission factor**. "
            "Weekly activity is annualised by 52; monthly energy by 12. Household energy is allocated by household size."
        )
        st.markdown("### Data preparation")
        st.markdown(
            f"The loader validated required columns, removed duplicate rows, converted factor values to numeric, "
            f"excluded missing or negative factors and retained source metadata. "
            f"The processed table currently contains **{len(factors)} rows**, with "
            f"**{report['missing_after']} missing cells** and **{report['duplicates_after']} duplicates**."
        )
    with c2:
        st.markdown("### Sources")
        st.markdown("""
- UK DESNZ, *Greenhouse gas reporting: conversion factors 2024*: [government conversion factors](https://www.gov.uk/government/collections/government-conversion-factors-for-company-reporting)
- Poore and Nemecek (2018), *Reducing food's environmental impacts through producers and consumers*, Science 360, 987–992: [doi.org/10.1126/science.aaq0216](https://doi.org/10.1126/science.aaq0216)
- Our World in Data, *Carbon intensity of electricity*: [dataset](https://ourworldindata.org/grapher/electricity-mix.csv)

The sources differ in reference year, geography and emissions boundary; they are identified in the calculation breakdown. Factors are not presented as directly interchangeable when units differ.
""")
        st.markdown("### AI boundary")
        st.markdown(
            "When requested, Gemini receives lifestyle details and any applied simulator changes to tailor "
            "practical recommendations and a seven-day plan. The deterministic calculator alone derives "
            "emissions and savings. If Gemini is unavailable, EcoSense labels and uses rule-based recommendations."
        )
        st.markdown("### Limitations")
        st.markdown(
            "- Self-reported activity may be inaccurate.\n"
            "- Emission factors vary by region, year and boundary.\n"
            "- Some indirect impacts are not covered by available factors.\n"
            "- Simulated savings are opportunities, not verified changes.\n"
            "- Recommendations may be incomplete; no custom ML model is trained."
        )
    st.markdown("### System architecture")
    architecture_image = Path(__file__).resolve().parents[1] / "assets" / "system-architecture.png"
    st.image(
        str(architecture_image),
        caption="EcoSense data flow from activity inputs and published factors through calculation, recommendations, and exports.",
        use_container_width=True,
    )


def render():
    section_heading(
        "About the project",
        "A sustainability question, made personal.",
        "EcoSense is a university business project exploring how data and AI can help people identify possible changes in daily life.",
    )
    st.markdown(
        '<div class="hero-grid about-hero"><div class="hero-copy">'
        '<span class="eyebrow">AI for sustainability</span>'
        '<h2>Understand the choices behind your estimate.</h2>'
        '<p>Personal carbon footprint estimates can make environmental impact more tangible. '
        'EcoSense brings together public emission factors, a transparent calculator, interactive '
        'simulations and an optional generative AI action plan.</p></div>'
        '<div class="about-statements"><strong>Research question</strong><p>To what extent can AI-powered personalised recommendations and interactive lifestyle simulations support individuals in identifying opportunities to reduce their estimated carbon footprint?</p></div></div>',
        unsafe_allow_html=True,
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("### Project objectives")
        st.markdown(
            "- Estimate emissions from travel, household energy, food and waste.\n"
            "- Identify the largest contributors in an individual's self-reported profile.\n"
            "- Compare lifestyle scenarios using the same deterministic engine.\n"
            "- Evaluate recommendations alongside rule-based guidance."
        )
        st.markdown("### Evaluation approach")
        st.markdown(
            "Five documented hypothetical profiles are calculated with the same factor table and "
            "engine. Unit tests compare selected calculation outputs with independently computed "
            "expected values. Simulated reductions are clearly separated from actual behaviour."
        )
    with right:
        st.markdown("### What this prototype does not claim")
        st.markdown(
            "It does not measure a person's emissions, guarantee savings, train a custom model, "
            "or establish universal environmental benchmarks. The result is educational and "
            "depends on the activities and published factors selected."
        )
        st.markdown("### Future work")
        st.markdown(
            "A future version could add region-specific electricity factors, more detailed "
            "transport and waste data, longitudinal user studies, and structured evaluation "
            "of recommendation relevance."
        )
