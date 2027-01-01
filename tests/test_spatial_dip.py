import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_spatial_synthetic import generate_spatial_wells
from geosteering.models.spatial_dip import predict_spatial_dip


def _well(x, y, slope, rows=80, ps=32):
    md = 10000.0 + np.arange(rows) * 2.0
    z = -9300.0 - 0.004 * (md - md[0])
    topz = 2800.0 + slope * (md - md[0])
    tvt = topz - z
    return pd.DataFrame({
        "MD": md, "X": x + (md - md[0]), "Y": y,
        "Z": z, "TVT": tvt,
        "TVT_input": np.r_[tvt[:ps], np.full(rows - ps, np.nan)],
    })


def test_spatial_dip_transfers_neighbor_slope_without_target_truth():
    target = _well(0.0, 0.0, 0.02)
    target_input = target.drop(columns=["TVT"]).copy()
    neighbors = [_well(100.0, 0.0, 0.02), _well(1000.0, 0.0, 0.02)]
    pred, idx = predict_spatial_dip(target_input, neighbors, k=30)
    expected, expected_idx = target["TVT"].to_numpy()[32:], np.arange(32, 80)
    assert np.array_equal(idx, expected_idx)
    assert np.allclose(pred, expected, atol=1e-8)


def test_spatial_dip_rejects_non_contiguous_prefix():
    target = _well(0.0, 0.0, 0.02).drop(columns=["TVT"])
    target.loc[10, "TVT_input"] = np.nan
    with pytest.raises(ValueError, match="contiguous"):
        predict_spatial_dip(target, [_well(10.0, 0.0, 0.02)])


def test_spatial_generator_has_shared_spatial_field_and_separate_truth():
    wells = generate_spatial_wells(n_wells=9, rows=100, seed=5)
    slopes = np.array([w["regional_slope"] for w in wells])
    assert len(wells) == 9
    assert np.ptp(slopes) > 0
    for well in wells:
        hw = well["horizontal"]
        assert "TVT" not in hw.columns
        assert hw["TVT_input"].notna().sum() == 40
        assert set(well["truth"].columns) == {"row", "true_tvt"}
        assert np.isfinite(well["truth"]["true_tvt"]).all()


def test_spatial_leave_one_well_out_runner_returns_finite_metrics():
    from cv_spatial_dip import run_cv

    per_well, summary = run_cv(n_wells=6, rows=100, ps_ratio=0.4, seed=19, k=20)
    assert len(per_well) == 6
    assert np.isfinite(per_well[["baseline_rmse", "spatial_rmse"]].to_numpy()).all()
    assert summary["wells"] == 6
    assert 0.0 <= summary["spatial_win_rate"] <= 1.0


def test_nonlinear_spatial_field_and_zero_noise_control():
    wells = generate_spatial_wells(
        n_wells=9, rows=100, seed=23, field_mode="nonlinear",
        well_slope_noise=0.0, undulation_amplitude=0.0,
    )
    regional = np.array([well["regional_slope"] for well in wells])
    realized = np.array([well["well_slope"] for well in wells])
    assert np.ptp(regional) > 0.0
    assert np.allclose(realized, regional, atol=0.0, rtol=0.0)
    assert all(well["field_mode"] == "nonlinear" for well in wells)


def test_spatial_dip_enforces_minimum_neighbor_count():
    target = _well(0.0, 0.0, 0.02).drop(columns=["TVT"])
    neighbors = [_well(100.0, 0.0, 0.02), _well(200.0, 0.0, 0.02)]
    with pytest.raises(ValueError, match="at least 3"):
        predict_spatial_dip(target, neighbors, k=20, min_neighbors=3)


def test_leave_one_well_out_uses_requested_equal_window_length():
    from cv_spatial_dip import run_cv

    per_well, summary = run_cv(
        n_wells=6, rows=100, ps_ratio=0.4, seed=29, k=20,
        field_mode="nonlinear", well_slope_noise=0.0,
        undulation_amplitude=0.0,
    )
    assert len(per_well) == 6
    assert summary["wells"] == 6
    assert np.isfinite(per_well[["baseline_rmse", "spatial_rmse"]].to_numpy()).all()
    # In a noise-free, un-oscillating field, the per-well linear baseline is
    # exact; spatial interpolation must not be credited with denoising gains.
    assert summary["baseline_macro_rmse"] < 1e-8
    assert summary["spatial_macro_rmse"] > summary["baseline_macro_rmse"]
    assert summary["spatial_win_rate"] <= (1.0 / 6.0)
