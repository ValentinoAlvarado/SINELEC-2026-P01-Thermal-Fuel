"""Regression metrics with explicit handling of undefined percentage errors."""
from __future__ import annotations
from typing import Any
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

def regression_metrics(y_true: Any, y_pred: Any) -> dict[str, float | None]:
    """Compute MAE, RMSE, R² and MAPE; MAPE is undefined if any target is zero."""
    actual = np.asarray(y_true, dtype=float)
    predicted = np.asarray(y_pred, dtype=float)
    if actual.ndim != 1 or predicted.ndim != 1 or actual.shape != predicted.shape:
        raise ValueError("y_true and y_pred must be one-dimensional arrays of equal length")
    if actual.size < 1 or not np.isfinite(actual).all() or not np.isfinite(predicted).all():
        raise ValueError("Metric inputs must be non-empty and finite")
    mape = None if np.any(actual == 0) else float(np.mean(np.abs((actual - predicted) / actual)) * 100.0)
    r2 = float(r2_score(actual, predicted)) if actual.size >= 2 else None
    return {"mae": float(mean_absolute_error(actual, predicted)),
            "rmse": float(np.sqrt(mean_squared_error(actual, predicted))),
            "r2": r2, "mape_percent": mape}
