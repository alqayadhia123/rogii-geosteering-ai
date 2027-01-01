"""Generate a fully synthetic dataset for TVT prediction experiments.

No real competition or well data is used.

Usage:
    python examples/generate_synthetic_data.py --out data/
"""
import argparse
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

TW_MIN, TW_MAX = 11900.0, 12600.0
LAYERS = [
    ("EGFDU", 12050, 12150),
    ("EGFDL", 12150, 12230),
    ("ANCC", 12230, 12320),
    ("ASTNU", 12320, 12420),
    ("ASTNL", 12420, 12550),
]
SURFACES = {
    "ANCC": 12230.0, "ASTNU": 12320.0, "ASTNL": 12420.0,
    "EGFDU": 12050.0, "EGFDL": 12150.0, "BUDA": 12550.0,
}


def generate_typewell(seed=0):
    rng = np.random.default_rng(seed)
    tvt = np.arange(TW_MIN, TW_MAX, 1.0)
    gr = (
        70.0 + 25.0 * np.sin(tvt / 40.0)
        + 15.0 * np.sin(tvt / 13.0)
        + 8.0 * np.sin(tvt / 7.0)
        + rng.normal(0, 3.0, len(tvt))
    )
    geology = np.full(len(tvt), "EGFD", dtype=object)
    for name, lo, hi in LAYERS:
        geology[(tvt >= lo) & (tvt < hi)] = name
    return pd.DataFrame({"TVT": tvt, "GR": gr, "Geology": geology})


def generate_horizontal_well(tw, n=500, ps_ratio=0.4, seed=0, with_targets=True):
    if n < 2:
        raise ValueError("n must be >= 2")
    if not 0.0 < ps_ratio < 1.0:
        raise ValueError("ps_ratio must be between 0 and 1")
    required = {"TVT", "GR"}
    if not required.issubset(tw.columns):
        raise ValueError(f"Typewell must contain {sorted(required)}")
    tw_t = tw["TVT"].to_numpy(dtype=float)
    tw_g = tw["GR"].to_numpy(dtype=float)
    if not np.isfinite(tw_t).all() or not np.isfinite(tw_g).all():
        raise ValueError("Typewell TVT/GR must be finite")
    if len(tw_t) < 2 or not np.all(np.diff(tw_t) > 0):
        raise ValueError("Typewell TVT must be strictly increasing")

    rng = np.random.default_rng(seed + 42)
    md = 10000.0 + 2.0 * np.arange(n)
    t = md - md[0]
    x = 300000.0 + t
    y = 100000.0 + 0.2 * t
    dip = rng.uniform(-0.05, 0.05)
    z = -9300.0 - 0.005 * t + 2.0 * np.sin(t / 300.0)
    topz = 2800.0 + dip * t + 6.0 * np.sin(t / 250.0 + rng.uniform(0, 6.28))
    tvt = topz - z
    if tvt.min() < tw_t.min() or tvt.max() > tw_t.max():
        raise ValueError("Synthetic TVT is outside the Typewell range")
    gr = np.interp(tvt, tw_t, tw_g) + rng.normal(0, 2.0, n)

    ps_idx = int(n * ps_ratio)
    if not 0 < ps_idx < n:
        raise ValueError("PS index must leave known and unknown rows")
    tvt_input = tvt.copy()
    tvt_input[ps_idx:] = np.nan

    df = pd.DataFrame({"MD": md, "X": x, "Y": y, "Z": z})
    if with_targets:
        for key, value in SURFACES.items():
            df[key] = topz - value
        df["TVT"] = tvt
    df["GR"] = gr
    df["TVT_input"] = tvt_input
    return df, tvt, ps_idx


def _clean(out):
    # The output directory is dedicated to generated data. Only known generated
    # paths are removed; unrelated files in the directory are preserved.
    for sub in ("train", "test"):
        shutil.rmtree(out / sub, ignore_errors=True)
    for name in ("sample_submission.csv", "test_truth.csv"):
        (out / name).unlink(missing_ok=True)


def generate_dataset(out_dir, n_train=3, n_test=2, rows=500, ps_ratio=0.4):
    if n_train < 1 or n_test < 1:
        raise ValueError("n_train and n_test must be >= 1")
    if rows < 2:
        raise ValueError("rows must be >= 2")
    if not 0.0 < ps_ratio < 1.0:
        raise ValueError("ps_ratio must be between 0 and 1")

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    _clean(out)
    (out / "train").mkdir(parents=True, exist_ok=True)
    (out / "test").mkdir(parents=True, exist_ok=True)
    submission, truth = [], []

    for i in range(n_train):
        well_id = f"train{i + 1:04d}"
        typewell = generate_typewell(seed=i)
        horizontal, _, _ = generate_horizontal_well(
            typewell, rows, ps_ratio, seed=i, with_targets=True
        )
        typewell.to_csv(out / "train" / f"{well_id}__typewell.csv", index=False)
        horizontal.to_csv(
            out / "train" / f"{well_id}__horizontal_well.csv", index=False
        )

    for i in range(n_test):
        well_id = f"test{i + 1:04d}"
        typewell = generate_typewell(seed=i + 100)
        horizontal, tvt, ps_idx = generate_horizontal_well(
            typewell, rows, ps_ratio, seed=i + 100, with_targets=False
        )
        typewell.to_csv(out / "test" / f"{well_id}__typewell.csv", index=False)
        horizontal.to_csv(
            out / "test" / f"{well_id}__horizontal_well.csv", index=False
        )
        for row_idx in range(ps_idx, rows):
            row_id = f"{well_id}_{row_idx}"
            submission.append({"id": row_id, "tvt": 0.0})
            truth.append({"id": row_id, "tvt": float(tvt[row_idx])})

    pd.DataFrame(submission, columns=["id", "tvt"]).to_csv(
        out / "sample_submission.csv", index=False
    )
    pd.DataFrame(truth, columns=["id", "tvt"]).to_csv(
        out / "test_truth.csv", index=False
    )
    print(
        f"Generated {n_train} train, {n_test} test wells, {rows} rows each; "
        f"{len(submission)} post-PS rows."
    )
    print(f"Output directory: {out.resolve()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data")
    parser.add_argument("--n-train", type=int, default=3)
    parser.add_argument("--n-test", type=int, default=2)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    args = parser.parse_args()
    generate_dataset(args.out, args.n_train, args.n_test, args.rows, args.ps_ratio)
