"""Command-line interface."""
from __future__ import annotations
import argparse
import json
import logging
from typing import Sequence
from .acquisition import acquire_registered_sources
from .config import load_yaml, resolve_path
from .data import DataValidationError, validate_dataset
from .experiments import run_experiment

def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sinelec", description="SINELEC P01 reproducible pipeline")
    parser.add_argument("command", choices=("audit", "acquire", "run"))
    parser.add_argument("--config", default="configs/project.yaml")
    parser.add_argument("--sources", default="configs/sources.yaml")
    return parser

def main(argv: Sequence[str] | None = None) -> int:
    """Run an audit, source acquisition, or traceable experiment."""
    args = _parser().parse_args(argv)
    config = load_yaml(args.config)
    configured_level = str(config.get("execution", {}).get("log_level", "INFO")).upper()
    logging.basicConfig(level=getattr(logging, configured_level, logging.INFO),
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if args.command == "acquire":
        acquisition = config.get("acquisition", {})
        results = acquire_registered_sources(
            load_yaml(args.sources),
            resolve_path(config["paths"]["raw"]),
            retries=int(acquisition["retries"]),
            timeout=int(acquisition["timeout_seconds"]),
        )
        print(json.dumps({"sources_registered": len(results), "results": results}, indent=2))
        return 0
    if args.command == "audit":
        data_cfg = config.get("data", {})
        try:
            result = validate_dataset(resolve_path(data_cfg.get("dataset", "data/processed/fuel_curves.csv")),
                                      data_cfg.get("required_columns", []))
            print(json.dumps({"status": "valid", "dataset": result}, indent=2))
            return 0
        except DataValidationError as exc:
            print(json.dumps({"status": "blocked_or_invalid", "reason": str(exc)}, indent=2))
            return 2
    manifest = run_experiment(config)
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0 if manifest["status"] == "data_validated_modeling_protocol_pending" else 2
