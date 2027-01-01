#!/usr/bin/env python3
"""Plot per-fold OOF curves using the same nested CV protocol as cv_pf.py.

This deliberately re-runs nested CV so the plotted curves are backed by the
actual held-out predictions. Hyperparameter selection uses inner GroupKFold
and FFBSi (smooth=True), exactly as in cv_pf.py.
"""
import argparse
import json
import pathlib
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.model_selection import GroupKFold

import cv_pf as cv


COLORS = {
    "tuned": "#d62728",
    "default": "#1f77b4",
    "flat": "#7f7f7f",
}


def case_rmse(record, key):
    mask = record["valid"]
    if not mask.any():
        return float("nan")
    error = record[key][mask] - record["y"][mask]
    return float(np.sqrt(np.mean(error ** 2)))


def pooled_rmse(records, key):
    squared_error = 0.0
    count = 0
    for record in records:
        mask = record["valid"] & np.isfinite(record[key])
        if mask.any():
            error = record[key][mask] - record["y"][mask]
            squared_error += float(np.dot(error, error))
            count += int(mask.sum())
    if count == 0:
        raise ValueError(f"no valid target/prediction pairs for {key}")
    return float(np.sqrt(squared_error / count))


def mean_absolute_error_curve(records, key):
    max_length = max(len(record["y"]) for record in records)
    sums = np.zeros(max_length, dtype=float)
    counts = np.zeros(max_length, dtype=int)
    for record in records:
        n = len(record["y"])
        mask = record["valid"] & np.isfinite(record[key])
        errors = np.abs(record[key] - record["y"])
        sums[:n][mask] += errors[mask]
        counts[:n][mask] += 1
    mean = np.full(max_length, np.nan, dtype=float)
    valid = counts > 0
    mean[valid] = sums[valid] / counts[valid]
    return mean, counts


