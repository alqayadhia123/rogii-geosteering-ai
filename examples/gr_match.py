"""Regularized GR-matching TVT correction on top of lin_top.

The model searches local TVT shifts that improve GR agreement with the paired
typewell, while penalizing large shifts. It uses no hidden test targets.

Usage:
  python examples/gr_match.py --data data/ --out submission_gr.csv
  python examples/gr_match.py --data data/ --params best_params.json
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter, uniform_filter1d

from baseline import predict_well


DEFAULT_PARAMS = {
    "win": 60,
    "search": 12.0,
    "step": 0.5,
    "smooth": 5,
    "lam": 0.05,
}
ALLOWED_PARAMS = set(DEFAULT_PARAMS)


def _validate_params(win, search, step, smooth, lam):
    if win < 2:
        raise ValueError("win must be >= 2")
    if not np.isfinite(search) or search <= 0:
        raise ValueError("search must be finite and > 0")
    if not np.isfinite(step) or step <= 0:
        raise ValueError("step must be finite and > 0")
    if smooth < 1:
        raise ValueError("smooth must be >= 1")
    if not np.isfinite(lam) or lam < 0:
        raise ValueError("lam must be finite and >= 0")


def gr_match_well(df, tw, win=60, search=12.0, step=0.5, smooth=5, lam=0.05):
    """Predict post-PS TVT by correcting lin_top with sliding-window GR match."""
    _validate_params(win, search, step, smooth, lam)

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
        local_base = base[lo:hi]
        local_gr = gr[lo:hi]
        finite = np.isfinite(local_base) & np.isfinite(local_gr)
        local_base, local_gr = local_base[finite], local_gr[finite]
        if len(local_base) == 0:
            offsets.append(0.0)
            continue

        # Keep np.interp inside the measured typewell domain; do not extrapolate.
        valid = (
            (local_base.min() + deltas >= tw_t[0])
            & (local_base.max() + deltas <= tw_t[-1])
        )
        candidates = deltas[valid]
        if len(candidates) == 0:
            offsets.append(0.0)
            continue

        costs = [
            np.mean(
                (local_gr - np.interp(local_base + delta, tw_t, smooth_gr)) ** 2
            ) + lam * delta * delta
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


def load_params(path):
    """Load a JSON parameter object; absent file means documented defaults."""
    if not path:
        return {}
    params_path = Path(path)
    if not params_path.exists():
        print(f"no params file found at {params_path}; using defaults")
        return {}
    with params_path.open("r", encoding="utf-8") as handle:
        params = json.load(handle)
    if not isinstance(params, dict):
        raise ValueError("Parameter JSON must contain an object")
    unknown = set(params).difference(ALLOWED_PARAMS)
    if unknown:
        raise ValueError(f"Unknown GR-matching parameters: {sorted(unknown)}")
    print(f"loaded params from {params_path}: {params}")
    return params


def run(data_dir, out, params_path="best_params.json"):
    params = {**DEFAULT_PARAMS, **load_params(params_path)}
    _validate_params(**params)

    test_dir = Path(data_dir) / "test"
    files = sorted(test_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No horizontal-well files found in {test_dir}")

    rows = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        typewell_path = file_path.with_name(f"{well_id}__typewell.csv")
        if not typewell_path.is_file():
            raise FileNotFoundError(f"Missing paired typewell: {typewell_path}")
        frame = pd.read_csv(file_path)
        typewell = pd.read_csv(typewell_path)
        prediction, indices = gr_match_well(frame, typewell, **params)
        rows.extend(
            {"id": f"{well_id}_{int(index)}", "tvt": float(value)}
            for index, value in zip(indices, prediction)
        )

    if not rows:
        raise ValueError("No predictions were generated")
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"gr_match: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--out", default="submission_gr.csv")
    parser.add_argument(
        "--params",
        default="best_params.json",
        help="JSON parameters from tuning; defaults are used if the file is absent",
    )
    args = parser.parse_args()
    run(args.data, args.out, args.params)
