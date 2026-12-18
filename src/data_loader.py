from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]


def load_processed_factors() -> pd.DataFrame:
    path = BASE_DIR / "data" / "processed" / "emission_factors.csv"
    if not path.exists():
        raise FileNotFoundError(f"Processed dataset not found: {path}")
    df = pd.read_csv(path)
    if df.empty:
        raise ValueError("Processed emission-factor dataset is empty")
    return df


def load_original_factors() -> pd.DataFrame:
    path = BASE_DIR / "data" / "raw" / "emission_factors_source_notes.csv"
    return pd.read_csv(path)


def load_owid_electricity() -> pd.DataFrame:
    path = BASE_DIR / "data" / "raw" / "electricity_carbon_intensity.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    return df
