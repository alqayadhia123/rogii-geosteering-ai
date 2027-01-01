"""Simple TVT baselines using only test-available well columns.

Methods:
  last_tvt: repeat the last observed TVT_input.
  flat_top: hold inferred TopZ = TVT + Z constant.
  lin_top: fit a line to TopZ over the last K known rows and extrapolate.

Usage:
  python examples/baseline.py --data data/ --method lin_top --out submission.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def predict_well(df, method="flat_top", k=50):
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


def run(data_dir, method, out, k=50):
    test_dir = Path(data_dir) / "test"
    files = sorted(test_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No horizontal-well files found in {test_dir}")
    rows = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        frame = pd.read_csv(file_path)
        pred, indices = predict_well(frame, method=method, k=k)
        rows.extend(
            {"id": f"{well_id}_{int(index)}", "tvt": float(value)}
            for index, value in zip(indices, pred)
        )
    if not rows:
        raise ValueError("No predictions were generated")
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"{method}: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument(
        "--method", default="flat_top",
        choices=["last_tvt", "flat_top", "lin_top"],
    )
    parser.add_argument("--k", type=int, default=50)
    parser.add_argument("--out", default="submission.csv")
    args = parser.parse_args()
    run(args.data, args.method, args.out, args.k)
