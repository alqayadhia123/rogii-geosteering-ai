"""Spatial-blocked comparison of lin_top, raw-slope IDW, and vector gradients."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from generate_vector_gradient_synthetic import generate_vector_gradient_wells
from geosteering.models import predict_spatial_dip, predict_spatial_gradient, predict_well


def run_cv(
    n_wells=16, rows=500, ps_ratio=0.4, seed=2027, k=100,
    n_local=1000, power=2.0, field_mode="nonlinear",
    measurement_noise=0.2, z_undulation=1.0,
):
    wells = generate_vector_gradient_wells(
        n_wells, rows, ps_ratio, seed, field_mode,
        measurement_noise, z_undulation,
    )
    records = []
    blocks = sorted({item["block_id"] for item in wells})
    for block in blocks:
        heldout = [item for item in wells if item["block_id"] == block]
        training = [item for item in wells if item["block_id"] != block]
        if any(item["block_id"] == block for item in training):
            raise RuntimeError("spatial block leakage in fold")
        neighbors = [item["training"] for item in training]
        for item in heldout:
            target = item["horizontal"]
            baseline, baseline_idx = predict_well(target, method="lin_top", k=k)
            raw_slope, raw_idx = predict_spatial_dip(
                target, neighbors, k=k, power=2.0, min_neighbors=3
            )
            vector, vector_idx = predict_spatial_gradient(
                target, neighbors, n_local=n_local, power=power, min_wells=3,
            )
            truth = item["truth"]["true_tvt"].to_numpy(dtype=float)
            if not (
                np.array_equal(baseline_idx, raw_idx)
                and np.array_equal(baseline_idx, vector_idx)
            ):
                raise RuntimeError("prediction row indices do not align")
            if len(truth) != len(baseline_idx):
                raise RuntimeError("held-out truth does not align with predictions")

            records.append({
                "well_id": item["well_id"],
                "block_id": block,
                "n_training_wells": len(training),
                "baseline_rmse": float(np.sqrt(np.mean((baseline - truth) ** 2))),
                "raw_slope_idw_rmse": float(np.sqrt(np.mean((raw_slope - truth) ** 2))),
                "vector_gradient_rmse": float(np.sqrt(np.mean((vector - truth) ** 2))),
            })

    result = pd.DataFrame(records)
    baseline = result["baseline_rmse"].to_numpy(dtype=float)
    raw = result["raw_slope_idw_rmse"].to_numpy(dtype=float)
    vector = result["vector_gradient_rmse"].to_numpy(dtype=float)
    summary = {
        "wells": int(len(result)),
        "spatial_blocks": int(len(blocks)),
        "baseline_macro_rmse": float(np.mean(baseline)),
        "raw_slope_idw_macro_rmse": float(np.mean(raw)),
        "vector_gradient_macro_rmse": float(np.mean(vector)),
        "raw_slope_idw_win_rate": float(np.mean(raw < baseline)),
        "vector_gradient_win_rate": float(np.mean(vector < baseline)),
    }
    return result, summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-wells", type=int, default=16)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--k", type=int, default=100)
    parser.add_argument("--n-local", type=int, default=1000)
    parser.add_argument("--power", type=float, default=2.0)
    parser.add_argument("--field-mode", choices=["linear", "nonlinear"], default="nonlinear")
    parser.add_argument("--measurement-noise", type=float, default=0.2)
    parser.add_argument("--z-undulation", type=float, default=1.0)
    parser.add_argument("--out", default="vector_gradient_results.csv")
    args = parser.parse_args()
    frame, summary = run_cv(
        args.n_wells, args.rows, args.ps_ratio, args.seed, args.k,
        args.n_local, args.power, args.field_mode,
        args.measurement_noise, args.z_undulation,
    )
    frame.to_csv(args.out, index=False)
    print(frame.to_string(index=False))
    print("\nSpatial-block CV summary (synthetic only):")
    for name, value in summary.items():
        print(f"{name}: {value}")
    print(f"Per-well results: {Path(args.out)}")
