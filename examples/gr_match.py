"""GR-matching TVT correction on top of the lin_top baseline.

Uses only test-well GR, MD, Z, TVT_input, and the paired typewell TVT/GR.
It never reads test_truth.csv.

Usage:
  python examples/gr_match.py --data data/ --out submission_gr.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import median_filter, uniform_filter1d

from baseline import predict_well


def gr_match_well(df, tw, win=30, search=40.0, step=0.5, smooth=5):
    if win < 2 or search <= 0 or step <= 0:
        raise ValueError("win >= 2, search > 0, and step > 0 are required")
    if smooth < 1:
        raise ValueError("smooth must be >= 1")
    if not {"TVT", "GR"}.issubset(tw.columns):
        raise ValueError("Typewell must contain TVT and GR")
    tw_t = pd.to_numeric(tw["TVT"], errors="coerce").to_numpy(dtype=float)
    tw_g = pd.to_numeric(tw["GR"], errors="coerce").to_numpy(dtype=float)
    if len(tw_t) < 2 or not np.isfinite(tw_t).all() or not np.isfinite(tw_g).all():
        raise ValueError("Typewell TVT/GR must be finite and contain >= 2 rows")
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
        finite = np.isfinite(local_gr) & np.isfinite(local_base)
        local_base, local_gr = local_base[finite], local_gr[finite]
        if len(local_base) == 0:
            offsets.append(0.0)
            continue

        # Restrict candidate shifts so interpolation never silently extrapolates
        # beyond the available typewell interval.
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
            )
            for delta in candidates
        ]
        offsets.append(float(candidates[int(np.argmin(costs))]))

    offsets = np.asarray(offsets, dtype=float)
    filter_size = min(smooth, len(offsets))
    if filter_size % 2 == 0:
        filter_size = max(1, filter_size - 1)
    offsets = median_filter(offsets, size=filter_size, mode="nearest")
    interpolated_offset = np.interp(np.arange(n), centers, offsets)
    prediction = base + interpolated_offset
    if not np.isfinite(prediction).all():
        raise ValueError("GR matching produced non-finite predictions")
    return prediction, idx


def run(data_dir, out, win=30, search=40.0, step=0.5, smooth=5):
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
        prediction, indices = gr_match_well(
            frame, typewell, win=win, search=search, step=step, smooth=smooth
        )
        rows.extend(
            {"id": f"{well_id}_{int(index)}", "tvt": float(value)}
            for index, value in zip(indices, prediction)
        )
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"gr_match: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--out", default="submission_gr.csv")
    parser.add_argument("--win", type=int, default=30)
    parser.add_argument("--search", type=float, default=40.0)
    parser.add_argument("--step", type=float, default=0.5)
    parser.add_argument("--smooth", type=int, default=5)
    args = parser.parse_args()
    run(args.data, args.out, args.win, args.search, args.step, args.smooth)
