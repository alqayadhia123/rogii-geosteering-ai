import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well
from geosteering.models.particle_filter import pf_well


def _case(seed=201):
    tw = generate_typewell(seed=seed)
    hw, truth, _ = generate_horizontal_well(
        tw, n=160, ps_ratio=0.4, seed=seed, with_targets=False
    )
    return hw, tw, truth


@pytest.mark.parametrize("smooth", [False, True])
def test_particle_filter_returns_finite_post_ps_predictions(smooth):
    hw, tw, _ = _case()
    pred, indices = pf_well(
        hw, tw, smooth=smooth, n_particles=300, n_traj=40, seed=17
    )
    assert len(pred) == len(indices) == 96
    assert np.array_equal(indices, np.arange(64, 160))
    assert np.isfinite(pred).all()


def test_ffbsi_is_reproducible_with_fixed_seed():
    hw, tw, _ = _case()
    kwargs = dict(smooth=True, n_particles=300, n_traj=40, seed=23)
    pred_a, idx_a = pf_well(hw, tw, **kwargs)
    pred_b, idx_b = pf_well(hw, tw, **kwargs)
    assert np.array_equal(idx_a, idx_b)
    assert np.array_equal(pred_a, pred_b)


def test_filter_and_smoother_share_prediction_contract():
    hw, tw, _ = _case()
    common = dict(n_particles=300, n_traj=40, seed=29)
    filtered, idx_f = pf_well(hw, tw, smooth=False, **common)
    smoothed, idx_s = pf_well(hw, tw, smooth=True, **common)
    assert np.array_equal(idx_f, idx_s)
    assert filtered.shape == smoothed.shape
    assert np.isfinite(filtered).all()
    assert np.isfinite(smoothed).all()


def test_particle_filter_rejects_invalid_parameters():
    hw, tw, _ = _case()
    with pytest.raises(ValueError, match="n_particles must be >= 1"):
        pf_well(hw, tw, n_particles=0)


def test_particle_filter_rejects_non_monotonic_typewell():
    hw, tw, _ = _case()
    bad_tw = tw.copy()
    bad_tw.loc[1, "TVT"] = bad_tw.loc[0, "TVT"]
    with pytest.raises(ValueError, match="strictly increase"):
        pf_well(hw, bad_tw, n_particles=200, n_traj=20)


def test_particle_filter_empty_evaluation_interval():
    hw, tw, _ = _case()
    hw["TVT_input"] = hw["TVT_input"].fillna(12000.0)
    pred, indices = pf_well(hw, tw, n_particles=200, n_traj=20)
    assert pred.size == 0
    assert indices.size == 0



def test_package_exports_particle_filter_api():
    from geosteering import pf_well as package_pf_well
    from geosteering.models import pf_well as models_pf_well

    assert package_pf_well is pf_well
    assert models_pf_well is pf_well
