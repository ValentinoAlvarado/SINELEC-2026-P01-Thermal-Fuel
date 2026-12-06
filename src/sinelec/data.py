"""Dataset schema validation and scientific data auditing."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd

class DataValidationError(ValueError):
    """Raised when a fuel-curve dataset violates its declared schema."""

def validate_dataset(path: str | Path, required_columns: list[str]) -> dict[str, Any]:
    """Validate a CSV dataset without mutating its source file."""
    dataset_path = Path(path)
    if not dataset_path.is_file():
        raise DataValidationError(f"Dataset not found: {dataset_path}")
    try:
        frame = pd.read_csv(dataset_path)
    except Exception as exc:
        raise DataValidationError(f"Could not read CSV {dataset_path}: {exc}") from exc
    missing = sorted(set(required_columns) - set(frame.columns))
    if missing:
        raise DataValidationError(f"Missing required columns: {', '.join(missing)}")
    if frame.empty:
        raise DataValidationError("Dataset contains no observations")
    for column in ("unit_id", "operating_mode", "fuel_type", "fuel_unit", "fuel_basis", "source_id", "source_locator", "evidence_type"):
        if frame[column].isna().any():
            raise DataValidationError(f"Null values are not allowed in {column}")
    for column in ("power_mw", "fuel_flow"):
        numeric = pd.to_numeric(frame[column], errors="coerce")
        if numeric.isna().any() or not np.isfinite(numeric.to_numpy(dtype=float)).all():
            raise DataValidationError(f"{column} must contain finite numeric values")
        if (numeric < 0).any():
            raise DataValidationError(f"{column} cannot be negative")
    allowed_evidence = {"measured", "documented_reference", "estimated"}
    observed_evidence = set(frame["evidence_type"].astype(str))
    unknown = observed_evidence - allowed_evidence
    if unknown:
        raise DataValidationError(f"Unknown evidence_type values: {sorted(unknown)}")
    if frame.duplicated(["unit_id", "operating_mode", "fuel_type", "fuel_basis", "power_mw", "fuel_flow", "fuel_unit"]).any():
        raise DataValidationError("Duplicate unit/power/fuel-flow observations detected")
    physical_groups = ["unit_id", "operating_mode", "fuel_type", "fuel_basis"]
    units = frame.groupby(physical_groups, dropna=False)["fuel_unit"].nunique()
    if (units > 1).any():
        raise DataValidationError("A unit/mode/fuel/basis group mixes fuel_flow units; split or convert with traceable evidence")
    return {"path": str(dataset_path), "rows": int(len(frame)),
            "units": sorted(frame["unit_id"].astype(str).unique().tolist()),
            "fuel_units": sorted(frame["fuel_unit"].astype(str).unique().tolist()),
            "evidence_types": sorted(observed_evidence),
            "source_ids": sorted(frame["source_id"].astype(str).unique().tolist()),
            "operating_modes": sorted(frame["operating_mode"].astype(str).unique().tolist()),
            "fuel_types": sorted(frame["fuel_type"].astype(str).unique().tolist()),
            "fuel_bases": sorted(frame["fuel_basis"].astype(str).unique().tolist()),
            "columns": list(frame.columns)}

def load_validated_dataset(path: str | Path, required_columns: list[str]) -> pd.DataFrame:
    """Return a validated dataframe for downstream processing."""
    validate_dataset(path, required_columns)
    return pd.read_csv(path)
