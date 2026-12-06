"""Unit tests for configuration, data validation, metrics and model candidates."""
from __future__ import annotations
import pandas as pd
import pytest
from sinelec.acquisition import AcquisitionError, download_source
from sinelec.config import load_yaml
from sinelec.data import DataValidationError, validate_dataset
from sinelec.metrics import regression_metrics
from sinelec.models import build_candidate_models

REQUIRED = ["unit_id", "operating_mode", "fuel_type", "power_mw", "fuel_flow", "fuel_unit", "fuel_basis", "source_id", "source_locator", "evidence_type"]

def test_project_configuration_loads() -> None:
    config = load_yaml("configs/project.yaml")
    assert config["project"]["name"] == "SINELEC-2026-P01"
    assert config["data"]["required_columns"] == REQUIRED

def test_dataset_schema_accepts_documented_observations(tmp_path) -> None:
    path = tmp_path / "curves.csv"
    pd.DataFrame([
        ["UNIT-A", "combined_cycle", "natural_gas", 10.0, 100.0, "m3/h", "not_documented", "DOC-1", "p. 10, Table 2", "documented_reference"],
        ["UNIT-A", "combined_cycle", "natural_gas", 20.0, 180.0, "m3/h", "not_documented", "DOC-1", "p. 10, Table 2", "documented_reference"],
    ], columns=REQUIRED).to_csv(path, index=False)
    result = validate_dataset(path, REQUIRED)
    assert result["rows"] == 2
    assert result["units"] == ["UNIT-A"]

def test_dataset_rejects_mixed_fuel_units(tmp_path) -> None:
    path = tmp_path / "mixed.csv"
    pd.DataFrame([["A", "CC", "gas", 10, 20, "m3/h", "standard", "S", "p1", "measured"],
                  ["A", "CC", "gas", 20, 30, "kg/h", "standard", "S", "p2", "measured"]], columns=REQUIRED).to_csv(path, index=False)
    with pytest.raises(DataValidationError, match="mixes fuel_flow units"):
        validate_dataset(path, REQUIRED)

def test_dataset_rejects_unknown_evidence_type(tmp_path) -> None:
    path = tmp_path / "bad.csv"
    pd.DataFrame([["A", "CC", "gas", 1, 2, "m3/h", "standard", "S", "p1", "synthetic"]], columns=REQUIRED).to_csv(path, index=False)
    with pytest.raises(DataValidationError, match="Unknown evidence_type"):
        validate_dataset(path, REQUIRED)

def test_metrics_and_zero_target_mape() -> None:
    result = regression_metrics([10, 20], [11, 18])
    assert result["mae"] == pytest.approx(1.5)
    assert result["rmse"] == pytest.approx(2.5 ** 0.5)
    assert result["mape_percent"] == pytest.approx(10.0)
    assert regression_metrics([0, 2], [1, 2])["mape_percent"] is None

def test_acquisition_requires_complete_source_metadata(tmp_path) -> None:
    with pytest.raises(AcquisitionError, match="Source metadata missing"):
        download_source({"id": "NO-URL"}, tmp_path, retries=1, timeout=1)

def test_candidate_models_are_unfitted_and_deterministic() -> None:
    settings = {"polynomial_degree": 2, "n_estimators": 25, "min_samples_leaf": 1}
    first = build_candidate_models(seed=17, settings=settings)
    second = build_candidate_models(seed=17, settings=settings)
    assert set(first) == {"linear_regression", "polynomial_regression", "random_forest", "extra_trees"}
    assert first["random_forest"].random_state == second["random_forest"].random_state == 17


def test_device_detection_has_cpu_fallback() -> None:
    from sinelec.runtime import detect_device

    result = detect_device("auto")
    assert result["requested"] == "auto"
    assert result["selected"] in {"cpu", "cuda"}
    assert isinstance(result["cuda_available"], bool)
    assert detect_device("cpu")["selected"] == "cpu"
    with pytest.raises(ValueError, match="device must be"):
        detect_device("tpu")
