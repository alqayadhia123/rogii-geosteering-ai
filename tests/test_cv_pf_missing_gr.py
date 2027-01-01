import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from generate_synthetic_data import generate_typewell, generate_horizontal_well
from cv_pf import load_cases


def _write_pair(root, gap=None, visible_gap=False, infinite=False):
    tw = generate_typewell(seed=901)
    hw, _, _ = generate_horizontal_well(
        tw, n=180, ps_ratio=0.4, seed=901, with_targets=True
    )
    cut = int(len(hw) * 0.6)
    if visible_gap:
        hw.loc[10, "GR"] = np.nan
    elif infinite:
        hw.loc[cut + 2, "GR"] = np.inf
    elif gap == "eval":
        hw.iloc[cut + 5:cut + 25, hw.columns.get_loc("GR")] = np.nan
    hw.to_csv(root / "WELL_A__horizontal_well.csv", index=False)
    tw.to_csv(root / "WELL_A__typewell.csv", index=False)


def test_load_cases_accepts_nan_only_in_evaluation_interval(tmp_path):
    _write_pair(tmp_path, gap="eval")
    cases, hashes = load_cases(tmp_path, starts=[0.6], min_eval=20)
    assert len(cases) == 1
    assert cases[0]["gr_miss_eval"] > 0
    assert cases[0]["gr_max_gap_eval"] == 20
    assert len(hashes) == 2


def test_load_cases_rejects_missing_visible_calibration_gr(tmp_path):
    _write_pair(tmp_path, visible_gap=True)
    with pytest.raises(ValueError, match="visible pre-PS GR"):
        load_cases(tmp_path, starts=[0.6], min_eval=20)


def test_load_cases_rejects_infinite_gr(tmp_path):
    _write_pair(tmp_path, infinite=True)
    with pytest.raises(ValueError, match="Inf"):
        load_cases(tmp_path, starts=[0.6], min_eval=20)
