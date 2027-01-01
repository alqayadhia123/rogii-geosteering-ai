"""Generate wells sampling one shared 2-D synthetic TopZ surface.

Well azimuths vary so a local (gx, gy) field is identifiable from multiple
training trajectories. Test post-PS truth is stored separately from inputs.
No real or competition data is used.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def generate_vector_gradient_wells(
    n_wells=16, rows=500, ps_ratio=0.4, seed=2027,
    field_mode="nonlinear", measurement_noise=0.2, z_undulation=1.0,
):
    if n_wells < 4:
        raise ValueError("n_wells must be >= 4")
    side = int(round(np.sqrt(n_wells)))
    if side * side != n_wells or side % 2:
        raise ValueError("n_wells must be a square with an even side for 2x2 spatial blocks")
    if rows < 20:
        raise ValueError("rows must be >= 20")
    if not 0.0 < ps_ratio < 1.0:
        raise ValueError("ps_ratio must be between 0 and 1")
    if field_mode not in {"linear", "nonlinear"}:
        raise ValueError("field_mode must be 'linear' or 'nonlinear'")
    if not np.isfinite(measurement_noise) or measurement_noise < 0:
        raise ValueError("measurement_noise must be finite and >= 0")
    if not np.isfinite(z_undulation) or z_undulation < 0:
        raise ValueError("z_undulation must be finite and >= 0")

    rng = np.random.default_rng(seed)
    origins = [
        (300000.0 + col * 500.0 + rng.normal(0.0, 40.0),
         100000.0 + row * 500.0 + rng.normal(0.0, 40.0))
        for row in range(side) for col in range(side)
    ]
    center_x = float(np.mean([xy[0] for xy in origins]))
    center_y = float(np.mean([xy[1] for xy in origins])
)
    azimuths = np.linspace(0.0, 2.0 * np.pi, n_wells, endpoint=False) + 0.13
    result = []

    for index, ((x0, y0), azimuth) in enumerate(zip(origins, azimuths)):
        local_rng = np.random.default_rng(seed + 1000 + index)
        t = 2.0 * np.arange(rows, dtype=float)
        md = 10000.0 + t
        x = x0 + t * np.cos(azimuth)
        y = y0 + t * np.sin(azimuth)
        linear_surface = 2800.0 + 0.012 * (x - center_x) + 0.007 * (y - center_y)
        if field_mode == "nonlinear":
            topz_true = (
                linear_surface
                + 5.0 * np.sin((x - center_x) / 900.0)
                + 4.0 * np.cos((y - center_y) / 800.0)
                + 2.0 * np.sin((x + y - center_x - center_y) / 700.0)
            )
        else:
            topz_true = linear_surface

        observed_topz = topz_true + local_rng.normal(0.0, measurement_noise, rows)
        z = -9300.0 - 0.004 * t + z_undulation * np.sin(t / 320.0 + index * 0.2)
        true_tvt = topz_true - z
        observed_tvt = observed_topz - z
        ps = int(rows * ps_ratio)
        if not 0 < ps < rows:
            raise ValueError("PS index must leave known and unknown rows")

        horizontal = pd.DataFrame({
            "MD": md, "X": x, "Y": y, "Z": z,
            "TVT_input": np.r_[observed_tvt[:ps], np.full(rows - ps, np.nan)],
        })
        training = pd.DataFrame({
            "MD": md, "X": x, "Y": y, "Z": z, "TVT": observed_tvt,
        })
        truth = pd.DataFrame({
            "row": np.arange(ps, rows, dtype=int),
            "true_tvt": true_tvt[ps:],
        })
        grid_row, grid_col = divmod(index, side)
        block_id = (grid_row // 2) * (side // 2) + (grid_col // 2)
        result.append({
            "well_id": f"vector_{index:03d}",
            "block_id": int(block_id),
            "horizontal": horizontal,
            "training": training,
            "truth": truth,
            "azimuth": float(azimuth),
            "field_mode": field_mode,
        })
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n-wells", type=int, default=16)
    parser.add_argument("--rows", type=int, default=500)
    parser.add_argument("--ps-ratio", type=float, default=0.4)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--field-mode", choices=["linear", "nonlinear"], default="nonlinear")
    parser.add_argument("--measurement-noise", type=float, default=0.2)
    parser.add_argument("--z-undulation", type=float, default=1.0)
    args = parser.parse_args()
    wells = generate_vector_gradient_wells(
        args.n_wells, args.rows, args.ps_ratio, args.seed,
        args.field_mode, args.measurement_noise, args.z_undulation,
    )
    print(
        f"Generated {len(wells)} synthetic wells in "
        f"{len(set(w['block_id'] for w in wells))} spatial blocks."
    )
