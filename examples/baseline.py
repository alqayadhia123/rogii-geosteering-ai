"""Command-line runner for the reusable TVT baseline models.

Usage:
  python examples/baseline.py --data data/ --method lin_top --out submission.csv
"""
import argparse
from pathlib import Path

import pandas as pd

from geosteering.models.baseline import predict_well


def run(data_dir, method, out, k=50):
    test_dir = Path(data_dir) / "test"
    files = sorted(test_dir.glob("*__horizontal_well.csv"))
    if not files:
        raise FileNotFoundError(f"No horizontal-well files found in {test_dir}")
    rows = []
    for file_path in files:
        well_id = file_path.name.split("__", 1)[0]
        frame = pd.read_csv(file_path)
        pred, indices = predict_well(frame, method=method, k=k)
        rows.extend(
            {"id": f"{well_id}_{int(index)}", "tvt": float(value)}
            for index, value in zip(indices, pred)
        )
    if not rows:
        raise ValueError("No predictions were generated")
    output = Path(out)
    output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=["id", "tvt"]).to_csv(output, index=False)
    print(f"{method}: wrote {len(rows)} predictions to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data")
    parser.add_argument(
        "--method", default="flat_top",
        choices=["last_tvt", "flat_top", "lin_top"],
    )
    parser.add_argument("--k", type=int, default=50)
    parser.add_argument("--out", default="submission.csv")
    args = parser.parse_args()
    run(args.data, args.method, args.out, args.k)
