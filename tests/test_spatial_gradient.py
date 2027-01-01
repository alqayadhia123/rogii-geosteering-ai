import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_vector_gradient_synthetic import generate_vector_gradient_wells
from geosteering.models.spatial_gradient import predict_spatial_gradient


def test_vector_gradient_recovers_linear_surface_with_multiple_azimuths():
    wells = generate_vector_gradient_wells(
        n_wells=16, rows=100, seed=31, field_mode="linear",
        measurement_noise=0.0, z_undulation=0.0,
    )
    target = wells[0]["horizontal"]
    neighbors = [item["training"] for item in wells[1:]]
    prediction, indices = predict_spatial_gradient(
        target, neighbors, n_local=200, power=2.0, min_wells=3,
    )
    truth = wells[0]["truth"]["true_tvt"].to_numpy(dtype=float)
    assert np.array_equal(indices, np.arange(40, 100))
    assert np.allclose(prediction, truth, atol=1e-7, rtol=0.0)


def test_vector_gradient_rejects_target_truth_column():
    wells = generate_vector_gradient_wells(n_wells=16, rows=80, seed=7)
    target = wells[0]["horizontal"].copy()
    target["TVT"] = 0.0
    neighbors = [item["training"] for item in wells[1:]]
    with pytest.raises(ValueError, match="must not contain TVT"):
        predict_spatial_gradient(target, neighbors, n_local=100)


def test_vector_gradient_rejects_non_contiguous_prefix():
    wells = generate_vector_gradient_wells(n_wells=16, rows=80, seed=8)
    target = wells[0]["horizontal"].copy()
    target.loc[10, "TVT_input"] = np.nan
    neighbors = [item["training"] for item in wells[1:]]
    with pytest.raises(ValueError, match="contiguous"):
        predict_spatial_gradient(target, neighbors, n_local=100)


def test_vector_gradient_rejects_rank_deficient_neighbor_geometry():
    rows = 40
    md = 10000.0 + 2.0 * np.arange(rows)
    z = np.full(rows, -9300.0)
    topz = 2800.0 + 0.01 * (md - md[0])
    tvt = topz - z
    target = pd.DataFrame({
        "MD": md, "X": md - md[0], "Y": np.zeros(rows), "Z": z,
        "TVT_input": np.r_[tvt[:16], np.full(rows - 16, np.nan)],
    })
    neighbors = []
    for offset in (100.0, 200.0, 300.0):
        neighbors.append(pd.DataFrame({
            "MD": md, "X": md - md[0] + offset, "Y": np.zeros(rows),
            "Z": z, "TVT": tvt,
        }))
    with pytest.raises(ValueError, match="rank-deficient"):
        predict_spatial_gradient(target, neighbors, n_local=100)


def test_spatial_block_cv_compares_all_three_methods_without_leakage():
    from cv_vector_gradient import run_cv

    per_well, summary = run_cv(
        n_wells=16, rows=100, ps_ratio=0.4, seed=19, k=20,
        n_local=200, measurement_noise=0.1, z_undulation=0.0,
    )
    assert len(per_well) == 16
    assert per_well["block_id"].nunique() == 4
    assert (per_well["n_training_wells"] == 12).all()
    assert np.isfinite(per_well[[
        "baseline_rmse", "raw_slope_idw_rmse", "vector_gradient_rmse"
    ]].to_numpy()).all()
    assert summary["wells"] == 16
    assert summary["spatial_blocks"] == 4
    assert 0.0 <= summary["vector_gradient_win_rate"] <= 1.0
