"""Validate the structure and leakage boundaries of generated synthetic data."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

TARGETS = {"TVT", "ANCC", "ASTNU", "ASTNL", "EGFDU", "EGFDL", "BUDA"}


def check_dataset(data_dir, n_train=3, n_test=2, rows=500, ps_ratio=0.4):
    root = Path(data_dir)
    train_files = sorted((root / "train").glob("*__horizontal_well.csv"))
    test_files = sorted((root / "test").glob("*__horizontal_well.csv"))
    assert len(train_files) == n_train, f"Expected {n_train} train wells, got {len(train_files)}"
    assert len(test_files) == n_test, f"Expected {n_test} test wells, got {len(test_files)}"
    ps_idx = int(rows * ps_ratio)
    expected_ids = set()

    for path in train_files:
        frame = pd.read_csv(path)
        assert len(frame) == rows, f"Unexpected row count: {path}"
        assert TARGETS.issubset(frame.columns), f"Training targets missing: {path}"
        assert np.isfinite(frame[list(TARGETS)].to_numpy(dtype=float)).all()

    for path in test_files:
        well_id = path.name.split("__", 1)[0]
        frame = pd.read_csv(path)
        assert len(frame) == rows, f"Unexpected row count: {path}"
        leaked = TARGETS.intersection(frame.columns)
        assert not leaked, f"Target leakage in {path}: {sorted(leaked)}"
        assert "TVT_input" in frame.columns
        known = frame["TVT_input"].iloc[:ps_idx].to_numpy(dtype=float)
        unknown = frame["TVT_input"].iloc[ps_idx:].to_numpy(dtype=float)
        assert np.isfinite(known).all(), f"Non-finite known TVT_input: {path}"
        assert np.isnan(unknown).all(), f"Post-PS TVT_input must be NaN: {path}"
        typewell_path = path.with_name(f"{well_id}__typewell.csv")
        assert typewell_path.is_file(), f"Missing typewell: {typewell_path}"
        tw = pd.read_csv(typewell_path)
        assert {"TVT", "GR", "Geology"}.issubset(tw.columns)
        assert np.isfinite(tw[["TVT", "GR"]].to_numpy(dtype=float)).all()
        assert np.all(np.diff(tw["TVT"].to_numpy(dtype=float)) > 0)
        expected_ids.update(f"{well_id}_{i}" for i in range(ps_idx, rows))

    for name in ("sample_submission.csv", "test_truth.csv"):
        path = root / name
        assert path.is_file(), f"Missing {path}"
        frame = pd.read_csv(path)
        assert list(frame.columns) == ["id", "tvt"]
        assert frame["id"].notna().all() and frame["id"].is_unique
        assert np.isfinite(pd.to_numeric(frame["tvt"], errors="coerce")).all()
        assert set(frame["id"]) == expected_ids, f"Unexpected IDs in {name}"
        assert len(frame) == n_test * (rows - ps_idx)

    print("Dataset structure and leakage checks passed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data_dir", nargs="?", default="data")
    parser.add_argument("--n-train", type=int, default=3)
    parser.add_argument("--n-test", type=int, default=2)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    args = parser.parse_args()
    if args.n_train < 1 or args.n_test < 1 or args.rows < 2:
        parser.error("n-train/n-test must be >= 1 and rows >= 2")
    if not 0 < args.ps_ratio < 1:
        parser.error("ps-ratio must be between 0 and 1")
    check_dataset(args.data_dir, args.n_train, args.n_test, args.rows, args.ps_ratio)