def run(args):
    starts = [float(value.strip()) for value in args.starts.split(",") if value.strip()]
    if not starts:
        raise ValueError("--starts must contain at least one fraction")
    if args.folds < 2 or args.inner_folds < 2:
        raise ValueError("--folds and --inner-folds must both be >= 2")

    output = pathlib.Path(args.out)
    output.mkdir(parents=True, exist_ok=True)

    cases, input_hashes = cv.load_cases(args.train_dir, starts, args.min_eval)
    wells = sorted({case["well"] for case in cases})
    if len(wells) < args.folds:
        raise ValueError(f"only {len(wells)} wells for {args.folds} outer folds")

    configs = cv.sample_configs(args.n_configs, args.seed)
    groups = np.array([case["well"] for case in cases])
    splitter = GroupKFold(n_splits=args.folds)
    fold_records = []
    started = time.time()

    for fold_id, (train_idx, val_idx) in enumerate(
        splitter.split(np.zeros(len(cases)), groups=groups)
    ):
        train_cases = [cases[i] for i in train_idx]
        val_cases = [cases[i] for i in val_idx]
        train_wells = {case["well"] for case in train_cases}
        val_wells = {case["well"] for case in val_cases}
        if train_wells & val_wells:
            raise RuntimeError(f"well leakage in outer fold {fold_id}")

        train_groups = np.array([case["well"] for case in train_cases])
        best_config, tuning_scores = cv.select_config(
            train_cases,
            train_groups,
            configs,
            args.inner_folds,
            args.search_particles,
            args.seed,
        )
        tuned_params = {
            **best_config,
            "n_particles": args.final_particles,
            "n_traj": args.n_traj,
            "seed": args.seed,
        }
        default_params = {
            "n_particles": args.final_particles,
            "n_traj": args.n_traj,
            "seed": args.seed,
        }

        records = []
        for case in val_cases:
            records.append({
                "well": case["well"],
                "start": case["start"],
                "cut": case["cut"],
                "y": np.asarray(case["y"], dtype=float),
                "valid": np.asarray(case["valid_y"], dtype=bool),
                "tuned": cv.predict_case(case, tuned_params, smooth=True),
                "default": cv.predict_case(case, default_params, smooth=True),
                "flat": cv.flat_top(case),
            })

        fold_records.append({
            "fold": fold_id,
            "params": best_config,
            "inner_best_rmse": min(
                item["mean_inner_rmse"] for item in tuning_scores
            ),
            "records": records,
        })
        print(
            f"fold={fold_id} val_wells={len(val_wells)} "
            f"tuned={pooled_rmse(records, 'tuned'):.5f} "
            f"default={pooled_rmse(records, 'default'):.5f} "
            f"flat={pooled_rmse(records, 'flat'):.5f} "
            f"params={best_config} elapsed={time.time()-started:.1f}s",
            flush=True,
        )

    # Figure 1: individual absolute-error traces and the valid-row mean curve.
    n_folds = len(fold_records)
    fig, axes = plt.subplots(
        2, n_folds, figsize=(5.4 * n_folds, 8.6), squeeze=False
    )
    labels = [
        ("flat", "flat_top"),
        ("default", "PF default (FFBSi)"),
        ("tuned", "PF tuned (FFBSi)"),
    ]
    for fold in fold_records:
        k = fold["fold"]
        records = fold["records"]
        ax = axes[0, k]
        for key, label in labels:
            mean_curve, counts = mean_absolute_error_curve(records, key)
            for record in records:
                mask = record["valid"] & np.isfinite(record[key])
                x = np.flatnonzero(mask)
                if len(x):
                    ax.plot(
                        x, np.abs(record[key][mask] - record["y"][mask]),
                        color=COLORS[key], alpha=0.13, linewidth=0.65,
                    )
            x_mean = np.flatnonzero(counts > 0)
            ax.plot(
                x_mean, mean_curve[counts > 0],
                color=COLORS[key], linewidth=2.0, label=label,
            )
        ax.set_title(
            f"Fold {k}: absolute error ({len({r['well'] for r in records})} wells)"
        )
        ax.set_xlabel("Rows after prediction start")
        ax.set_ylabel("|prediction - truth|")
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)

        # Select the hardest individual held-out case by flat_top RMSE.
        hardest = max(records, key=lambda record: case_rmse(record, "flat"))
        ax2 = axes[1, k]
        x = np.arange(len(hardest["y"]))
        valid = hardest["valid"]
        ax2.plot(x[valid], hardest["y"][valid], color="black",
                 linewidth=1.8, label="true TVT")
        for key, label in labels:
            ax2.plot(x[valid], hardest[key][valid],
                     color=COLORS[key], linewidth=1.25, label=label)
        ax2.set_title(
            f"Fold {k}: hardest case {hardest['well']} "
            f"(start={hardest['start']:.2f})"
        )
        ax2.set_xlabel("Rows after prediction start")
        ax2.set_ylabel("TVT")
        ax2.grid(alpha=0.25)
        ax2.legend(fontsize=8)

    fig.suptitle(
        "Nested GroupKFold OOF curves — held-out wells only",
        y=1.005,
    )
    fig.tight_layout()
    fig.savefig(output / "oof_curves_per_fold.png", dpi=160, bbox_inches="tight")
    plt.close(fig)

    # Figure 2: pooled OOF RMSE for each held-out fold.
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    x = np.arange(n_folds)
    width = 0.24
    for i, (key, label) in enumerate(labels):
        values = [pooled_rmse(fold["records"], key) for fold in fold_records]
        positions = x + (i - 1) * width
        bars = ax.bar(
            positions, values, width,
            color=COLORS[key], label=label,
        )
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height(),
                f"{value:.2f}",
                ha="center", va="bottom", fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels([f"fold {i}" for i in range(n_folds)])
    ax.set_ylabel("OOF RMSE")
    ax.set_title("Nested GroupKFold RMSE per outer fold")
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(output / "oof_rmse_per_fold.png", dpi=160)
    plt.close(fig)

    summary = []
    for fold in fold_records:
        summary.append({
            "fold": fold["fold"],
            "params": fold["params"],
            "inner_best_rmse": round(fold["inner_best_rmse"], 6),
            "n_val_wells": len({r["well"] for r in fold["records"]}),
            "flat_top_rmse": round(pooled_rmse(fold["records"], "flat"), 6),
            "pf_default_ffbsi_rmse": round(pooled_rmse(fold["records"], "default"), 6),
            "pf_tuned_ffbsi_rmse": round(pooled_rmse(fold["records"], "tuned"), 6),
        })

    report = {
        "protocol": "nested GroupKFold; inner and outer scoring use FFBSi",
        "outer_folds": args.folds,
        "inner_folds": args.inner_folds,
        "starts": starts,
        "n_configs": args.n_configs,
        "search_particles": args.search_particles,
        "final_particles": args.final_particles,
        "n_traj": args.n_traj,
        "seed": args.seed,
        "input_files_sha256": input_hashes,
        "folds": summary,
        "artifacts": [
            "oof_curves_per_fold.png",
            "oof_rmse_per_fold.png",
        ],
        "warning": (
            "Artificial-start OOF validation on training wells is retrospective; "
            "it is not an official test score or an independent external test."
        ),
    }
    (output / "plot_report.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2))
    print(f"plots and report written to: {output.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-dir", required=True)
    parser.add_argument("--out", default="output")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--starts", default="0.5")
    parser.add_argument("--min-eval", type=int, default=100)
    parser.add_argument("--n-configs", type=int, default=4)
    parser.add_argument("--search-particles", type=int, default=300)
    parser.add_argument("--final-particles", type=int, default=500)
    parser.add_argument("--n-traj", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    try:
        run(args)
    except (ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()
