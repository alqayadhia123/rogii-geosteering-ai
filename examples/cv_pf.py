#!/usr/bin/env python3
"""Nested GroupKFold evaluation and tuning for the TVT particle filter.

Each well contributes artificial forecast origins. All origins from a well
remain in the same fold. Hyperparameters are selected by INNER GroupKFold on
outer-training wells, then evaluated once on untouched outer-validation wells.

The inner and outer objectives both evaluate FFBSi (smooth=True), avoiding
the forward-filter/smoother mismatch in the earlier draft.

Expected files:
  <train-dir>/<WELL>__horizontal_well.csv
  <train-dir>/<WELL>__typewell.csv

Horizontal CSV columns: TVT (ground truth), GR.
Typewell CSV columns: TVT, GR.

This is retrospective artificial-start validation, not a substitute for the
competition's official split or a genuinely independent external test set.
"""
import argparse
import hashlib
import itertools
import json
import pathlib
import sys
import time

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold

import geosteering.models.particle_filter as pfm

HW_SUFFIX = "__horizontal_well.csv"
TW_SUFFIX = "__typewell.csv"
TRUE_COL = "TVT"

SPACE = {
    "sigma_step": [0.08, 0.15, 0.3, 0.6],
    "obs_sigma": [0.3, 0.6, 1.0],
    "bin_size": [4, 8, 16],
    "jump_prob": [0.0, 0.01, 0.03],
    "smooth_gr": [3, 5, 9],
}


