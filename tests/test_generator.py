import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well


def test_generator_hides_test_targets():
    tw = generate_typewell(seed=10)
    frame, truth, ps = generate_horizontal_well(
        tw, n=100, ps_ratio=0.4, seed=10, with_targets=False
    )
    assert "TVT" not in frame.columns
    assert "ANCC" not in frame.columns
    assert frame["TVT_input"].iloc[:ps].notna().all()
    assert frame["TVT_input"].iloc[ps:].isna().all()
    assert np.isfinite(truth).all()


def test_generator_rejects_invalid_typewell_range():
    tw = generate_typewell(seed=1)
    tw["TVT"] = tw["TVT"] + 10000
    with pytest.raises(ValueError, match="outside"):
        generate_horizontal_well(tw, n=100, ps_ratio=0.4, seed=1)
