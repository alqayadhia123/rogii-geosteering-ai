"""Command-line interface for regularized GR-matching TVT prediction.

Usage:
  python examples/gr_match.py --data data/ --out submission_gr.csv
  python examples/gr_match.py --data data/ --params best_params.json
"""
import argparse
import json
from pathlib import Path

import pandas as pd

from geosteering.models.gr_match import (
    ALLOWED_PARAMS, BOUNDS, DEFAULT_PARAMS, gr_match_well, validate_params,
)
from geosteering.models.gr_match import gr_match_well as _gr_match_well


def _validate_effective_params(params):
    validate_params(params)


def load_params(path):
    """Load optional JSON parameters; an absent file selects defaults."""
    if not path:
        return {}
    params_path = Path(path)
    if not params_path.exists():
        print(f"no params file found at {params_path}; using defaults")
        return {}
    with params_path.open("r", encoding="utf-8") as handle:
        params = json.load(handle)
    validate_params(params)
    print(f"loaded params from {params_path}: {params}")
    return params


def run(data_dir, out, params_path="best_params.json"):
    params = {**DEFAULT_PARAMS, **load_params(params_path)}
    _validate_effective_params(params)
    test_dir = Path(data_dir) / "test"
    files = sorted(test_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No horizontal-well files found in {test_dir}")

    rows = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        typewell_path = file_path.with_name(f"{well_id}__typewell.csv")
        if not typewell_path.is_file():
            raise FileNotFoundError(f"Missing paired typewell: {typewell_path}")
        frame, typewell = pd.read_csv(file_path), pd.read_csv(typewell_path)
        prediction, indices = gr_match_well(frame, typewell, **params)
        rows.extend(
            {"id": f"{well_id}_{int(index)}", "tvt": float(value)}
            for index, value in zip(indices, prediction)
        )
    if not rows:
        raise ValueError("No predictions were generated")
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"gr_match: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument("--out", default="submission_gr.csv")
    parser.add_argument(
        "--params", default="best_params.json",
        help="JSON parameters from tune_gr_match.py; defaults are used if absent",
    )
    args = parser.parse_args()
    run(args.data, args.out, args.params)
