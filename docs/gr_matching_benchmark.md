# Synthetic benchmark: lin_top vs. GR matching

## Executive summary

A project update supplied the following 20-test-well / 6,000-post-PS-row comparison. The figures are recorded as **user-reported and not independently reproduced** in this repository. They are useful as a hypothesis and historical experiment record, not as a verified benchmark or a claim about real wells.

| Model | Reported overall RMSE | Reported median per-well RMSE | Reported worst-well RMSE |
|---|---:|---:|---:|
| last_tvt | 14.58 | 13.16 | 24.32 |
| lin_top | 5.79 | 5.38 | 8.12 |
| Legacy GR matching (window 30, search ±40) | 12.41 | 5.62 | 26.18 |
| Regularized GR matching (window 60, search ±12, shift penalty) | 2.66 | 0.91 | 7.84 |

The supplied comparison says regularized GR matching outperformed lin_top on 18 of 20 wells. Per-well predictions, truth files, exact seeds, parameter JSON, and run logs have not yet been independently checked, so this count and all metrics remain unverified.

## Interpretation

The GR matcher is a **residual correction on top of lin_top**, not an independent replacement. It starts with the geometric prediction and estimates local TVT offsets by matching horizontal-well GR against the paired typewell GR.

The first, unregularized configuration used a short window and a wide search interval. On a periodic synthetic GR signal, multiple shifts can produce similar local matches. This can cause cycle slips: a locally plausible match may correspond to the wrong oscillation. A wider search increases the number of competing aliases.

The later configuration narrows the search around the lin_top estimate, increases the matching window, and adds a quadratic penalty on the shift:

\[
J(d) = \operatorname{MSE}_{GR}(d) + \lambda d^2
\]

This regularization expresses a prior preference for smaller corrections. It does not guarantee correctness; its value must be selected without using the final evaluation wells.

## Synthetic-data bias and limitations

1. **Generator coupling:** synthetic horizontal-well GR is sampled from the same typewell GR curve used by the matcher, with comparatively small added noise. This gives GR matching a favorable signal relationship that may not hold in field data.
2. **Baseline coupling:** the generator includes a smooth, approximately linear dip component, which structurally benefits lin_top.
3. **Parameter-selection leakage:** the supplied account states that the tuned parameters were selected after observing these 20 test wells. Consequently, the 2.66 RMSE is a development-set result, not an unbiased holdout estimate.
4. **Small synthetic sample:** 20 wells are more informative than the default two, but still do not establish robust generalization across geological settings.
5. **No real-data claim:** these results do not establish field performance, geological correctness, or compatibility with any competition data schema.

## Review of the subsequently supplied implementation

The supplied standalone snippet uses the same core method and default settings as `examples/gr_match.py`: `lin_top` initialization, overlapping local windows, GR MSE plus a quadratic shift penalty, median filtering, and interpolation of the offset curve. It is therefore **not a distinct model variant** and does not warrant a duplicate production script. The repository implementation is the canonical, hardened form: it adds parameter and input validation, finite-value checks, explicit Typewell-domain guards (avoiding silent endpoint clamping by `np.interp`), output-directory creation, and optional JSON parameters.

Regression coverage has been added in `tests/test_gr_match.py` for finite predictions, index preservation, invalid parameters, non-monotonic Typewell TVT, and non-finite prediction-interval GR. These tests have not yet been executed; their passing status is not claimed.

## Implementations

- `examples/baseline.py`: reference methods, including `lin_top`.
- `examples/gr_match_legacy.py`: retained wide-search, unregularized GR-matching reference (window 30, search ±40).
- `examples/gr_match.py`: current regularized GR-matching implementation (defaults: window 60, search ±12, step 0.5, smoothing 5, lambda 0.05).

The legacy implementation is retained for historical comparison only. Use the regularized implementation for current experiments, but do not call it superior until reproduced under a leakage-safe protocol.

## Train-only hyperparameter tuning

`examples/tune_gr_match.py` performs a grid search using only paired files under `data/train/`. It partitions complete wells into deterministic shuffled folds (fixed seed 42), scores the hidden post-PS portion using the training `TVT` targets, and ranks candidates by mean fold RMSE. The test directory and `test_truth.csv` are not loaded by the tuner. Candidate bounds and cross-constraints are shared with the production predictor through `validate_params()` in `examples/gr_match.py`.

Run:

```bash
python examples/tune_gr_match.py --data data/ --out outputs/best_params.json --folds 3
python examples/gr_match.py --data data/ --params outputs/best_params.json --out outputs/submission_gr.csv
```

The tuner chooses the most regularized candidate within 5% of the best mean CV RMSE, prioritizing larger `lam`, then larger `smooth`, then smaller `search`. The search grid currently varies `win`, `search`, `lam`, and `smooth`; `step` remains at the production default of 0.5. The CV estimate is a development estimate, not a final holdout score. Freeze code and parameters before evaluating any untouched holdout once. The tuner has been added to the repository, but its execution and resulting metrics have not yet been independently verified.

## Reproduction protocol

Use a fixed, versioned synthetic dataset and keep the final evaluation wells untouched during parameter selection.

1. Generate a development set and a separate holdout set with recorded seeds and generator arguments.
2. Tune parameters only through well-level cross-validation on development wells. Do not split rows from the same well across folds.
3. Freeze the parameter JSON and code revision before running the holdout.
4. Generate predictions with `lin_top`, `gr_match_legacy.py`, and `gr_match.py`. Prediction scripts must not read `test_truth.csv`.
5. Evaluate all prediction files against the same truth file using `examples/evaluate.py`.
6. Record overall RMSE, median and worst per-well RMSE, per-well results, seed list, data-generation configuration, parameter JSON, command lines, code commit, and artifact hashes.

Example commands (run from the repository root):

```bash
python examples/generate_synthetic_data.py --out data/ --n-train 20 --n-test 20 --rows 500 --ps-ratio 0.4
python examples/baseline.py --data data/ --method lin_top --out outputs/sub_lin_top.csv
python examples/gr_match_legacy.py --data data/ --out outputs/sub_gr_legacy.csv
python examples/gr_match.py --data data/ --out outputs/sub_gr_regularized.csv
python examples/evaluate.py --pred outputs/sub_lin_top.csv --truth data/test_truth.csv
python examples/evaluate.py --pred outputs/sub_gr_legacy.csv --truth data/test_truth.csv
python examples/evaluate.py --pred outputs/sub_gr_regularized.csv --truth data/test_truth.csv
```

**Important:** the commands above are a smoke-test workflow, not a leakage-safe benchmark. The generator's current train/test loop does not itself implement cross-validation or parameter tuning. Do not use the same 20 wells to tune and report final performance.

## Current evidence status

- Reported metrics: user-provided; not independently reproduced.
- Legacy and regularized source: committed separately for transparent comparison.
- Independent holdout evaluation: pending.
- Real-well validation: not available / not established.
