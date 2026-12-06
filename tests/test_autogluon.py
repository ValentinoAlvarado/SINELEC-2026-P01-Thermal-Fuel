"""Tests for AutoGluon integration, leakage controls and artifacts."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

import sinelec.autogluon_trainer as trainer


COLUMNS = [
    "unit_id", "operating_mode", "fuel_type", "power_mw", "fuel_flow",
    "fuel_unit", "fuel_basis", "source_id", "source_locator", "evidence_type",
]


def _frame(prefix: str, start: int, count: int = 2) -> pd.DataFrame:
    rows = []
    for offset in range(count):
        index = start + offset
        rows.append([
            f"{prefix}-UNIT-{index}", "simple_cycle", "natural_gas",
            10.0 + index * 5, 30.0 + index * 8,
            "m3/h", "standard_conditions", f"SOURCE-{index}", f"Table 1 row {index}", "documented_reference",
        ])
    return pd.DataFrame(rows, columns=COLUMNS)


def test_partition_validation_accepts_disjoint_physical_groups():
    train = _frame("TR", 0, 4)
    validation = _frame("VA", 10, 2)
    test = _frame("TE", 20, 2)
    result = trainer.validate_partition_frames(
        train, validation, test,
        {"target": "fuel_flow", "feature_columns": ["power_mw"],
         "group_columns": ["unit_id", "operating_mode"]},
    )
    assert result["rows"] == {"train": 4, "validation": 2, "test": 2}
    assert result["fuel_unit"] == "m3/h"


def test_partition_validation_rejects_group_overlap():
    train = _frame("TR", 0, 2)
    validation = train.copy()
    test = _frame("TE", 20, 2)
    with pytest.raises(trainer.AutoGluonTrainingError, match="Group leakage"):
        trainer.validate_partition_frames(
            train, validation, test,
            {"feature_columns": ["power_mw"], "group_columns": ["unit_id", "operating_mode"]},
        )


@pytest.mark.parametrize("feature", ["unit_id", "source_id", "fuel_flow", "timestamp"])
def test_partition_validation_rejects_leakage_predictors(feature):
    train = _frame("TR", 0, 2)
    validation = _frame("VA", 10, 2)
    test = _frame("TE", 20, 2)
    with pytest.raises(trainer.AutoGluonTrainingError, match="Forbidden/leakage"):
        trainer.validate_partition_frames(
            train, validation, test,
            {"feature_columns": [feature], "group_columns": ["unit_id", "operating_mode"]},
        )


def test_partition_validation_rejects_unverified_fuel_basis():
    train = _frame("TR", 0, 2)
    validation = _frame("VA", 10, 2)
    test = _frame("TE", 20, 2)
    train["fuel_basis"] = "not_documented"
    validation["fuel_basis"] = "not_documented"
    test["fuel_basis"] = "not_documented"
    with pytest.raises(trainer.AutoGluonTrainingError, match="no verified physical definition"):
        trainer.validate_partition_frames(
            train, validation, test,
            {"feature_columns": ["power_mw"], "group_columns": ["unit_id", "operating_mode"]},
        )


def _write_experiment(tmp_path: Path) -> Path:
    split_dir = tmp_path / "data" / "processed" / "splits"
    split_dir.mkdir(parents=True)
    frames = {
        "train": _frame("TR", 0, 12),
        "validation": _frame("VA", 20, 6),
        "test": _frame("TE", 40, 6),
    }
    hashes = {}
    for name, frame in frames.items():
        path = split_dir / f"{name}.csv"
        frame.to_csv(path, index=False)
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    split_manifest = {
        "protocol_status": "approved",
        "protocol_id": "SINELEC-GROUP-HOLDOUT-TEST",
        "approved_by": "scientific-review-fixture",
        "approved_at": "2026-12-05",
        "strategy": "group_holdout_by_unit_and_operating_mode",
        "group_columns": ["unit_id", "operating_mode"],
        "files_sha256": hashes,
    }
    (split_dir / "partition_manifest.json").write_text(
        json.dumps(split_manifest, indent=2), encoding="utf-8"
    )
    config = {
        "project": {"seed": 42},
        "paths": {"outputs": "outputs"},
        "partitions": {
            "train_path": "data/processed/splits/train.csv",
            "validation_path": "data/processed/splits/validation.csv",
            "test_path": "data/processed/splits/test.csv",
            "manifest": "data/processed/splits/partition_manifest.json",
        },
        "data": {
            "target": "fuel_flow", "feature_columns": ["power_mw"],
            "post_prediction_columns": [],
            "group_columns": ["unit_id", "operating_mode"],
        },
        "autogluon": {
            "eval_metric": "root_mean_squared_error", "presets": "medium_quality",
            "time_limit_seconds": 30, "num_bag_folds": 0,
            "num_stack_levels": 0, "verbosity": 0, "load_range_bins": 3,
        },
        "baselines": {"polynomial_degree": 2, "n_estimators": 10, "min_samples_leaf": 1},
    }
    config_path = tmp_path / "autogluon.yaml"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    return config_path


def test_autogluon_config_loads_and_missing_partitions_block(tmp_path, monkeypatch):
    monkeypatch.setattr(trainer, "project_root", lambda: tmp_path)
    config_path = tmp_path / "blocked.yaml"
    config_path.write_text(
        yaml.safe_dump({
            "partitions": {"manifest": "data/processed/splits/partition_manifest.json"},
            "data": {"feature_columns": ["power_mw"]},
            "autogluon": {"problem_type": "regression", "eval_metric": "root_mean_squared_error"},
        }), encoding="utf-8"
    )
    result = trainer.run_autogluon_from_config(config_path)
    assert result["status"] == "BLOCKED"
    assert result["metrics"] == {}
    assert "manifest not found" in result["reason"]


def test_autogluon_training_prediction_metrics_and_persistence(tmp_path, monkeypatch):
    config_path = _write_experiment(tmp_path)
    monkeypatch.setattr(trainer, "project_root", lambda: tmp_path)

    class FakePredictor:
        def __init__(self, label, problem_type, eval_metric, path, verbosity):
            self.label = label
            self.path = Path(path)
            self.path.mkdir(parents=True)
            self.fit_args = None

        def fit(self, **kwargs):
            self.fit_args = kwargs
            assert "unit_id" not in kwargs["train_data"].columns
            assert "source_id" not in kwargs["train_data"].columns
            assert kwargs["tuning_data"] is not None
            assert kwargs["num_bag_folds"] == 0
            assert kwargs["num_stack_levels"] == 0
            assert kwargs["random_seed"] == 42
            return self

        def predict(self, frame):
            return pd.Series(frame["power_mw"].to_numpy() * 1.5 + 5.0)

        def leaderboard(self, silent=True):
            return pd.DataFrame([{"model": "FakeRegressor", "score_val": -1.0}])

        def feature_importance(self, data, silent=True):
            return pd.DataFrame({"importance": [1.0]}, index=["power_mw"])

    monkeypatch.setattr(trainer, "_load_predictor_class", lambda: FakePredictor)
    result = trainer.train_autogluon(config_path)

    assert result["status"] == "completed"
    run_dir = Path(result["run_dir"])
    assert (run_dir / "model").is_dir()
    assert (run_dir / "leaderboard.csv").is_file()
    assert (run_dir / "predictions.csv").is_file()
    assert (run_dir / "metrics.json").is_file()
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["target"] == "fuel_flow"
    assert manifest["features"] == ["power_mw"]
    assert manifest["partition"]["protocol_id"] == "SINELEC-GROUP-HOLDOUT-TEST"
    assert manifest["metrics"]["autogluon"]["mape_percent"] is None
    assert manifest["software"]["autogluon"] in {"unknown"} or isinstance(manifest["software"]["autogluon"], str)
    metrics = json.loads((run_dir / "metrics.json").read_text(encoding="utf-8"))
    assert set(metrics["autogluon"]) >= {"mae", "rmse", "r2"}
    assert metrics["autogluon"]["mape_percent"] is None
    assert "linear_regression" in metrics["baselines"]
    assert metrics["baselines"]["pchip"]["status"] == "not_applicable"
    assert "autogluon" in metrics["error_by_load_range"]


def test_autogluon_refuses_row_wise_bagging(tmp_path, monkeypatch):
    config_path = _write_experiment(tmp_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["autogluon"]["num_bag_folds"] = 5
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    monkeypatch.setattr(trainer, "project_root", lambda: tmp_path)
    with pytest.raises(trainer.AutoGluonTrainingError, match="num_bag_folds must be 0"):
        trainer.train_autogluon(config_path)


def test_real_autogluon_small_training_smoke(tmp_path, monkeypatch):
    pytest.importorskip("autogluon.tabular")
    config_path = _write_experiment(tmp_path)
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    config["autogluon"]["time_limit_seconds"] = 45
    config["autogluon"]["presets"] = "medium_quality"
    config_path.write_text(yaml.safe_dump(config), encoding="utf-8")
    monkeypatch.setattr(trainer, "project_root", lambda: tmp_path)
    result = trainer.train_autogluon(config_path)
    assert result["status"] == "completed"
    assert (Path(result["run_dir"]) / "predictions.csv").is_file()



def test_partition_loader_rejects_modified_file_hash(tmp_path, monkeypatch):
    config_path = _write_experiment(tmp_path)
    monkeypatch.setattr(trainer, "project_root", lambda: tmp_path)
    train_path = tmp_path / "data" / "processed" / "splits" / "train.csv"
    train_path.write_text(train_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    with pytest.raises(trainer.AutoGluonTrainingError, match="SHA-256"):
        trainer._load_approved_partitions(config, tmp_path)


def test_partition_validation_rejects_same_unit_in_different_modes_across_splits():
    train = _frame("TR", 0, 2)
    validation = _frame("VA", 10, 2)
    test = _frame("TE", 20, 2)
    validation.loc[0, "unit_id"] = train.loc[0, "unit_id"]
    validation.loc[0, "operating_mode"] = "combined_cycle"
    with pytest.raises(trainer.AutoGluonTrainingError, match="Unit leakage"):
        trainer.validate_partition_frames(
            train, validation, test,
            {"feature_columns": ["power_mw"], "group_columns": ["unit_id", "operating_mode"]},
        )
