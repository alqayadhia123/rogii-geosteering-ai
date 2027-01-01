"""Tune GR-matching hyperparameters using TRAIN wells only.

Each fold holds out complete wells. The test directory and test_truth.csv are
never opened by this tuner. Freeze the resulting JSON before one final holdout
evaluation; do not tune repeatedly against that holdout.

Usage:
  python examples/tune_gr_match.py --data data/ --out best_params.json --folds 3
"""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd

from geosteering.models.gr_match import DEFAULT_PARAMS, gr_match_well, validate_params


GRID = {
    "win": [30, 60, 90, 120],
    "search": [8.0, 12.0, 20.0],
    "lam": [0.02, 0.05, 0.2, 0.5],
    "smooth": [3, 5, 7],
}
TOL = 0.05


def valid_candidates():
    """Yield only candidates satisfying the production model's constraints."""
    for values in itertools.product(*GRID.values()):
        params = dict(zip(GRID, values))
        try:
            validate_params(params)
        except ValueError:
            continue
        yield {**DEFAULT_PARAMS, **params}


def load_train(data_dir):
    """Load paired training wells; never inspect test files or test truth."""
    train_dir = Path(data_dir) / "train"
    files = sorted(train_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No training horizontal-well files found in {train_dir}")
    wells = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        typewell_path = file_path.with_name(f"{well_id}__typewell.csv")
        if not typewell_path.is_file():
            raise FileNotFoundError(f"Missing paired typewell: {typewell_path}")
        frame = pd.read_csv(file_path)
        typewell = pd.read_csv(typewell_path)
        required = {"TVT", "TVT_input", "GR"}
        missing = required.difference(frame.columns)
        if missing:
            raise ValueError(f"{file_path.name} missing training columns: {sorted(missing)}")
        target = pd.to_numeric(frame["TVT"], errors="coerce").to_numpy(dtype=float)
        if not np.isfinite(target).all():
            raise ValueError(f"{file_path.name} has non-finite TVT training targets")
        wells.append((well_id, frame, typewell))
    return wells


def score(wells, params):
    """Compute row-weighted RMSE across the supplied held-out wells."""
    squared_errors = []
    for well_id, frame, typewell in wells:
        prediction, indices = gr_match_well(frame, typewell, **params)
        truth = pd.to_numeric(frame["TVT"], errors="coerce").to_numpy(dtype=float)[indices]
        if len(prediction) == 0 or not np.isfinite(truth).all():
            raise ValueError(f"{well_id}: prediction interval has empty/non-finite TVT truth")
        if len(prediction) != len(truth):
            raise ValueError(f"{well_id}: prediction/truth length mismatch")
        squared_errors.append((prediction - truth) ** 2)
    if not squared_errors:
        raise ValueError("Cannot score an empty fold")
    return float(np.sqrt(np.concatenate(squared_errors).mean()))


def make_folds(wells, k):
    """Deterministic K-fold partitioning with wells, never rows, as groups."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 2:
        raise ValueError("fold count must be an integer >= 2")
    if len(wells) < k:
        raise ValueError(f"need >= {k} train wells, found {len(wells)}")
    indices = np.array_split(np.random.default_rng(42).permutation(len(wells)), k)
    return [[wells[int(i)] for i in fold] for fold in indices]


def tune(wells, k=3):
    """Return candidates ranked by mean fold RMSE, plus fold-level scores."""
    folds = make_folds(wells, k)
    results = []
    for params in valid_candidates():
        fold_scores = [score(fold, params) for fold in folds]
        results.append({
            "mean_cv_rmse": float(np.mean(fold_scores)),
            "fold_rmse": fold_scores,
            "params": params,
        })
    if not results:
        raise RuntimeError("No valid hyperparameter candidates")
    return sorted(results, key=lambda result: result["mean_cv_rmse"])


def choose_regularized(ranked, tolerance=TOL):
    """Choose strongest regularization within tolerance of the best CV score."""
    if not ranked:
        raise ValueError("ranked results cannot be empty")
    best = ranked[0]["mean_cv_rmse"]
    eligible = [
        result for result in ranked
        if result["mean_cv_rmse"] <= best * (1.0 + tolerance)
    ]
    return max(
        eligible,
        key=lambda result: (
            result["params"]["lam"],
            result["params"]["smooth"],
            -result["params"]["search"],
        ),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--out", default="best_params.json")
    parser.add_argument("--folds", type=int, default=3)
    args = parser.parse_args()

    wells = load_train(args.data)
    folds = make_folds(wells, args.folds)
    ranked = tune(wells, args.folds)
    for result in ranked[:5]:
        print(
            f"mean CV RMSE {result['mean_cv_rmse']:.3f} "
            f"folds={np.round(result['fold_rmse'], 3).tolist()} "
            f"params={result['params']}"
        )

    chosen = choose_regularized(ranked)
    params = {key: value for key, value in chosen["params"].items()
              if value != DEFAULT_PARAMS[key]}
    validate_params(params)
    output = Path(args.out)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as handle:
        json.dump(params, handle, indent=2, sort_keys=True)
        handle.write("\n")

    print(f"train wells: {len(wells)}; folds: {len(folds)}")
    print(f"chosen params (within {TOL:.0%} of best): {params or '{} (defaults)'}")
    print(f"selected mean CV RMSE: {chosen['mean_cv_rmse']:.6f}")
    print(f"saved parameters to {output}")


if __name__ == "__main__":
    main()
