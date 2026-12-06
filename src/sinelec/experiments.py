"""Experiment orchestration and immutable run manifests."""
from __future__ import annotations
import hashlib
import json
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
import sklearn
import yaml
from . import __version__
from .config import project_root, resolve_path
from .data import DataValidationError, validate_dataset
from .runtime import detect_device

def _git_commit(root: Path) -> str | None:
    """Return current Git commit, or None when Git metadata is unavailable."""
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True,
                              capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None

def _file_hash(path: Path) -> str:
    """Hash a file in chunks."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def _raw_source_provenance(raw_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Read source sidecars without changing raw source files."""
    records: list[dict[str, Any]] = []
    warnings: list[str] = []
    if not raw_dir.is_dir():
        return records, warnings
    for sidecar in sorted(raw_dir.glob("*.provenance.json")):
        try:
            records.append(json.loads(sidecar.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"Could not read provenance sidecar {sidecar.name}: {exc}")
    return records, warnings


def run_experiment(config: dict[str, Any]) -> dict[str, Any]:
    """Create a traceable run and block explicitly when no validated data exists.

    This bootstrap intentionally does not fit models: the scientific split
    protocol must be approved per unit, operating mode and fuel basis first.
    """
    root = project_root()
    run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
    outputs = resolve_path(config.get("paths", {}).get("outputs", "outputs"), root)
    run_dir = outputs / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    data_cfg = config.get("data", {})
    dataset_path = resolve_path(data_cfg.get("dataset", "data/processed/fuel_curves.csv"), root)
    required = data_cfg.get("required_columns", [])
    warnings: list[str] = []
    dataset_info = None
    metrics: dict[str, Any] = {}
    status = "blocked_no_data"
    if dataset_path.is_file():
        try:
            dataset_info = validate_dataset(dataset_path, required)
            status = "data_validated_modeling_protocol_pending"
            warnings.append("No empirical scores generated: unit/mode-specific validation protocol and independent evidence review are pending.")
        except DataValidationError as exc:
            status = "failed_data_validation"
            warnings.append(str(exc))
    else:
        warnings.append(f"Dataset not found: {dataset_path}")
    device_info = detect_device(config.get("execution", {}).get("device", "auto"))
    source_records, source_warnings = _raw_source_provenance(
        resolve_path(config.get("paths", {}).get("raw", "data/raw"), root)
    )
    warnings.extend(source_warnings)
    manifest = {
        "experiment_id": run_id, "run_name": config.get("experiment", {}).get("run_name"),
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": status, "commit": _git_commit(root),
        "software": {"name": "sinelec-thermal-fuel", "version": __version__,
                     "python": sys.version, "platform": platform.platform(),
                     "numpy": np.__version__, "pandas": pd.__version__,
                     "PyYAML": yaml.__version__, "scikit_learn": sklearn.__version__},
        "configuration": config,
        "data": {"path": str(dataset_path), "sha256": _file_hash(dataset_path) if dataset_path.is_file() else None,
                 "audit": dataset_info, "source_provenance": source_records},
        "models": {"candidates": ["linear_regression", "polynomial_regression", "random_forest", "extra_trees"],
                   "settings": config.get("models", {}), "trained": []},
        "partition": None,
        "seeds": {"project_seed": config.get("project", {}).get("seed")},
        "hardware": {"processor": platform.processor(), "machine": platform.machine(), "compute": device_info},
        "metrics": metrics, "warnings": warnings,
        "limitations": (["No raw source provenance sidecars were found for this run."]
                        if not source_records else [])
                       + ["No empirical training or performance comparison is performed by this bootstrap pipeline.",
                          "Estimated values must not be represented as measurements."],
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest
