"""Integration tests for source acquisition and experiment manifests."""
from __future__ import annotations

import hashlib
import json

import pytest

from sinelec.acquisition import AcquisitionError, download_source
from sinelec.experiments import run_experiment


class FakeResponse:
    status = 200

    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self) -> bytes:
        return self.payload

    def geturl(self) -> str:
        return "https://example.org/source.csv"


def source_metadata(payload: bytes) -> dict:
    return {
        "id": "DOC-TEST",
        "url": "https://example.org/source.csv",
        "filename": "source-v1.csv",
        "license": "test-fixture-license",
        "version": "1",
        "units": {"power": "MW", "fuel_flow": "m3/h"},
        "source_date": "2026-01-01",
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def test_download_writes_digest_and_provenance_and_reuses(monkeypatch, tmp_path):
    payload = b"unit_id,power_mw\nA,1\n"
    calls = {"count": 0}

    def fake_urlopen(*args, **kwargs):
        calls["count"] += 1
        return FakeResponse(payload)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    source = source_metadata(payload)
    first = download_source(source, tmp_path, retries=1, timeout=2)
    second = download_source(source, tmp_path, retries=1, timeout=2)

    assert first["status"] == "downloaded"
    assert second["status"] == "reused"
    assert calls["count"] == 1
    sidecar = json.loads((tmp_path / "source-v1.csv.provenance.json").read_text())
    assert sidecar["sha256"] == hashlib.sha256(payload).hexdigest()


def test_existing_raw_file_without_provenance_is_never_overwritten(tmp_path):
    original = b"original source bytes"
    target = tmp_path / "source-v1.csv"
    target.write_bytes(original)
    with pytest.raises(AcquisitionError, match="without verifiable provenance"):
        download_source(source_metadata(b"new bytes"), tmp_path, retries=1, timeout=2)
    assert target.read_bytes() == original


def test_hash_mismatch_does_not_write_raw_file(monkeypatch, tmp_path):
    payload = b"not-the-expected-content"
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: FakeResponse(payload))
    source = source_metadata(payload)
    source["sha256"] = "0" * 64
    with pytest.raises(AcquisitionError, match="SHA-256 mismatch"):
        download_source(source, tmp_path, retries=1, timeout=2)
    assert not (tmp_path / source["filename"]).exists()


def test_experiment_manifest_blocks_when_dataset_is_absent(monkeypatch, tmp_path):
    import sinelec.experiments as experiments

    monkeypatch.setattr(experiments, "project_root", lambda: tmp_path)
    config = {
        "project": {"seed": 42},
        "paths": {"outputs": "outputs"},
        "data": {"dataset": "data/not-present.csv", "required_columns": []},
    }
    manifest = run_experiment(config)
    saved = tmp_path / "outputs" / manifest["experiment_id"] / "manifest.json"
    assert manifest["status"] == "blocked_no_data"
    assert saved.is_file()
    assert json.loads(saved.read_text())["metrics"] == {}
