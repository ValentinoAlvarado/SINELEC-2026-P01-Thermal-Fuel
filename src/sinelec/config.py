"""Configuration loading and validation."""
from __future__ import annotations
from pathlib import Path
from typing import Any
import yaml

class ConfigurationError(ValueError):
    """Raised when a project configuration is missing or invalid."""

def project_root() -> Path:
    """Return repository root based on the installed package location."""
    return Path(__file__).resolve().parents[2]

def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML mapping; reject missing, malformed, or non-mapping documents."""
    config_path = Path(path)
    if not config_path.is_absolute():
        config_path = project_root() / config_path
    if not config_path.is_file():
        raise ConfigurationError(f"Configuration file not found: {config_path}")
    try:
        payload = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigurationError(f"Invalid YAML in {config_path}: {exc}") from exc
    if not isinstance(payload, dict):
        raise ConfigurationError(f"Expected a YAML mapping in {config_path}")
    return payload

def resolve_path(value: str, root: Path | None = None) -> Path:
    """Resolve a configured path relative to repository root."""
    base = root or project_root()
    candidate = Path(value)
    return candidate if candidate.is_absolute() else (base / candidate).resolve()
