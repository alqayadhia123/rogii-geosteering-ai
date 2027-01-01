import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well
from gr_match import gr_match_well


def test_gr_match_returns_finite_post_ps_predictions():
    tw = generate_typewell(seed=100)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=100, with_targets=False
    )
    prediction, indices = gr_match_well(frame, tw)
    assert len(prediction) == len(indices)
    assert len(indices) == 72
    assert np.isfinite(prediction).all()
