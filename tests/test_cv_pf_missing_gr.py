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



def _write_split_pair(root, gap=False):
    input_dir, truth_dir = root / "inputs", root / "truth"
    input_dir.mkdir()
    truth_dir.mkdir()
    tw = generate_typewell(seed=902)
    hw, _, _ = generate_horizontal_well(
        tw, n=180, ps_ratio=0.4, seed=902, with_targets=True
    )
    cut = int(len(hw) * 0.6)
    truth_values = hw["TVT"].to_numpy(dtype=float)
    gr = hw["GR"].to_numpy(dtype=float).copy()
    if gap:
        gr[cut + 5:cut + 25] = np.nan
    model_input = pd.DataFrame({
        "GR": gr,
        "TVT_input": np.where(np.arange(len(hw)) < cut, truth_values, np.nan),
    })
    truth = pd.DataFrame({
        "row": np.arange(cut, len(hw)),
        "true_tvt": truth_values[cut:],
    })
    model_input.to_csv(input_dir / "WELL_B__horizontal_well.csv", index=False)
    tw.to_csv(input_dir / "WELL_B__typewell.csv", index=False)
    truth.to_csv(truth_dir / "WELL_B__truth.csv", index=False)


def test_split_layout_keeps_truth_separate_and_accepts_eval_gr_gaps(tmp_path):
    _write_split_pair(tmp_path, gap=True)
    cases, hashes = load_cases(tmp_path, starts=[0.5], min_eval=20)
    assert len(cases) == 1
    assert list(cases[0]["hw"].columns) == ["TVT_input", "GR"]
    assert "TVT" not in cases[0]["hw"].columns
    assert cases[0]["gr_max_gap_eval"] == 20
    assert cases[0]["n_eval"] == len(cases[0]["y"])
    assert len(hashes) == 3


def test_split_layout_rejects_misaligned_truth_rows(tmp_path):
    _write_split_pair(tmp_path)
    truth_path = tmp_path / "truth" / "WELL_B__truth.csv"
    truth = pd.read_csv(truth_path)
    truth.loc[0, "row"] += 1
    truth.to_csv(truth_path, index=False)
    with pytest.raises(ValueError, match="truth rows"):
        load_cases(tmp_path, starts=[0.5], min_eval=20)


def test_split_layout_rejects_truth_columns_in_predictor_input(tmp_path):
    _write_split_pair(tmp_path)
    input_path = tmp_path / "inputs" / "WELL_B__horizontal_well.csv"
    model_input = pd.read_csv(input_path)
    model_input["true_tvt"] = 0.0
    model_input.to_csv(input_path, index=False)
    with pytest.raises(ValueError, match="truth column"):
        load_cases(tmp_path, starts=[0.5], min_eval=20)
