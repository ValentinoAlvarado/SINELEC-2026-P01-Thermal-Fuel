"""Optional compute-device detection with a safe CPU fallback."""
from __future__ import annotations

import importlib.util
from typing import Any


def detect_device(preference: str = "auto") -> dict[str, Any]:
    """Detect CUDA only when PyTorch is installed; otherwise select CPU.

    Scikit-learn estimators in this project are CPU estimators. CUDA detection
    is metadata for optional future neural models, not a claim of GPU training.
    """
    normalized = preference.strip().lower()
    if normalized not in {"auto", "cpu", "cuda"}:
        raise ValueError("device must be one of: auto, cpu, cuda")
    result: dict[str, Any] = {
        "requested": normalized,
        "selected": "cpu",
        "torch_available": False,
        "cuda_available": False,
        "fallback_reason": None,
    }
    if normalized == "cpu":
        return result
    if importlib.util.find_spec("torch") is None:
        result["fallback_reason"] = "PyTorch is not installed; CPU selected"
        return result
    try:
        import torch
        result["torch_available"] = True
        result["cuda_available"] = bool(torch.cuda.is_available())
        if result["cuda_available"]:
            result["selected"] = "cuda"
        else:
            result["fallback_reason"] = "CUDA is unavailable; CPU selected"
    except (ImportError, RuntimeError) as exc:
        result["fallback_reason"] = f"PyTorch/CUDA detection failed: {exc}; CPU selected"
    return result
