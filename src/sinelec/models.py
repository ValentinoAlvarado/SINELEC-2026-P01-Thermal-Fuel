"""Conventional regression baselines and tree-based model candidates.

Model construction is separated from training/evaluation so the scientific
validation protocol can be approved before any scores are generated.
"""
from __future__ import annotations

from typing import Any

from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import PolynomialFeatures


def build_candidate_models(seed: int, settings: dict[str, int]) -> dict[str, Any]:
    """Return deterministic baseline estimators using externally supplied settings."""
    required = ("polynomial_degree", "n_estimators", "min_samples_leaf")
    missing = [key for key in required if key not in settings]
    if missing:
        raise ValueError(f"Missing model settings: {', '.join(missing)}")
    if settings["polynomial_degree"] < 1 or settings["n_estimators"] < 1 or settings["min_samples_leaf"] < 1:
        raise ValueError("Model hyperparameters must be positive integers")
    return {
        "linear_regression": LinearRegression(),
        "polynomial_regression": Pipeline([
            ("features", PolynomialFeatures(degree=settings["polynomial_degree"], include_bias=False)),
            ("regressor", LinearRegression()),
        ]),
        "random_forest": RandomForestRegressor(
            n_estimators=settings["n_estimators"], random_state=seed, n_jobs=-1,
            min_samples_leaf=settings["min_samples_leaf"],
        ),
        "extra_trees": ExtraTreesRegressor(
            n_estimators=settings["n_estimators"], random_state=seed, n_jobs=-1,
            min_samples_leaf=settings["min_samples_leaf"],
        ),
    }
