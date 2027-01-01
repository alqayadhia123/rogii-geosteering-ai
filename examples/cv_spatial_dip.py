"""Leave-one-well-out comparison of lin_top and spatial dip transfer.

All spatial neighbors come from the training folds. Held-out TVT truth is
read only after predictions have been generated and is never passed to either
predictor.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from generate_spatial_synthetic import generate_spatial_wells

from geosteering.models import predict_spatial_dip, predict_well


def run_cv(
    n_wells=16, rows=500, ps_ratio=0.4, seed=2027, k=100,
    field_mode="nonlinear", well_slope_noise=0.0015, undulation_amplitude=2.0,
):
    wells = generate_spatial_wells(
        n_wells, rows, ps_ratio, seed, field_mode,
        well_slope_noise, undulation_amplitude,
    )
    records = []
    for heldout_index, heldout in enumerate(wells):
        neighbors = [
            item["training"]
            for index, item in enumerate(wells)
            if index != heldout_index
        ]
        target = heldout["horizontal"]
        # Use the same trailing-window length for both estimators.
        baseline, baseline_idx = predict_well(target, method="lin_top", k=k)
        spatial, spatial_idx = predict_spatial_dip(
            target, neighbors, k=k, power=2.0, min_neighbors=3
        )
        # Read held-out truth only after both models have produced predictions.
        truth = heldout["truth"]["true_tvt"].to_numpy(dtype=float)
        if not np.array_equal(baseline_idx, spatial_idx):
            raise RuntimeError("model prediction row indices do not align")
        if len(truth) != len(baseline_idx):
            raise RuntimeError("truth rows do not align with prediction interval")

        records.append({
            "well_id": heldout["well_id"],
            "n_neighbors": len(neighbors),
            "baseline_rmse": float(np.sqrt(np.mean((baseline - truth) ** 2))),
            "spatial_rmse": float(np.sqrt(np.mean((spatial - truth) ** 2))),
        })
    result = pd.DataFrame(records)
    summary = {
        "wells": int(len(result)),
        "baseline_macro_rmse": float(result["baseline_rmse"].mean()),
        "spatial_macro_rmse": float(result["spatial_rmse"].mean()),
        "spatial_win_rate": float((result["spatial_rmse"] < result["baseline_rmse"]).mean()),
    }
    return result, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-wells", type=int, default=16)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--k", type=int, default=100)
    parser.add_argument("--field-mode", choices=["nonlinear", "linear"], default="nonlinear")
    parser.add_argument("--well-slope-noise", type=float, default=0.0015)
    parser.add_argument("--undulation-amplitude", type=float, default=2.0)
    parser.add_argument("--out", default="spatial_cv_results.csv")
    args = parser.parse_args()
    frame, summary = run_cv(
        args.n_wells, args.rows, args.ps_ratio, args.seed, args.k,
        args.field_mode, args.well_slope_noise, args.undulation_amplitude,
    )
    frame.to_csv(args.out, index=False)
    print(frame.to_string(index=False))
    print("\nLOOW summary (synthetic only):")
    for name, value in summary.items():
        print(f"{name}: {value}")
    print(f"Per-well results: {Path(args.out)}")
