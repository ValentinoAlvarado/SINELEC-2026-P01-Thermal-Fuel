"""Reproducible acquisition for explicitly registered source files."""
from __future__ import annotations
import hashlib
import json
import logging
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger(__name__)

class AcquisitionError(RuntimeError):
    """Raised when a registered source cannot be acquired or verified."""

def sha256_file(path: Path) -> str:
    """Calculate SHA-256 in bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def download_source(source: dict[str, Any], raw_dir: Path, *, retries: int, timeout: int) -> dict[str, Any]:
    """Download a registered HTTPS URL, verify integrity, and write provenance.

    Existing files are reused only when their provenance sidecar and digest
    match the current source registration. Existing raw files are never
    overwritten; use a new versioned filename to acquire a changed source.
    Optional bearer authentication is read from a named environment variable.
    """
    required = ("id", "url", "filename", "license", "version", "units", "source_date")
    missing = [key for key in required if not source.get(key)]
    if missing:
        raise AcquisitionError(f"Source metadata missing fields: {', '.join(missing)}")
    if not str(source["url"]).startswith("https://"):
        raise AcquisitionError("Only explicitly registered HTTPS URLs are accepted")
    filename = Path(str(source["filename"]))
    if filename.name != str(source["filename"]) or filename.name in {"", ".", ".."}:
        raise AcquisitionError("filename must be a simple file name without path components")
    if retries < 1:
        raise AcquisitionError("retries must be >= 1")
    if timeout < 1:
        raise AcquisitionError("timeout must be >= 1 second")
    raw_dir.mkdir(parents=True, exist_ok=True)
    destination = raw_dir / filename
    expected = source.get("sha256")
    sidecar = destination.with_suffix(destination.suffix + ".provenance.json")
    if destination.exists():
        if not destination.is_file() or not sidecar.is_file():
            raise AcquisitionError(
                f"Raw file already exists without verifiable provenance: {destination}. "
                "Preserve it and register a new versioned filename."
            )
        try:
            previous = json.loads(sidecar.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise AcquisitionError(f"Invalid provenance sidecar for {destination}: {exc}") from exc
        actual = sha256_file(destination)
        same_registration = all(previous.get(key) == source.get(key)
                                for key in ("source_id", "url", "source_date", "version", "license", "units"))
        if same_registration and previous.get("sha256") == actual and (not expected or expected == actual):
            return {"source_id": source["id"], "status": "reused", "path": str(destination),
                    "sha256": actual, "url": source["url"]}
        raise AcquisitionError(
            f"Existing raw file does not match this source registration: {destination}. "
            "Raw originals are immutable; register a new versioned filename."
        )
    headers = {"User-Agent": "SINELEC-2026-P01/0.1.0"}
    token_env = source.get("bearer_token_env")
    if token_env:
        token = os.getenv(str(token_env))
        if not token:
            raise AcquisitionError(f"Required environment variable {token_env} is not set")
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(str(source["url"]), headers=headers)
    last_error: Exception | None = None
    payload: bytes | None = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status = getattr(response, "status", None)
                final_url = response.geturl()
                if status != 200:
                    raise AcquisitionError(f"Unexpected HTTP status {status} for {source['id']}")
                if not final_url.startswith("https://"):
                    raise AcquisitionError(f"Refusing non-HTTPS redirect for {source['id']}: {final_url}")
                payload = response.read()
            if not payload:
                raise AcquisitionError(f"Empty response for source {source['id']}")
            break
        except (urllib.error.URLError, TimeoutError, AcquisitionError) as exc:
            last_error = exc
            if attempt == retries:
                break
            time.sleep(min(2 ** (attempt - 1), 8))
    if payload is None:
        raise AcquisitionError(f"Download failed for {source['id']}: {last_error}") from last_error
    digest = hashlib.sha256(payload).hexdigest()
    if expected and digest.lower() != str(expected).lower():
        raise AcquisitionError(f"SHA-256 mismatch for {source['id']}: expected {expected}, received {digest}")
    temporary = destination.with_suffix(destination.suffix + ".part")
    temporary.write_bytes(payload)
    temporary.replace(destination)
    provenance = {
        "source_id": source["id"], "url": source["url"], "filename": filename.name,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_date": source["source_date"], "version": source["version"],
        "license": source["license"], "units": source["units"], "sha256": digest,
        "bytes": len(payload), "http_status": 200,
    }
    sidecar.write_text(json.dumps(provenance, indent=2, ensure_ascii=False), encoding="utf-8")
    LOGGER.info("Downloaded source %s (%s bytes)", source["id"], len(payload))
    return {"source_id": source["id"], "status": "downloaded", "path": str(destination),
            "sha256": digest, "provenance": str(sidecar), "url": source["url"]}

def acquire_registered_sources(
    sources_config: dict[str, Any],
    raw_dir: Path,
    *,
    retries: int,
    timeout: int,
) -> list[dict[str, Any]]:
    """Acquire declared sources using configured paths and retry parameters."""
    sources = sources_config.get("sources", [])
    if not isinstance(sources, list):
        raise AcquisitionError("sources must be a YAML list")
    results = []
    for source in sources:
        if not isinstance(source, dict):
            raise AcquisitionError("Each source entry must be a mapping")
        results.append(download_source(source, raw_dir, retries=retries, timeout=timeout))
    return results
