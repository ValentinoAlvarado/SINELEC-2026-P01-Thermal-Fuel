"""Command-line entry point for the optional AutoGluon experiment."""
from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from sinelec.autogluon_trainer import run_autogluon_from_config  # noqa: E402


def main() -> int:
    """Run AutoGluon or return an explicit blocked status."""
    parser = argparse.ArgumentParser(description="SINELEC P01 AutoGluon Tabular experiment")
    parser.add_argument("--config", default="configs/autogluon.yaml")
    parser.add_argument("--log-level", default="INFO")
    args = parser.parse_args()
    logging.basicConfig(
        level=getattr(logging, args.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    result = run_autogluon_from_config(args.config)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 0 if result.get("status") == "completed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
