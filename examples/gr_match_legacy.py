"""Unregularized legacy GR-matching reference implementation.

This preserves the original wide-search/short-window method for controlled
comparison with the regularized implementation in gr_match.py. It is not the
recommended default model.

Usage:
  python examples/gr_match_legacy.py --data data/ --out submission_gr_legacy.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter, uniform_filter1d

from geosteering.models.baseline import predict_well


def gr_match_well_legacy(df, tw, win=30, search=40.0, step=0.5, smooth=5):
    if win < 2 or search <= 0 or step <= 0 or smooth < 1:
        raise ValueError("Require win >= 2, search > 0, step > 0, smooth >= 1")
    required = {"TVT", "GR"}
    if not required.issubset(tw.columns):
        raise ValueError(f"Typewell must contain {sorted(required)}")
    tw_t = pd.to_numeric(tw["TVT"], errors="coerce").to_numpy(dtype=float)
    tw_g = pd.to_numeric(tw["GR"], errors="coerce").to_numpy(dtype=float)
    if len(tw_t) < 2 or not np.isfinite(tw_t).all() or not np.isfinite(tw_g).all():
        raise ValueError("Typewell TVT/GR must be finite and contain >= 2 rows")
    if not np.all(np.diff(tw_t) > 0):
        raise ValueError("Typewell TVT must be strictly increasing")

    base, idx = predict_well(df, "lin_top")
    gr = pd.to_numeric(df["GR"], errors="coerce").to_numpy(dtype=float)[idx]
    if not np.isfinite(gr).all():
        raise ValueError("Prediction-interval GR must be finite")
    tw_g = uniform_filter1d(tw_g, size=3, mode="nearest")
    deltas = np.arange(-search, search + step * 0.5, step)
    n = len(idx)
    centers = np.arange(0, n, max(win // 3, 1))
    offsets = []

    for center in centers:
        lo = max(0, center - win // 2)
        hi = min(n, center + win // 2 + 1)
        local_base, local_gr = base[lo:hi], gr[lo:hi]
        # Keep interpolation in-domain even in this historical wide-search mode.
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
                (local_gr - np.interp(local_base + d, tw_t, tw_g)) ** 2
            )
            for d in candidates
        ]
        offsets.append(float(candidates[int(np.argmin(costs))]))

    offsets = np.asarray(offsets)
    filter_size = min(smooth, len(offsets))
    if filter_size % 2 == 0:
        filter_size -= 1
    offsets = median_filter(offsets, size=max(filter_size, 1), mode="nearest")
    prediction = base + np.interp(np.arange(n), centers, offsets)
    if not np.isfinite(prediction).all():
        raise ValueError("Legacy GR matching produced non-finite predictions")
    return prediction, idx


def run(data_dir, out):
    test_dir = Path(data_dir) / "test"
    files = sorted(test_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No horizontal-well files found in {test_dir}")
    rows = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        tw_path = file_path.with_name(f"{well_id}__typewell.csv")
        if not tw_path.is_file():
            raise FileNotFoundError(f"Missing paired typewell: {tw_path}")
        df, tw = pd.read_csv(file_path), pd.read_csv(tw_path)
        pred, idx = gr_match_well_legacy(df, tw)
        rows.extend(
            {"id": f"{well_id}_{int(i)}", "tvt": float(p)}
            for i, p in zip(idx, pred)
        )
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"legacy gr_match: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--out", default="submission_gr_legacy.csv")
    args = parser.parse_args()
    run(args.data, args.out)
