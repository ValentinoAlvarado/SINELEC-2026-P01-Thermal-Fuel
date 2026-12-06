"""CLI integration tests."""
from __future__ import annotations

import json

from sinelec.cli import main


def test_acquire_with_empty_registry_is_explicit_and_successful(capsys):
    assert main(["acquire"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["sources_registered"] == 0
    assert result["results"] == []


def test_audit_reports_missing_dataset_as_blocked(capsys):
    assert main(["audit"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "blocked_or_invalid"
    assert "Dataset not found" in result["reason"]


def test_run_emits_manifest_without_fabricating_results(capsys):
    assert main(["run"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "blocked_no_data"
    assert result["metrics"] == {}
    assert result["models"]["trained"] == []
