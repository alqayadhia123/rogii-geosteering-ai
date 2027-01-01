"""Tests for train-only GR-matching hyperparameter tuning."""
import sys
from pathlib import Path

import numpy as np
import pytest

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
sys.path.insert(0, str(EXAMPLES))

from generate_synthetic_data import generate_horizontal_well, generate_typewell
from geosteering.models.gr_match import DEFAULT_PARAMS, validate_params
from tune_gr_match import choose_regularized, load_train, make_folds, score, valid_candidates


def _well(seed):
    typewell = generate_typewell(seed=seed)
    frame, _, _ = generate_horizontal_well(
        typewell, n=120, ps_ratio=0.4, seed=seed, with_targets=True
    )
    return (f"well-{seed}", frame, typewell)


def test_parameter_validation_enforces_bounds_types_and_cross_constraints():
    assert validate_params({"win": 60, "smooth": 5}) == {"win": 60, "smooth": 5}
    for params in (
        {"win": 151}, {"search": 26.0}, {"smooth": 4},
        {"win": 30, "smooth": 7}, {"win": 60.5},
        {"step": float("nan")}, {"unexpected": 1},
    ):
        with pytest.raises(ValueError):
            validate_params(params)


def test_candidates_all_satisfy_production_validation():
    candidates = list(valid_candidates())
    assert candidates
    for params in candidates:
        validate_params(params)


def test_make_folds_partitions_complete_wells_without_overlap():
    wells = [_well(seed) for seed in range(5)]
    folds = make_folds(wells, 3)
    flattened = [well[0] for fold in folds for well in fold]
    assert sorted(flattened) == sorted(well[0] for well in wells)
    assert len(flattened) == len(set(flattened))


def test_make_folds_rejects_invalid_fold_counts():
    with pytest.raises(ValueError):
        make_folds([_well(1)], 1)
    with pytest.raises(ValueError):
        make_folds([_well(1)], 2)


def test_training_score_uses_hidden_post_ps_target_rows():
    well = _well(20)
    assert np.isfinite(score([well], DEFAULT_PARAMS))


def test_load_train_reads_training_directory_only(tmp_path):
    train_dir = tmp_path / "train"
    train_dir.mkdir()
    tw = generate_typewell(seed=30)
    frame, _, _ = generate_horizontal_well(
        tw, n=120, ps_ratio=0.4, seed=30, with_targets=True
    )
    tw.to_csv(train_dir / "train0001__typewell.csv", index=False)
    frame.to_csv(train_dir / "train0001__horizontal_well.csv", index=False)
    # Deliberately no test directory: successful loading proves it is not required.
    wells = load_train(tmp_path)
    assert len(wells) == 1
    assert wells[0][0] == "train0001"


def test_choose_regularized_prefers_larger_penalty_within_tolerance():
    ranked = [
        {"mean_cv_rmse": 1.00, "params": {**DEFAULT_PARAMS, "lam": 0.05}},
        {"mean_cv_rmse": 1.04, "params": {**DEFAULT_PARAMS, "lam": 0.2}},
        {"mean_cv_rmse": 1.08, "params": {**DEFAULT_PARAMS, "lam": 0.5}},
    ]
    chosen = choose_regularized(ranked, tolerance=0.05)
    assert chosen["params"]["lam"] == 0.2
