from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]


def preprocess_emission_factors() -> tuple[pd.DataFrame, dict]:
    raw_path = BASE_DIR / "data" / "raw" / "emission_factors_source_notes.csv"
    raw = pd.read_csv(raw_path)
    report = {
        "raw_size": len(raw),
        "missing_before": int(raw.isna().sum().sum()),
        "duplicates_before": int(raw.duplicated().sum()),
        "operations": [
            "Read published source factors",
            "Validated required columns",
            "Removed duplicate records",
            "Converted factor values to numeric kg CO2e units",
            "Excluded unavailable or incomparable factors",
            "Preserved source, year, region and boundary metadata",
        ],
    }
    required = [
        "category", "activity", "emission_factor", "unit",
        "source", "reference_year", "geographic_region", "emission_boundary",
    ]
    missing = [column for column in required if column is not None and column not in raw.columns]
    if missing:
        raise ValueError(f"Missing required dataset columns: {missing}")

    processed = raw.drop_duplicates().copy()
    processed = processed.dropna(subset=["category", "activity", "emission_factor", "unit", "source"])
    processed["emission_factor"] = pd.to_numeric(processed["emission_factor"], errors="coerce")
    processed = processed.dropna(subset=["emission_factor"])
    processed = processed[processed["emission_factor"] >= 0]
    processed["category"] = processed["category"].str.strip()
    processed["activity"] = processed["activity"].str.strip()

    output = BASE_DIR / "data" / "processed" / "emission_factors.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    processed.to_csv(output, index=False)
    report.update({
        "processed_size": len(processed),
        "missing_after": int(processed.isna().sum().sum()),
        "duplicates_after": int(processed.duplicated().sum()),
    })
    return processed, report
