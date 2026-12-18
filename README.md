# EcoSense

EcoSense is a lightweight Streamlit prototype for estimating personal carbon footprints and
exploring practical lifestyle changes. It uses published emission factors, deterministic
calculations, what-if scenarios and optional Gemini-generated recommendations.

## Quick start

```powershell
python -m pip install -r requirements.txt
streamlit run app.py
```

## Gemini configuration

Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Never commit `.env`.

For Streamlit Community Cloud, add `GEMINI_API_KEY` to the app's Secrets configuration.

If no API key or a valid SDK connection is available, EcoSense uses a clearly labelled
rule-based recommendation engine.

## Dataset

The application keeps source data in `data/raw/` and writes the processed factor table to
`data/processed/emission_factors.csv`. Sources and licences are documented in
`docs/dataset_sources.md`.

Primary sources:

- UK DESNZ greenhouse gas reporting conversion factors (2024)
- Poore and Nemecek, Science (2018)
- Our World in Data electricity carbon-intensity CSV

The OWID dataset is retained as a source-analysis dataset. The calculator uses the compatible
published factors loaded by the preprocessing module and clearly excludes unavailable factors.

## Tests

```powershell
python -m pytest -q
```

## Deployment

1. Push the project to a public or private GitHub repository.
2. Create a Streamlit Community Cloud app from `app.py`.
3. Set `GEMINI_API_KEY` and optional `GEMINI_MODEL` in Secrets.
4. Do not upload `.env` or personal API keys.
