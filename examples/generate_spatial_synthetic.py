"""Generate multi-well synthetic data with a spatially correlated dip field.

Truth is returned separately from predictor inputs. No real or competition
well data is used.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from generate_synthetic_data import generate_typewell


def generate_spatial_wells(
    n_wells=16, rows=500, ps_ratio=0.4, seed=2027,
    field_mode="nonlinear", well_slope_noise=0.0015, undulation_amplitude=2.0,
):
    if n_wells < 3:
        raise ValueError("n_wells must be >= 3")
    if rows < 20:
        raise ValueError("rows must be >= 20")
    if not 0.0 < ps_ratio < 1.0:
        raise ValueError("ps_ratio must be between 0 and 1")
    if field_mode not in {"linear", "nonlinear"}:
        raise ValueError("field_mode must be 'linear' or 'nonlinear'")
    if not np.isfinite(well_slope_noise) or well_slope_noise < 0:
        raise ValueError("well_slope_noise must be finite and >= 0")
    if not np.isfinite(undulation_amplitude) or undulation_amplitude < 0:
        raise ValueError("undulation_amplitude must be finite and >= 0")

    side = int(np.ceil(np.sqrt(n_wells)))
    spacing = 500.0
    origins = [
        (300000.0 + (i % side) * spacing,
         100000.0 + (i // side) * spacing)
        for i in range(n_wells)
    ]
    center_x = float(np.mean([p[0] for p in origins]))
    center_y = float(np.mean([p[1] for p in origins]))
    typewell = generate_typewell(seed=seed)
    tw_t = typewell["TVT"].to_numpy(dtype=float)
    tw_gr = typewell["GR"].to_numpy(dtype=float)
    result = []

    for i, (x0, y0) in enumerate(origins):
        local_rng = np.random.default_rng(seed + 1000 + i)
        t = 2.0 * np.arange(rows, dtype=float)
        md = 10000.0 + t
        x = x0 + t
        y = y0 + 0.15 * t
        # A nonlinear spatial field is the default; linear mode is retained
        # as a controlled diagnostic. Well-level slope noise is configurable.
        if field_mode == "linear":
            regional_slope = (
                0.018
                + 0.000025 * (x0 - center_x)
                - 0.000018 * (y0 - center_y)
            )
        else:
            regional_slope = (
                0.018
                + 0.01 * np.sin((x0 - center_x) / 800.0)
                + 0.008 * np.cos((y0 - center_y) / 600.0)
            )
        well_slope = regional_slope + local_rng.normal(0.0, well_slope_noise)
        z = -9300.0 - 0.004 * t + 1.5 * np.sin(t / 320.0 + i * 0.2)
        topz = (
            2800.0
            + well_slope * t
            + undulation_amplitude * np.sin(t / 260.0 + local_rng.uniform(0, 6.28))
        )
        tvt = topz - z
        if tvt.min() < tw_t.min() or tvt.max() > tw_t.max():
            raise ValueError("generated TVT falls outside the synthetic typewell range")
        gr = np.interp(tvt, tw_t, tw_gr) + local_rng.normal(0.0, 1.5, rows)
        ps = int(rows * ps_ratio)
        if not 0 < ps < rows:
            raise ValueError("PS index must leave known and unknown rows")

        horizontal = pd.DataFrame({
            "MD": md, "X": x, "Y": y, "Z": z, "GR": gr,
            "TVT_input": np.r_[tvt[:ps], np.full(rows - ps, np.nan)],
        })
        training = horizontal.copy()
        training["TVT"] = tvt
        truth = pd.DataFrame({"row": np.arange(ps, rows), "true_tvt": tvt[ps:]})
        result.append({
            "well_id": f"spatial_{i:03d}",
            "horizontal": horizontal,
            "training": training,
            "typewell": typewell.copy(),
            "truth": truth,
            "regional_slope": regional_slope,
            "well_slope": well_slope,
            "field_mode": field_mode,
        })
    return result


def write_dataset(
    out_dir, n_wells=16, rows=500, ps_ratio=0.4, seed=2027,
    field_mode="nonlinear", well_slope_noise=0.0015, undulation_amplitude=2.0,
):
    out = Path(out_dir)
    inputs, train, truth = out / "inputs", out / "train", out / "truth"
    for folder in (inputs, train, truth):
        folder.mkdir(parents=True, exist_ok=True)
    wells = generate_spatial_wells(
        n_wells, rows, ps_ratio, seed, field_mode,
        well_slope_noise, undulation_amplitude,
    )
    for item in wells:
        wid = item["well_id"]
        item["typewell"].to_csv(inputs / f"{wid}__typewell.csv", index=False)
        item["horizontal"].to_csv(inputs / f"{wid}__horizontal_well.csv", index=False)
        item["training"].to_csv(train / f"{wid}__training_with_truth.csv", index=False)
        item["truth"].to_csv(truth / f"{wid}__truth.csv", index=False)
    print(f"Wrote {len(wells)} synthetic spatial wells to {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="data/spatial_synthetic")
    parser.add_argument("--n-wells", type=int, default=16)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--field-mode", choices=["nonlinear", "linear"], default="nonlinear")
    parser.add_argument("--well-slope-noise", type=float, default=0.0015)
    parser.add_argument("--undulation-amplitude", type=float, default=2.0)
    args = parser.parse_args()
    write_dataset(args.out, args.n_wells, args.rows, args.ps_ratio, args.seed,
                  args.field_mode, args.well_slope_noise, args.undulation_amplitude)
