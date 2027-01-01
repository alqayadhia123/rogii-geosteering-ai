import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well
from particle_filter import _causal_ma_finite, pf_well


def _case(seed=811):
    tw = generate_typewell(seed=seed)
    hw, truth, _ = generate_horizontal_well(
        tw, n=180, ps_ratio=0.4, seed=seed, with_targets=False
    )
    return hw, tw, truth


@pytest.mark.parametrize("smooth", [False, True])
@pytest.mark.parametrize("pattern", ["scattered", "contiguous", "start", "end"])
def test_missing_gr_patterns_produce_finite_predictions(smooth, pattern):
    hw, tw, _ = _case()
    eval_start = int(hw["TVT_input"].notna().sum())
    eval_idx = np.arange(eval_start, len(hw))
    if pattern == "scattered":
        missing = eval_idx[::7]
    elif pattern == "contiguous":
        missing = eval_idx[15:45]
    elif pattern == "start":
        missing = eval_idx[:18]
    else:
        missing = eval_idx[-18:]
    hw.loc[missing, "GR"] = np.nan

    pred, indices = pf_well(
        hw, tw, smooth=smooth, n_particles=240, n_traj=40, seed=37
    )
    assert np.array_equal(indices, eval_idx)
    assert pred.shape == eval_idx.shape
    assert np.isfinite(pred).all()


@pytest.mark.parametrize("smooth", [False, True])
def test_all_missing_evaluation_gr_uses_motion_model(smooth):
    hw, tw, _ = _case()
    eval_start = int(hw["TVT_input"].notna().sum())
    hw.loc[eval_start:, "GR"] = np.nan
    pred, indices = pf_well(
        hw, tw, smooth=smooth, n_particles=240, n_traj=40, seed=41
    )
    assert len(pred) == len(indices) == len(hw) - eval_start
    assert np.isfinite(pred).all()


def test_missing_visible_calibration_gr_is_rejected():
    hw, tw, _ = _case()
    hw.loc[10, "GR"] = np.nan
    with pytest.raises(ValueError, match="visible pre-PS"):
        pf_well(hw, tw, n_particles=200, n_traj=20)


@pytest.mark.parametrize("bad_value", [np.inf, -np.inf])
def test_infinite_horizontal_gr_is_rejected(bad_value):
    hw, tw, _ = _case()
    eval_start = int(hw["TVT_input"].notna().sum())
    hw.loc[eval_start + 3, "GR"] = bad_value
    with pytest.raises(ValueError, match="Inf"):
        pf_well(hw, tw, n_particles=200, n_traj=20)


def test_causal_smoother_does_not_use_future_observations():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    changed_future = x.copy()
    changed_future[-1] = 5000.0
    a = _causal_ma_finite(x, 3)
    b = _causal_ma_finite(changed_future, 3)
    assert np.array_equal(a[:-1], b[:-1])


def test_causal_smoother_preserves_all_missing_windows():
    result = _causal_ma_finite([np.nan, np.nan, 2.0, np.nan], 2)
    assert np.isnan(result[0])
    assert np.isnan(result[1])
    assert result[2] == pytest.approx(2.0)
    assert np.isnan(result[3])



def test_all_horizontal_gr_nan_is_rejected_by_visible_calibration_gate():
    hw, tw, _ = _case()
    hw["GR"] = np.nan
    with pytest.raises(ValueError, match="visible pre-PS"):
        pf_well(hw, tw, n_particles=200, n_traj=20)


def test_noncontiguous_tvt_input_is_rejected():
    hw, tw, _ = _case()
    hw.loc[20, "TVT_input"] = np.nan
    with pytest.raises(ValueError, match="contiguous known prefix"):
        pf_well(hw, tw, n_particles=200, n_traj=20)


def test_infinite_tvt_input_is_rejected():
    hw, tw, _ = _case()
    hw.loc[20, "TVT_input"] = np.inf
    with pytest.raises(ValueError, match="TVT_input"):
        pf_well(hw, tw, n_particles=200, n_traj=20)


def test_forward_filter_prefix_is_invariant_to_future_gr_changes():
    hw, tw, _ = _case()
    eval_start = int(hw["TVT_input"].notna().sum())
    changed_from = eval_start + 40
    altered = hw.copy()
    altered.loc[changed_from:, "GR"] = altered.loc[changed_from:, "GR"] * 17.0 + 900.0

    params = dict(n_particles=300, bin_size=8, seed=123, n_traj=40)
    pred_a, idx_a = pf_well(hw, tw, smooth=False, **params)
    pred_b, idx_b = pf_well(altered, tw, smooth=False, **params)

    assert np.array_equal(idx_a, idx_b)
    n_unchanged_bins = (changed_from - eval_start) // params["bin_size"]
    n_unchanged_rows = n_unchanged_bins * params["bin_size"]
    assert np.array_equal(pred_a[:n_unchanged_rows], pred_b[:n_unchanged_rows])


def test_missing_evaluation_row_remains_missing_after_causal_smoothing():
    hw, _, _ = _case()
    result = _causal_ma_finite(hw["GR"].to_numpy(dtype=float), 5)
    missing = np.flatnonzero(~np.isfinite(hw["GR"].to_numpy(dtype=float)))
    assert np.isnan(result[missing]).all()
