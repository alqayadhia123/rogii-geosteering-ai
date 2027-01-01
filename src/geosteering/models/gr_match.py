"""Regularized GR-matching TVT correction.

The implementation is part of the installable package; CLI orchestration
remains in examples.gr_match.
"""
from numbers import Integral, Real

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter, uniform_filter1d

from .baseline import predict_well

DEFAULT_PARAMS = {"win": 60, "search": 12.0, "step": 0.5, "smooth": 5, "lam": 0.05}
BOUNDS = {
    "win": (20, 150),
    "search": (4.0, 25.0),
    "lam": (0.02, 1.0),
    "smooth": (1, 9),
    "step": (0.25, 1.0),
}
ALLOWED_PARAMS = set(DEFAULT_PARAMS)


def validate_params(params):
    """Validate a partial parameter mapping against bounds and cross-constraints."""
    if not isinstance(params, dict):
        raise ValueError("GR-matching parameters must be a JSON object/dict")
    unknown = set(params).difference(ALLOWED_PARAMS)
    if unknown:
        raise ValueError(f"Unknown GR-matching parameters: {sorted(unknown)}")

    for key, value in params.items():
        lo, hi = BOUNDS[key]
        if isinstance(value, bool) or not isinstance(value, Real) or not np.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
        if not lo <= value <= hi:
            raise ValueError(f"{key} must be within [{lo}, {hi}]; got {value}")
        if key in {"win", "smooth"} and not isinstance(value, Integral):
            raise ValueError(f"{key} must be an integer")

    effective = {**DEFAULT_PARAMS, **params}
    if effective["smooth"] % 2 == 0:
        raise ValueError("smooth must be odd")
    if effective["win"] < 6 * effective["smooth"]:
        raise ValueError("win must be >= 6 * smooth")
    return dict(params)


def gr_match_well(df, tw, win=60, search=12.0, step=0.5, smooth=5, lam=0.05):
    """Predict post-PS TVT using local GR matching constrained to Typewell domain."""
    params = {"win": win, "search": search, "step": step, "smooth": smooth, "lam": lam}
    validate_params(params)

    required_tw = {"TVT", "GR"}
    missing_tw = required_tw.difference(tw.columns)
    if missing_tw:
        raise ValueError(f"Typewell missing columns: {sorted(missing_tw)}")
    tw_t = pd.to_numeric(tw["TVT"], errors="coerce").to_numpy(dtype=float)
    tw_g = pd.to_numeric(tw["GR"], errors="coerce").to_numpy(dtype=float)
    if len(tw_t) < 2 or not np.isfinite(tw_t).all() or not np.isfinite(tw_g).all():
        raise ValueError("Typewell TVT/GR must be finite and contain at least 2 rows")
    if not np.all(np.diff(tw_t) > 0):
        raise ValueError("Typewell TVT must be strictly increasing")

    base, idx = predict_well(df, "lin_top")
    gr_all = pd.to_numeric(df["GR"], errors="coerce").to_numpy(dtype=float)
    gr = gr_all[idx]
    if not np.isfinite(gr).all():
        raise ValueError("Test-well GR must be finite over prediction rows")

    smooth_gr = uniform_filter1d(tw_g, size=3, mode="nearest")
    deltas = np.arange(-search, search + step * 0.5, step)
    n = len(idx)
    centers = np.arange(0, n, max(win // 3, 1))
    offsets = []

    for center in centers:
        lo = max(0, center - win // 2)
        hi = min(n, center + win // 2 + 1)
        local_base, local_gr = base[lo:hi], gr[lo:hi]
        valid_rows = np.isfinite(local_base) & np.isfinite(local_gr)
        local_base, local_gr = local_base[valid_rows], local_gr[valid_rows]
        if len(local_base) == 0:
            offsets.append(0.0)
            continue

        valid_shifts = (
            (local_base.min() + deltas >= tw_t[0])
            & (local_base.max() + deltas <= tw_t[-1])
        )
        candidates = deltas[valid_shifts]
        if len(candidates) == 0:
            offsets.append(0.0)
            continue
        costs = [
            np.mean((local_gr - np.interp(local_base + delta, tw_t, smooth_gr)) ** 2)
            + lam * delta * delta
            for delta in candidates
        ]
        offsets.append(float(candidates[int(np.argmin(costs))]))

    offsets = np.asarray(offsets, dtype=float)
    filter_size = min(smooth, len(offsets))
    if filter_size % 2 == 0:
        filter_size = max(1, filter_size - 1)
    offsets = median_filter(offsets, size=filter_size, mode="nearest")
    offset_curve = np.interp(np.arange(n), centers, offsets)
    prediction = base + offset_curve
    if not np.isfinite(prediction).all():
        raise ValueError("GR matching produced non-finite predictions")
    return prediction, idx


__all__ = ["DEFAULT_PARAMS", "BOUNDS", "ALLOWED_PARAMS", "validate_params", "gr_match_well"]
