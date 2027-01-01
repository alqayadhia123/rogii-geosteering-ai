"""Evaluate a prediction CSV against local synthetic truth.

The predictor must not read test_truth.csv. This script is a separate,
post-prediction scoring utility.

Usage:
  python examples/evaluate.py --pred submission.csv --truth data/test_truth.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def load_scoring_frame(path, label):
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"{label} file not found: {path}")
    frame = pd.read_csv(path)
    required = {"id", "tvt"}
    if not required.issubset(frame.columns):
        raise ValueError(f"{label} must contain columns {sorted(required)}")
    if frame["id"].isna().any() or frame["id"].duplicated().any():
        raise ValueError(f"{label} IDs must be non-null and unique")
    values = pd.to_numeric(frame["tvt"], errors="coerce").to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{label} TVT values must be finite numeric values")
    result = frame[["id"]].copy()
    result["tvt"] = values
    return result


def evaluate(pred_path, truth_path):
    pred = load_scoring_frame(pred_path, "Prediction")
    truth = load_scoring_frame(truth_path, "Truth")
    merged = truth.merge(
        pred, on="id", how="left", suffixes=("_truth", "_pred"),
        validate="one_to_one", indicator=True,
    )
    missing = merged["_merge"] != "both"
    if missing.any():
        raise ValueError(f"Missing predictions for {int(missing.sum())} truth IDs")
    extras = len(pred) - len(truth)
    error = merged["tvt_pred"].to_numpy() - merged["tvt_truth"].to_numpy()
    rmse = float(np.sqrt(np.mean(np.square(error))))
    merged["well_id"] = merged["id"].str.rsplit("_", n=1).str[0]
    per_well = {}
    for well_id, group in merged.groupby("well_id", sort=True):
        e = group["tvt_pred"].to_numpy() - group["tvt_truth"].to_numpy()
        per_well[well_id] = float(np.sqrt(np.mean(np.square(e))))
    return {"rmse": rmse, "per_well_rmse": per_well, "extra_predictions": extras}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--pred", required=True)
    parser.add_argument("--truth", default="data/test_truth.csv")
    args = parser.parse_args()
    result = evaluate(args.pred, args.truth)
    print(f"Overall RMSE: {result['rmse']:.6f}")
    for well_id, value in result["per_well_rmse"].items():
        print(f"{well_id}: RMSE={value:.6f}")
    if result["extra_predictions"]:
        print(f"Warning: {result['extra_predictions']} extra prediction IDs")


if __name__ == "__main__":
    main()
