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


def build_candidate_models(seed: int = 42) -> dict[str, Any]:
    """Return deterministic baseline estimators; no estimator is fitted here."""
    return {
        "linear_regression": LinearRegression(),
        "quadratic_polynomial": Pipeline([
            ("features", PolynomialFeatures(degree=2, include_bias=False)),
            ("regressor", LinearRegression()),
        ]),
        "random_forest": RandomForestRegressor(
            n_estimators=300, random_state=seed, n_jobs=-1,
            min_samples_leaf=2,
        ),
        "extra_trees": ExtraTreesRegressor(
            n_estimators=300, random_state=seed, n_jobs=-1,
            min_samples_leaf=2,
        ),
    }