def gr_gap_stats(values):
    """Summarize contiguous non-finite GR runs in a one-dimensional segment."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 1:
        raise ValueError("GR values for gap statistics must be one-dimensional")

    missing = ~np.isfinite(values)
    if not missing.any():
        return {
            "miss_rate": 0.0,
            "max_gap": 0,
            "mean_gap": 0.0,
            "n_gaps": 0,
        }

    edges = np.diff(np.r_[False, missing, False].astype(np.int8))
    starts = np.flatnonzero(edges == 1)
    ends = np.flatnonzero(edges == -1)
    lengths = ends - starts
    return {
        "miss_rate": float(missing.mean()),
        "max_gap": int(lengths.max()),
        "mean_gap": float(lengths.mean()),
        "n_gaps": int(lengths.size),
    }


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_cases_split(train_dir, min_eval):
    """Load separated inputs/truth bundles without exposing truth to the model."""
    root = pathlib.Path(train_dir)
    input_dir, truth_dir = root / "inputs", root / "truth"
    horizontal_files = sorted(input_dir.glob(f"*{HW_SUFFIX}"))
    if not horizontal_files:
        raise ValueError(f"no *{HW_SUFFIX} files found in {input_dir}")

    cases, file_hashes = [], {}
    for hp in horizontal_files:
        well = hp.name[:-len(HW_SUFFIX)]
        tp = input_dir / f"{well}{TW_SUFFIX}"
        yp = truth_dir / f"{well}__truth.csv"
        if not tp.is_file() or not yp.is_file():
            raise ValueError(f"{well}: missing paired typewell or truth file")

        hw, tw, truth_frame = pd.read_csv(hp), pd.read_csv(tp), pd.read_csv(yp)
        if {TRUE_COL, "true_tvt"} & set(hw.columns):
            raise ValueError(f"{hp.name}: predictor input contains a truth column")
        for col in ("GR", "TVT_input"):
            if col not in hw.columns:
                raise ValueError(f"{hp.name}: missing column {col!r}")
        for col in ("TVT", "GR"):
            if col not in tw.columns:
                raise ValueError(f"{tp.name}: missing column {col!r}")
        if not {"row", "true_tvt"}.issubset(truth_frame.columns):
            raise ValueError(f"{yp.name}: requires row,true_tvt columns")

        input_tvt = hw["TVT_input"].to_numpy(dtype=float)
        if np.isinf(input_tvt).any():
            raise ValueError(f"{hp.name}: TVT_input contains +/-Inf")
        known = np.isfinite(input_tvt)
        cut = int(known.sum())
        if cut == 0 or not known[:cut].all() or known[cut:].any():
            raise ValueError(f"{well}: TVT_input must be a contiguous known prefix followed by NaN")
        if cut < 100 or len(hw) - cut < min_eval:
            continue

        gr_values = hw["GR"].to_numpy(dtype=float)
        if np.isinf(gr_values).any():
            raise ValueError(f"{hp.name}: GR contains +/-Inf")
        if not np.isfinite(gr_values[:cut]).all():
            raise ValueError(f"{hp.name}: visible pre-PS GR must be finite for calibration")
        typewell_values = tw[["TVT", "GR"]].to_numpy(dtype=float)
        if not np.isfinite(typewell_values).all():
            raise ValueError(f"{tp.name}: TVT/GR contains non-finite values")
        sorted_twt = np.sort(typewell_values[:, 0])
        if len(sorted_twt) < 2 or not np.all(np.diff(sorted_twt) > 0):
            raise ValueError(f"{tp.name}: TVT must be strictly increasing without duplicates")

        row_values = truth_frame["row"].to_numpy(dtype=float)
        if (not np.isfinite(row_values).all()
                or not np.equal(row_values, np.floor(row_values)).all()):
            raise ValueError(f"{yp.name}: row values must be finite integers")
        rows = row_values.astype(int)
        expected_rows = np.arange(cut, len(hw), dtype=int)
        if not np.array_equal(rows, expected_rows):
            raise ValueError(f"{well}: truth rows do not exactly match the TVT_input forecast interval")
        y = truth_frame["true_tvt"].to_numpy(dtype=float)
        valid_y = np.isfinite(y)
        if int(valid_y.sum()) < min_eval:
            continue

        file_hashes[hp.name] = sha256_file(hp)
        file_hashes[tp.name] = sha256_file(tp)
        file_hashes[yp.name] = sha256_file(yp)
        eval_gap = gr_gap_stats(gr_values[cut:])
        visible_gap = gr_gap_stats(gr_values[:cut])
        cases.append({
            "well": well,
            "start": float(cut / len(hw)),
            "cut": cut,
            "hw": hw[["TVT_input", "GR"]].copy(),
            "tw": tw,
            "y": y,
            "valid_y": valid_y,
            "n_eval": int(valid_y.sum()),
            "gr_miss_eval": eval_gap["miss_rate"],
            "gr_max_gap_eval": eval_gap["max_gap"],
            "gr_mean_gap_eval": eval_gap["mean_gap"],
            "gr_n_gaps_eval": eval_gap["n_gaps"],
            "gr_miss_visible": visible_gap["miss_rate"],
            "gr_max_gap_visible": visible_gap["max_gap"],
            "gr_mean_gap_visible": visible_gap["mean_gap"],
            "gr_n_gaps_visible": visible_gap["n_gaps"],
        })

    if not cases:
        raise ValueError("no usable split-layout cases")
    return cases, file_hashes


def load_cases(train_dir, starts, min_eval):
    root = pathlib.Path(train_dir)
    if (root / "inputs").is_dir() and (root / "truth").is_dir():
        return load_cases_split(root, min_eval)
    horizontal_files = sorted(root.glob(f"*{HW_SUFFIX}"))
    if not horizontal_files:
        raise ValueError(f"no *{HW_SUFFIX} files found in {root}")

    cases = []
    file_hashes = {}
    for hp in horizontal_files:
        well = hp.name[:-len(HW_SUFFIX)]
        tp = hp.parent / f"{well}{TW_SUFFIX}"
        if not tp.is_file():
            raise ValueError(f"missing paired typewell for {well}: {tp}")

        hw = pd.read_csv(hp)
        tw = pd.read_csv(tp)
        for col in (TRUE_COL, "GR"):
            if col not in hw.columns:
                raise ValueError(f"{hp.name}: missing column {col!r}")
        for col in ("TVT", "GR"):
            if col not in tw.columns:
                raise ValueError(f"{tp.name}: missing column {col!r}")

        truth = hw[TRUE_COL].to_numpy(dtype=float)
        gr_values = hw["GR"].to_numpy(dtype=float)
        # NaN is permitted only in the hidden evaluation interval. The
        # particle filter skips likelihood updates for missing GR bins.
        # +/-Inf is always invalid, and the visible calibration prefix must
        # remain complete.
        if np.isinf(gr_values).any():
            raise ValueError(f"{hp.name}: GR contains +/-Inf")
        typewell_values = tw[["TVT", "GR"]].to_numpy(dtype=float)
        if not np.isfinite(typewell_values).all():
            raise ValueError(f"{tp.name}: TVT/GR contains non-finite values")
        sorted_twt = np.sort(typewell_values[:, 0])
        if len(sorted_twt) < 2 or not np.all(np.diff(sorted_twt) > 0):
            raise ValueError(f"{tp.name}: TVT must be strictly increasing without duplicates")

        file_hashes[hp.name] = sha256_file(hp)
        file_hashes[tp.name] = sha256_file(tp)

        for fraction in starts:
            if not 0.0 < fraction < 1.0:
                raise ValueError(f"start fractions must be in (0,1), got {fraction}")
            cut = int(len(hw) * fraction)
            if cut < 100:
                continue
            target = truth[cut:]
            valid_target = np.isfinite(target)
            if int(valid_target.sum()) < min_eval:
                continue
            if not np.isfinite(truth[:cut]).all():
                continue
            if not np.isfinite(gr_values[:cut]).all():
                raise ValueError(
                    f"{hp.name}: visible pre-PS GR must be finite for calibration"
                )

            case_hw = hw[["GR"]].copy()
            case_hw["TVT_input"] = np.where(
                np.arange(len(case_hw)) < cut, truth, np.nan
            )
            eval_gap = gr_gap_stats(gr_values[cut:])
            visible_gap = gr_gap_stats(gr_values[:cut])
            cases.append({
                "well": well,
                "start": float(fraction),
                "cut": int(cut),
                "hw": case_hw,
                "tw": tw,
                "y": target,
                "valid_y": valid_target,
                "n_eval": int(valid_target.sum()),
                "gr_miss_eval": eval_gap["miss_rate"],
                "gr_max_gap_eval": eval_gap["max_gap"],
                "gr_mean_gap_eval": eval_gap["mean_gap"],
                "gr_n_gaps_eval": eval_gap["n_gaps"],
                "gr_miss_visible": visible_gap["miss_rate"],
                "gr_max_gap_visible": visible_gap["max_gap"],
                "gr_mean_gap_visible": visible_gap["mean_gap"],
                "gr_n_gaps_visible": visible_gap["n_gaps"],
            })

    if not cases:
        raise ValueError("no usable artificial-start cases")
    return cases, file_hashes


def predict_case(case, params, smooth=True):
    # Pass only predictor-visible columns. Ground-truth TVT remains in
    # the case record for scoring, never in the model input frame.
    model_hw = case["hw"][["TVT_input", "GR"]].copy()
    pred, indices = pfm.pf_well(
        model_hw, case["tw"], smooth=smooth, **params
    )
    expected = np.arange(case["cut"], len(case["hw"]), dtype=int)
    pred = np.asarray(pred, dtype=float)
    indices = np.asarray(indices, dtype=int)
    if pred.ndim != 1 or indices.ndim != 1:
        raise ValueError(f"{case['well']} start={case['start']}: non-1D PF output")
    if len(pred) != len(expected) or not np.array_equal(indices, expected):
        raise ValueError(
            f"{case['well']} start={case['start']}: PF output/index alignment mismatch"
        )
    if not np.isfinite(pred).all():
        raise ValueError(f"{case['well']} start={case['start']}: non-finite predictions")
    return pred


def flat_top(case):
    known = case["hw"]["TVT_input"].dropna().to_numpy(dtype=float)
    if not len(known) or not np.isfinite(known[-1]):
        raise ValueError(f"{case['well']}: no finite last-known TVT")
    return np.full(len(case["y"]), known[-1], dtype=float)


def pooled_rmse(cases, predictor):
    sum_squared_error = 0.0
    n = 0
    for case in cases:
        pred = np.asarray(predictor(case), dtype=float)
        if pred.shape != case["y"].shape:
            raise ValueError(
                f"{case['well']} start={case['start']}: prediction/target shape mismatch"
            )
        mask = case["valid_y"] & np.isfinite(pred)
        if not mask.any():
            continue
        error = pred[mask] - case["y"][mask]
        sum_squared_error += float(np.dot(error, error))
        n += int(mask.sum())
    if n == 0:
        raise ValueError("RMSE has no valid target/prediction pairs")
    return float(np.sqrt(sum_squared_error / n))


def sample_configs(k, seed):
    if k < 1:
        raise ValueError("--n-configs must be >= 1")
    keys = list(SPACE)
    total = int(np.prod([len(SPACE[key]) for key in keys]))
    if k > total + 1:
        raise ValueError(f"--n-configs={k} exceeds available configurations ({total + 1})")
    rng = np.random.default_rng(seed)
    configs = [dict()]  # exact model defaults are always included
    seen = {json.dumps({}, sort_keys=True)}
    while len(configs) < k:
        cfg = {
            key: SPACE[key][int(rng.integers(len(SPACE[key])))]
            for key in keys
        }
        cfg = {
            key: (float(value) if isinstance(value, (float, np.floating)) else int(value))
            for key, value in cfg.items()
        }
        signature = json.dumps(cfg, sort_keys=True)
        if signature not in seen:
            seen.add(signature)
            configs.append(cfg)
    return configs


def select_config(train_cases, groups, configs, inner_folds,
                  search_particles, seed):
    unique_wells = np.unique(groups)
    if len(unique_wells) < inner_folds:
        raise ValueError(
            f"only {len(unique_wells)} inner-training wells for {inner_folds} folds"
        )

    splitter = GroupKFold(n_splits=inner_folds)
    splits = list(splitter.split(np.zeros(len(train_cases)), groups=groups))
    scores = []
    for config_index, config in enumerate(configs):
        fold_scores = []
        params = {
            **config,
            "n_particles": search_particles,
            "seed": seed,
        }
        for inner_train_idx, inner_val_idx in splits:
            inner_val_cases = [train_cases[i] for i in inner_val_idx]
            score = pooled_rmse(
                inner_val_cases,
                lambda case, p=params: predict_case(case, p, smooth=True),
            )
            fold_scores.append(score)
        scores.append({
            "config_index": config_index,
            "config": config,
            "mean_inner_rmse": float(np.mean(fold_scores)),
            "fold_inner_rmse": fold_scores,
        })

    scores.sort(key=lambda item: (item["mean_inner_rmse"], item["config_index"]))
    return scores[0]["config"], scores


def bootstrap_well_ci(oof_df, seed, n_boot=2000):
    per_well = oof_df.groupby("well")[["se_pf_tuned", "se_pf_default",
                                      "se_pf_forward", "se_flat", "n"]].sum()
    if len(per_well) < 2:
        raise ValueError("at least two validation wells are required for well bootstrap")
    total = per_well.sum()
    rmse = {
        "pf_tuned_smoothed": float(np.sqrt(total["se_pf_tuned"] / total["n"])),
        "pf_default_smoothed": float(np.sqrt(total["se_pf_default"] / total["n"])),
        "pf_default_forward": float(np.sqrt(total["se_pf_forward"] / total["n"])),
        "flat_top": float(np.sqrt(total["se_flat"] / total["n"])),
    }

    rng = np.random.default_rng(seed)
    values = []
    array = per_well.to_numpy(dtype=float)
    for _ in range(n_boot):
        sample = array[rng.integers(0, len(array), size=len(array))].sum(axis=0)
        if sample[4] <= 0:
            continue
        flat_rmse = np.sqrt(sample[3] / sample[4])
        tuned_rmse = np.sqrt(sample[0] / sample[4])
        values.append(flat_rmse - tuned_rmse)
    if not values:
        raise ValueError("bootstrap produced no valid replicates")
    lo, hi = np.percentile(values, [2.5, 97.5])
    return rmse, float(lo), float(hi), len(per_well)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train-dir", required=True)
    parser.add_argument("--out", default="/tmp/rogii_cv")
    parser.add_argument("--folds", type=int, default=5, help="outer GroupKFold folds")
    parser.add_argument("--inner-folds", type=int, default=3)
    parser.add_argument("--starts", default="0.4,0.55,0.7")
    parser.add_argument("--min-eval", type=int, default=100)
    parser.add_argument("--n-configs", type=int, default=12)
    parser.add_argument("--search-particles", type=int, default=500)
    parser.add_argument("--final-particles", type=int, default=2000)
    parser.add_argument("--n-traj", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()

    if args.folds < 2 or args.inner_folds < 2:
        parser.error("--folds and --inner-folds must both be >= 2")
    if args.search_particles < 1 or args.final_particles < 1 or args.n_traj < 1:
        parser.error("particle counts and --n-traj must be >= 1")

    starts = [float(value.strip()) for value in args.starts.split(",") if value.strip()]
    if not starts:
        parser.error("--starts must contain at least one fraction")

    output_dir = pathlib.Path(args.out)
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        cases, file_hashes = load_cases(args.train_dir, starts, args.min_eval)
        wells = sorted({case["well"] for case in cases})
        if len(wells) < args.folds:
            raise ValueError(f"only {len(wells)} wells for {args.folds} outer folds")

        configs = sample_configs(args.n_configs, args.seed)
        module_path = pathlib.Path(pfm.__file__).resolve()
        module_hash = sha256_file(module_path)
        lines = [
            "Nested GroupKFold Particle Filter CV",
            f"outer_wells={len(wells)} cases={len(cases)} "
            f"outer_folds={args.folds} inner_folds={args.inner_folds}",
            f"starts={starts} configs={len(configs)} "
            f"search_particles={args.search_particles} "
            f"final_particles={args.final_particles} n_traj={args.n_traj} seed={args.seed}",
            f"particle_filter_path={module_path}",
            f"particle_filter_sha256={module_hash}",
            f"input_file_count={len(file_hashes)}",
            f"input_manifest_sha256={hashlib.sha256(json.dumps(file_hashes, sort_keys=True).encode()).hexdigest()}",
        ]

        outer_groups = np.array([case["well"] for case in cases])
        outer_splitter = GroupKFold(n_splits=args.folds)
        fold_rows, oof_rows, tuning_rows = [], [], []
        started = time.time()

        for outer_fold, (outer_train_idx, outer_val_idx) in enumerate(
            outer_splitter.split(np.zeros(len(cases)), groups=outer_groups)
        ):
            outer_train = [cases[i] for i in outer_train_idx]
            outer_val = [cases[i] for i in outer_val_idx]
            train_wells = {case["well"] for case in outer_train}
            val_wells = {case["well"] for case in outer_val}
            if train_wells & val_wells:
                raise RuntimeError("outer GroupKFold well leakage detected")

            train_groups = np.array([case["well"] for case in outer_train])
            best_config, tuning = select_config(
                outer_train, train_groups, configs, args.inner_folds,
                args.search_particles, args.seed,
            )
            for item in tuning:
                tuning_rows.append({
                    "outer_fold": outer_fold,
                    "config_index": item["config_index"],
                    "config": json.dumps(item["config"], sort_keys=True),
                    "mean_inner_rmse": item["mean_inner_rmse"],
                    "fold_inner_rmse": json.dumps(item["fold_inner_rmse"]),
                    "selected": item["config"] == best_config,
                })

            tuned = {
                **best_config,
                "n_particles": args.final_particles,
                "n_traj": args.n_traj,
                "seed": args.seed,
            }
            default = {
                "n_particles": args.final_particles,
                "n_traj": args.n_traj,
                "seed": args.seed,
            }
            tuned_rmse = pooled_rmse(
                outer_val, lambda case: predict_case(case, tuned, smooth=True)
            )
            default_rmse = pooled_rmse(
                outer_val, lambda case: predict_case(case, default, smooth=True)
            )
            forward_rmse = pooled_rmse(
                outer_val, lambda case: predict_case(case, default, smooth=False)
            )
            flat_rmse = pooled_rmse(outer_val, flat_top)

            fold_rows.append({
                "outer_fold": outer_fold,
                "n_train_wells": len(train_wells),
                "n_val_wells": len(val_wells),
                "n_val_cases": len(outer_val),
                "inner_best_rmse": min(item["mean_inner_rmse"] for item in tuning),
                "val_pf_tuned_smoothed": tuned_rmse,
                "val_pf_default_smoothed": default_rmse,
                "val_pf_default_forward": forward_rmse,
                "val_flat_top": flat_rmse,
                "selected_params": json.dumps(best_config, sort_keys=True),
            })

            for case in outer_val:
                pred_tuned = predict_case(case, tuned, smooth=True)
                pred_default = predict_case(case, default, smooth=True)
                pred_forward = predict_case(case, default, smooth=False)
                pred_flat = flat_top(case)
                mask = case["valid_y"]
                y = case["y"][mask]
                oof_rows.append({
                    "well": case["well"],
                    "start": case["start"],
                    "cut": case["cut"],
                    "outer_fold": outer_fold,
                    "n": int(mask.sum()),
                    "gr_miss_eval": case["gr_miss_eval"],
                    "gr_max_gap_eval": case["gr_max_gap_eval"],
                    "gr_mean_gap_eval": case["gr_mean_gap_eval"],
                    "gr_n_gaps_eval": case["gr_n_gaps_eval"],
                    "gr_miss_visible": case["gr_miss_visible"],
                    "gr_max_gap_visible": case["gr_max_gap_visible"],
                    "gr_mean_gap_visible": case["gr_mean_gap_visible"],
                    "gr_n_gaps_visible": case["gr_n_gaps_visible"],
                    "se_pf_tuned": float(np.sum((pred_tuned[mask] - y) ** 2)),
                    "se_pf_default": float(np.sum((pred_default[mask] - y) ** 2)),
                    "se_pf_forward": float(np.sum((pred_forward[mask] - y) ** 2)),
                    "se_flat": float(np.sum((pred_flat[mask] - y) ** 2)),
                })

            print(
                f"outer_fold={outer_fold} train_wells={len(train_wells)} "
                f"val_wells={len(val_wells)} tuned={tuned_rmse:.5f} "
                f"default={default_rmse:.5f} forward={forward_rmse:.5f} "
                f"flat={flat_rmse:.5f} params={best_config} "
                f"elapsed={time.time()-started:.1f}s",
                flush=True,
            )

        folds_df = pd.DataFrame(fold_rows)
        oof_df = pd.DataFrame(oof_rows)
        tuning_df = pd.DataFrame(tuning_rows)
        folds_df.to_csv(output_dir / "cv_folds.csv", index=False)
        oof_df.to_csv(output_dir / "oof_cases.csv", index=False)
        tuning_df.to_csv(output_dir / "inner_tuning.csv", index=False)

        # Bin cases by their longest contiguous missing-GR run in the
        # evaluation interval. Row-weighted RMSE matches the pooled OOF metric.
        gap_bins = pd.cut(
            oof_df["gr_max_gap_eval"],
            bins=[-1, 0, 8, 32, 64, np.inf],
            labels=["no gap", "1-8 rows", "9-32 rows", "33-64 rows", ">64 rows"],
        )
        gap_summary = oof_df.assign(gr_gap_bin=gap_bins).groupby(
            "gr_gap_bin", observed=False
        ).agg(
            cases=("well", "size"),
            rows=("n", "sum"),
            se_pf_tuned=("se_pf_tuned", "sum"),
            se_flat=("se_flat", "sum"),
        )
        gap_summary["rmse_pf_tuned"] = np.sqrt(
            gap_summary["se_pf_tuned"] / gap_summary["rows"].replace(0, np.nan)
        )
        gap_summary["rmse_flat"] = np.sqrt(
            gap_summary["se_flat"] / gap_summary["rows"].replace(0, np.nan)
        )
        gap_summary = gap_summary[
            ["cases", "rows", "rmse_pf_tuned", "rmse_flat"]
        ].round(4)

        rmse, ci_low, ci_high, n_boot_wells = bootstrap_well_ci(oof_df, args.seed)
        lines += [
            "",
            folds_df.to_string(index=False),
            "",
            "OOF performance by longest contiguous missing-GR run (evaluation interval):",
            gap_summary.to_string(),
            "",
            "OOF pooled RMSE (outer held-out wells):",
            *[f"{name}={value:.6f}" for name, value in rmse.items()],
            f"flat_top - tuned_smoothed improvement={rmse['flat_top']-rmse['pf_tuned_smoothed']:.6f}",
            f"95% well-bootstrap CI for (flat_top - tuned_smoothed)=[{ci_low:.6f}, {ci_high:.6f}]",
            f"bootstrap_wells={n_boot_wells} bootstrap_replicates=2000",
            f"distinct_selected_parameter_sets={folds_df['selected_params'].nunique()}",
            f"outer_fold_std_tuned={folds_df['val_pf_tuned_smoothed'].std(ddof=1):.6f}",
            f"elapsed_seconds={time.time()-started:.2f}",
            "",
            "Caution: artificial-start OOF estimates retrospective performance on these training wells; it is not an official test score.",
        ]
        report = "\n".join(lines)
        (output_dir / "report_cv.txt").write_text(report + "\n", encoding="utf-8")
        print("\n" + report)
        return 0

    except (ValueError, OSError, KeyError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
