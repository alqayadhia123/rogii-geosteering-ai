"""Baseline TVT prediction methods.

This module contains the reusable prediction core. Command-line orchestration
remains in :mod:`examples.baseline`.
"""
import numpy as np
import pandas as pd


def predict_well(df, method="flat_top", k=50):
    """Predict TVT for rows after the contiguous observed TVT_input prefix.

    Parameters
    ----------
    df : pandas.DataFrame
        Must contain MD, Z, and TVT_input. Unknown target rows are represented
        by non-finite TVT_input values after the observed prefix.
    method : {"last_tvt", "flat_top", "lin_top"}
        Baseline strategy.
    k : int
        Number of latest observed rows used by lin_top.

    Returns
    -------
    prediction : numpy.ndarray
        Predicted TVT values for unknown rows only.
    indices : numpy.ndarray
        Original positional row indices corresponding to predictions.
    """
    required = {"MD", "Z", "TVT_input"}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    if method not in {"last_tvt", "flat_top", "lin_top"}:
        raise ValueError(f"Unknown method: {method}")
    if k < 2:
        raise ValueError("k must be >= 2")

    md = pd.to_numeric(df["MD"], errors="coerce").to_numpy(dtype=float)
    z = pd.to_numeric(df["Z"], errors="coerce").to_numpy(dtype=float)
    tvt_input = pd.to_numeric(df["TVT_input"], errors="coerce").to_numpy(dtype=float)
    known = np.isfinite(tvt_input)
    if not known.any():
        raise ValueError("No finite TVT_input rows")
    if not np.isfinite(md).all() or not np.isfinite(z).all():
        raise ValueError("MD and Z must contain finite values")

    known_idx = np.flatnonzero(known)
    unknown_idx = np.flatnonzero(~known)
    if len(unknown_idx) == 0:
        raise ValueError("No unknown/post-PS rows to predict")
    if not np.array_equal(known_idx, np.arange(known_idx[-1] + 1)):
        raise ValueError("TVT_input known rows must form a contiguous prefix")
    if not np.all(np.diff(md) > 0):
        raise ValueError("MD must be strictly increasing")

    last = known_idx[-1]
    if method == "last_tvt":
        prediction = np.full(len(df), tvt_input[last], dtype=float)
    elif method == "flat_top":
        inferred_top = tvt_input[last] + z[last]
        prediction = inferred_top - z
    else:
        fit_idx = known_idx[-k:]
        inferred_top = tvt_input[fit_idx] + z[fit_idx]
        if len(fit_idx) < 2:
            prediction = (tvt_input[last] + z[last]) - z
        else:
            slope, intercept = np.polyfit(md[fit_idx], inferred_top, 1)
            prediction = slope * md + intercept - z

    if not np.isfinite(prediction[unknown_idx]).all():
        raise ValueError("Baseline produced non-finite predictions")
    return prediction[unknown_idx], unknown_idx
