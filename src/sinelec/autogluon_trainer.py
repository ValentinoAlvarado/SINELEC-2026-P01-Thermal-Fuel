"""Leakage-aware AutoGluon Tabular training on approved scientific partitions.

This module never creates partitions. It consumes explicit train/validation/test
files whose hashes and grouped separation are recorded in an approved manifest.
"""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import PackageNotFoundError, version
import logging
import platform
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import sklearn
import yaml

from .config import project_root, resolve_path
from .metrics import regression_metrics
from .models import build_candidate_models

LOGGER = logging.getLogger(__name__)
TARGET = "fuel_flow"
MANDATORY_GROUP_COLUMNS = ("unit_id", "operating_mode")
FORBIDDEN_PREDICTORS = {
    "unit_id", "source_id", "source_locator", "fuel_flow", "fuel_unit",
    "fuel_basis", "fuel_type", "evidence_type", "acquisition_id",
    "window_id", "record_id", "row_id", "timestamp", "datetime",
}


class AutoGluonTrainingError(ValueError):
    """Raised when the AutoGluon experiment violates its declared protocol."""


class AutoGluonUnavailable(RuntimeError):
    """Raised when the optional AutoGluon dependency is not installed."""


def _sha256(path: Path) -> str:
    """Return the SHA-256 digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(path: Path, split_name: str) -> pd.DataFrame:
    """Read a partition CSV with explicit errors."""
    if not path.is_file():
        raise AutoGluonTrainingError(f"{split_name} partition not found: {path}")
    try:
        frame = pd.read_csv(path)
    except Exception as exc:
        raise AutoGluonTrainingError(f"Cannot read {split_name} partition {path}: {exc}") from exc
    if frame.empty:
        raise AutoGluonTrainingError(f"{split_name} partition is empty")
    return frame


def validate_partition_frames(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    test: pd.DataFrame,
    settings: dict[str, Any],
) -> dict[str, Any]:
    """Validate target physics, feature whitelist and group-disjoint partitions."""
    target = str(settings.get("target", TARGET))
    if target != TARGET:
        raise AutoGluonTrainingError("The scientific target must be fuel_flow")
    features = settings.get("feature_columns", ["power_mw"])
    if not isinstance(features, list) or not features or not all(isinstance(x, str) for x in features):
        raise AutoGluonTrainingError("feature_columns must be a non-empty list of column names")
    forbidden = FORBIDDEN_PREDICTORS | set(settings.get("post_prediction_columns", []))
    unsafe = sorted(set(features) & forbidden)
    if unsafe:
        raise AutoGluonTrainingError(f"Forbidden/leakage predictors configured: {unsafe}")

    group_columns = settings.get("group_columns", list(MANDATORY_GROUP_COLUMNS))
    if not isinstance(group_columns, list) or not set(MANDATORY_GROUP_COLUMNS).issubset(group_columns):
        raise AutoGluonTrainingError(
            "group_columns must include unit_id and operating_mode to prevent group leakage"
        )
    splits = {"train": train, "validation": validation, "test": test}
    required = set(features) | {
        target, "fuel_unit", "fuel_basis", "fuel_type",
        "source_id", "source_locator", "evidence_type",
    } | set(group_columns)
    for name, frame in splits.items():
        missing = sorted(required - set(frame.columns))
        if missing:
            raise AutoGluonTrainingError(f"{name} partition missing columns: {missing}")
        if frame[list(required)].isna().any().any():
            raise AutoGluonTrainingError(f"{name} partition contains nulls in required scientific columns")
        y = pd.to_numeric(frame[target], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(y).all() or (y < 0).any():
            raise AutoGluonTrainingError(f"{name}.{target} must be finite and non-negative")
        for feature in features:
            values = pd.to_numeric(frame[feature], errors="coerce").to_numpy(dtype=float)
            if not np.isfinite(values).all():
                raise AutoGluonTrainingError(f"{name}.{feature} must be finite numeric data")

    all_frames = [train, validation, test]
    evidence_types = {
        str(value).strip().lower()
        for frame in all_frames for value in frame["evidence_type"].unique()
    }
    if len(evidence_types) != 1 or not evidence_types.issubset(
        {"measured", "documented_reference", "estimated"}
    ):
        raise AutoGluonTrainingError(
            f"Partitions must use one declared evidence_type; found {sorted(evidence_types)}"
        )
    for physical_column in ("fuel_unit", "fuel_basis", "fuel_type"):
        observed = set()
        for frame in all_frames:
            observed.update(frame[physical_column].astype(str).str.strip().str.lower().unique())
        if len(observed) != 1:
            raise AutoGluonTrainingError(
                f"Partitions mix {physical_column}: {sorted(observed)}; normalize only with traceable evidence"
            )
        if next(iter(observed)) in {"", "unknown", "not_documented", "not documented", "unspecified", "na", "n/a"}:
            raise AutoGluonTrainingError(f"{physical_column} has no verified physical definition")

    group_sets: dict[str, set[tuple[str, ...]]] = {}
    for name, frame in splits.items():
        group_sets[name] = set(
            frame[list(group_columns)].astype(str).itertuples(index=False, name=None)
        )
    unit_sets = {
        name: set(frame["unit_id"].astype(str).unique().tolist())
        for name, frame in splits.items()
    }
    names = list(group_sets)
    for index, left in enumerate(names):
        for right in names[index + 1:]:
            overlap = group_sets[left] & group_sets[right]
            if overlap:
                sample = sorted(overlap)[:5]
                raise AutoGluonTrainingError(
                    f"Group leakage between {left} and {right} on {group_columns}: {sample}"
                )
            shared_units = unit_sets[left] & unit_sets[right]
            if shared_units:
                raise AutoGluonTrainingError(
                    f"Unit leakage between {left} and {right}; units must be disjoint: {sorted(shared_units)[:5]}"
                )

    return {
        "target": target,
        "feature_columns": features,
        "group_columns": group_columns,
        "rows": {name: int(len(frame)) for name, frame in splits.items()},
        "groups": {name: int(len(group_sets[name])) for name in names},
        "fuel_unit": next(iter(set(train["fuel_unit"].astype(str)))),
        "fuel_basis": next(iter(set(train["fuel_basis"].astype(str)))),
        "fuel_type": next(iter(set(train["fuel_type"].astype(str)))),
        "evidence_type": next(iter({
            str(value).strip().lower()
            for frame in all_frames for value in frame["evidence_type"].unique()
        })),
        "source_ids": sorted({
            str(value) for frame in all_frames for value in frame["source_id"].unique()
        }),
    }


def _load_approved_partitions(config: dict[str, Any], root: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any], dict[str, Any]]:
    """Load exact partition files and verify their approved manifest and hashes."""
    partition_cfg = config.get("partitions", {})
    manifest_path = resolve_path(partition_cfg.get("manifest", ""), root)
    if not str(partition_cfg.get("manifest", "")).strip() or not manifest_path.is_file():
        raise AutoGluonTrainingError(f"Approved partition manifest not found: {manifest_path}")
    try:
        split_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise AutoGluonTrainingError(f"Cannot read partition manifest: {exc}") from exc
    if split_manifest.get("protocol_status") != "approved":
        raise AutoGluonTrainingError("Partition manifest protocol_status must equal 'approved'")
    if not split_manifest.get("strategy"):
        raise AutoGluonTrainingError("Approved partition manifest must declare its split strategy")
    if not split_manifest.get("protocol_id") or not split_manifest.get("approved_by") or not split_manifest.get("approved_at"):
        raise AutoGluonTrainingError("Approved partition manifest must identify protocol_id, approved_by and approved_at")

    frames: dict[str, pd.DataFrame] = {}
    hashes: dict[str, str] = {}
    for name in ("train", "validation", "test"):
        raw_path = partition_cfg.get(f"{name}_path")
        if not raw_path:
            raise AutoGluonTrainingError(f"Missing partitions.{name}_path in configuration")
        path = resolve_path(raw_path, root)
        frames[name] = _read_csv(path, name)
        hashes[name] = _sha256(path)
    declared_hashes = split_manifest.get("files_sha256", {})
    for name, digest in hashes.items():
        if declared_hashes.get(name) != digest:
            raise AutoGluonTrainingError(f"{name} partition SHA-256 does not match approved split manifest")
    validation_info = validate_partition_frames(
        frames["train"], frames["validation"], frames["test"], config.get("data", {})
    )
    declared_groups = split_manifest.get("group_columns")
    if declared_groups != validation_info["group_columns"]:
        raise AutoGluonTrainingError("Partition manifest group_columns differ from configured group_columns")
    return frames["train"], frames["validation"], frames["test"], split_manifest, {
        **validation_info, "sha256": hashes, "manifest_path": str(manifest_path)
    }


def _load_predictor_class():
    """Import AutoGluon lazily so core SINELEC commands do not require it."""
    try:
        from autogluon.tabular import TabularPredictor
    except ImportError as exc:
        raise AutoGluonUnavailable(
            "AutoGluon Tabular is optional. Install with: "
            "python -m pip install -e '.[autogluon,dev]'"
        ) from exc
    return TabularPredictor


def _load_run_config(path: str | Path) -> dict[str, Any]:
    """Load and minimally validate AutoGluon YAML configuration."""
    config_path = Path(path)
    if not config_path.is_file():
        raise AutoGluonTrainingError(f"Configuration not found: {config_path}")
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise AutoGluonTrainingError(f"Cannot read AutoGluon config: {exc}") from exc
    if not isinstance(config, dict):
        raise AutoGluonTrainingError("AutoGluon config root must be a mapping")
    return config


def _load_configured_baselines(
    train: pd.DataFrame, test: pd.DataFrame, features: list[str], settings: dict[str, Any], seed: int
) -> tuple[dict[str, Any], dict[str, np.ndarray]]:
    """Fit existing SINELEC baselines on train only and score the same untouched test set."""
    x_train, x_test = train[features], test[features]
    y_train, y_test = train[TARGET], test[TARGET]
    models = build_candidate_models(seed, settings)
    results: dict[str, Any] = {}
    predictions_by_model: dict[str, np.ndarray] = {}
    for name, estimator in models.items():
        estimator.fit(x_train, y_train)
        predictions = np.asarray(estimator.predict(x_test), dtype=float)
        predictions_by_model[name] = predictions
        results[name] = regression_metrics(y_test, predictions, calculate_mape=False)
    results["pchip"] = {
        "status": "not_applicable",
        "reason": "Grouped holdout keeps each unit/mode curve entirely in one partition; "
                  "within-curve PCHIP interpolation cannot be evaluated on unseen groups without leakage."
    }
    return results, predictions_by_model


def _load_range_errors(test: pd.DataFrame, predictions: np.ndarray, bins: int) -> list[dict[str, Any]]:
    """Report absolute-error metrics over load ranges defined from test power quantiles."""
    power = pd.to_numeric(test["power_mw"], errors="raise").to_numpy(dtype=float)
    actual = test[TARGET].to_numpy(dtype=float)
    edges = np.unique(np.quantile(power, np.linspace(0, 1, bins + 1)))
    if len(edges) < 2:
        return [{"status": "not_applicable", "reason": "Test set has no load-range variation"}]
    labels = np.digitize(power, edges[1:-1], right=True)
    output = []
    for index in sorted(set(labels.tolist())):
        mask = labels == index
        output.append({
            "range_index": int(index + 1),
            "power_mw_min": float(power[mask].min()),
            "power_mw_max": float(power[mask].max()),
            "n": int(mask.sum()),
            "mae": float(np.mean(np.abs(actual[mask] - predictions[mask]))),
            "rmse": float(np.sqrt(np.mean((actual[mask] - predictions[mask]) ** 2))),
        })
    return output


def train_autogluon(config_path: str | Path) -> dict[str, Any]:
    """Train AutoGluon only on approved, hash-verified, group-disjoint partitions."""
    root = project_root()
    config = _load_run_config(config_path)
    ag_cfg = config.get("autogluon", {})
    data_cfg = config.get("data", {})
    if ag_cfg.get("problem_type") != "regression":
        raise AutoGluonTrainingError("autogluon.problem_type must be explicitly set to regression")
    if not ag_cfg.get("eval_metric"):
        raise AutoGluonTrainingError("autogluon.eval_metric must be explicit")
    if not data_cfg.get("feature_columns"):
        raise AutoGluonTrainingError("data.feature_columns must explicitly whitelist predictors")
    preset = str(ag_cfg.get("presets", "medium_quality"))
    if preset not in {"medium_quality", "good_quality"}:
        raise AutoGluonTrainingError("Allowed presets are medium_quality and good_quality")
    if int(ag_cfg.get("time_limit_seconds", 600)) < 1:
        raise AutoGluonTrainingError("time_limit_seconds must be a positive integer")
    if int(ag_cfg.get("load_range_bins", 4)) < 1:
        raise AutoGluonTrainingError("load_range_bins must be a positive integer")
    if int(ag_cfg.get("num_bag_folds", 0)) != 0:
        raise AutoGluonTrainingError(
            "num_bag_folds must be 0: AutoGluon row-wise bagging is disabled until group-aware folds are implemented"
        )
    if int(ag_cfg.get("num_stack_levels", 0)) != 0:
        raise AutoGluonTrainingError(
            "num_stack_levels must be 0 while bagging/group-aware cross-validation is disabled"
        )
    train, validation, test, split_manifest, partition_info = _load_approved_partitions(config, root)
    for frame in (train, validation, test):
        frame[TARGET] = pd.to_numeric(frame[TARGET], errors="raise")
        for feature in partition_info["feature_columns"]:
            frame[feature] = pd.to_numeric(frame[feature], errors="raise")
    predictor_class = _load_predictor_class()

    seed = int(config.get("project", {}).get("seed", 42))
    run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
    output_root = resolve_path(config.get("paths", {}).get("outputs", "outputs"), root)
    run_dir = output_root / "autogluon" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    model_path = run_dir / "model"
    features = partition_info["feature_columns"]
    target = partition_info["target"]

    predictor = predictor_class(
        label=target,
        problem_type="regression",
        eval_metric=str(ag_cfg.get("eval_metric", "root_mean_squared_error")),
        path=str(model_path),
        verbosity=int(ag_cfg.get("verbosity", 2)),
    )
    fit_data = train[features + [target]].copy()
    tuning_data = validation[features + [target]].copy()
    test_data = test[features + [target]].copy()
    predictor.fit(
        train_data=fit_data,
        tuning_data=tuning_data,
        presets=str(ag_cfg.get("presets", "medium_quality")),
        time_limit=int(ag_cfg.get("time_limit_seconds", 600)),
        num_bag_folds=0,
        num_stack_levels=0,
        random_seed=seed,
        num_gpus=0,
    )
    predictions = np.asarray(predictor.predict(test_data[features]), dtype=float)
    if predictions.shape != (len(test_data),) or not np.isfinite(predictions).all():
        raise AutoGluonTrainingError("AutoGluon returned invalid predictions")
    y_test = test_data[target].to_numpy(dtype=float)
    ag_metrics = regression_metrics(y_test, predictions, calculate_mape=False)
    leaderboard = predictor.leaderboard(silent=True)
    leaderboard.to_csv(run_dir / "leaderboard.csv", index=False)
    prediction_frame = test[["unit_id", "operating_mode", "power_mw", target]].copy()
    prediction_frame["prediction_fuel_flow"] = predictions
    prediction_frame["residual"] = y_test - predictions
    prediction_frame.to_csv(run_dir / "predictions.csv", index=False)
    baseline_metrics, baseline_predictions = _load_configured_baselines(
        train, test, features, config.get("baselines", {}), seed
    )
    error_by_load_range = {
        "autogluon": _load_range_errors(test, predictions, int(ag_cfg.get("load_range_bins", 4)))
    }
    for baseline_name, baseline_prediction in baseline_predictions.items():
        error_by_load_range[baseline_name] = _load_range_errors(
            test, baseline_prediction, int(ag_cfg.get("load_range_bins", 4))
        )
    metrics_payload = {
        "autogluon": ag_metrics,
        "baselines": baseline_metrics,
        "error_by_load_range": error_by_load_range,
        "leaderboard_scope": "AutoGluon internal validation only; independent test was not used for model selection.",
    }
    (run_dir / "metrics.json").write_text(
        json.dumps(metrics_payload, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    feature_importance: dict[str, Any] | None = None
    try:
        importance = predictor.feature_importance(data=validation[features + [target]], silent=True)
        importance.to_csv(run_dir / "feature_importance.csv")
        feature_importance = {"path": "feature_importance.csv", "status": "computed_on_validation"}
    except Exception as exc:
        LOGGER.warning("Feature importance unavailable: %s", exc)
        feature_importance = {"status": "unavailable", "reason": str(exc)}

    try:
        ag_version = version("autogluon.tabular")
    except PackageNotFoundError:
        ag_version = "unknown"
    manifest = {
        "experiment_id": run_id,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "completed",
        "commit": _git_commit(root),
        "software": {
            "python": sys.version, "platform": platform.platform(),
            "numpy": np.__version__, "pandas": pd.__version__,
            "scikit_learn": sklearn.__version__, "pyyaml": yaml.__version__,
            "autogluon": ag_version,
        },
        "configuration": config,
        "partition": {
            "protocol_id": split_manifest["protocol_id"],
            "approved_by": split_manifest["approved_by"],
            "approved_at": split_manifest["approved_at"],
            "strategy": split_manifest.get("strategy"),
            **partition_info,
        },
        "target": target,
        "features": features,
        "excluded_predictors": sorted(FORBIDDEN_PREDICTORS | set(data_cfg.get("post_prediction_columns", []))),
        "seed": seed,
        "hardware": {"processor": platform.processor(), "machine": platform.machine(), "device": "cpu"},
        "metrics": metrics_payload,
        "warnings": [
            "AutoGluon leaderboard reports internal validation scores, not scientific test scores.",
            "MAPE is intentionally omitted until a fuel-flow denominator stability threshold is scientifically specified.",
            "PCHIP is not applicable to the unseen unit/mode group holdout protocol.",
        ],
        "limitations": [
            "AutoGluon bagging and stacking are disabled because row-wise folds are not group-aware.",
            "No scientific claims are made beyond the approved held-out test partition.",
        ],
        "autogluon": {
            "problem_type": "regression",
            "eval_metric": ag_cfg.get("eval_metric", "root_mean_squared_error"),
            "presets": ag_cfg.get("presets", "medium_quality"),
            "time_limit_seconds": ag_cfg.get("time_limit_seconds", 600),
            "num_bag_folds": 0, "num_stack_levels": 0,
            "random_seed": seed,
            "model_path": str(model_path),
            "feature_importance": feature_importance,
        },
        "artifacts": ["model/", "leaderboard.csv", "predictions.csv", "metrics.json"],
    }
    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"status": "completed", "experiment_id": run_id, "run_dir": str(run_dir), "manifest": manifest}


def _git_commit(root: Path) -> str | None:
    """Return current Git commit when available."""
    import subprocess
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=root, check=True,
            capture_output=True, text=True, timeout=5
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def run_autogluon_from_config(config_path: str | Path) -> dict[str, Any]:
    """Return BLOCKED for missing/unapproved partitions; otherwise train the model."""
    try:
        return train_autogluon(config_path)
    except (AutoGluonTrainingError, AutoGluonUnavailable) as exc:
        return {"status": "BLOCKED", "reason": str(exc), "metrics": {}, "artifacts": []}
