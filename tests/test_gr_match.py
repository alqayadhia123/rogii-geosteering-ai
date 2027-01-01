import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well
from geosteering.models.gr_match import gr_match_well


def test_gr_match_returns_finite_post_ps_predictions():
    tw = generate_typewell(seed=100)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=100, with_targets=False
    )
    prediction, indices = gr_match_well(frame, tw)
    assert len(prediction) == len(indices)
    assert len(indices) == 72
    assert np.isfinite(prediction).all()


def test_gr_match_rejects_invalid_parameters():
    tw = generate_typewell(seed=101)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=101, with_targets=False
    )
    import pytest
    with pytest.raises(ValueError, match="win must be"):
        gr_match_well(frame, tw, win=1)


def test_gr_match_rejects_non_monotonic_typewell():
    tw = generate_typewell(seed=102)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=102, with_targets=False
    )
    tw = tw.copy()
    tw.loc[1, "TVT"] = tw.loc[0, "TVT"]
    import pytest
    with pytest.raises(ValueError, match="strictly increasing"):
        gr_match_well(frame, tw)


def test_gr_match_rejects_non_finite_prediction_interval_gr():
    tw = generate_typewell(seed=103)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=103, with_targets=False
    )
    prediction_start = frame["TVT_input"].last_valid_index() + 1
    frame.loc[prediction_start, "GR"] = np.nan
    import pytest
    with pytest.raises(ValueError, match="GR must be finite"):
        gr_match_well(frame, tw)



def test_package_exports_gr_matching_api():
    from geosteering import gr_match_well as package_gr_match
    from geosteering.models import gr_match_well as models_gr_match

    assert package_gr_match is gr_match_well
    assert models_gr_match is gr_match_well
