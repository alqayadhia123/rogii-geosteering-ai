# Particle-filter handling of missing horizontal-well GR

## Input policy

- The paired typewell must contain finite `TVT` and `GR` values, with strictly increasing `TVT`.
- Horizontal-well GR in the visible pre-PS calibration prefix must be finite.
- NaN values are permitted in the hidden/evaluation interval.
- Positive and negative infinity are rejected everywhere.
- Original NaN rows remain NaN after trailing smoothing; previous samples are not copied forward into missing rows.
- A post-PS observation bin with at least one finite GR value uses the mean of its finite, causally smoothed observations.
- A post-PS bin with no finite GR values performs no likelihood update; particles continue under the motion model. Predictions remain available, but uncertainty should be expected to increase.

The horizontal GR smoother is trailing (causal): its value at row *t* depends only on rows at or before *t*. Missing rows are not filled from a global mean and are not allowed to create synthetic observations.

## Evaluation protocol

`examples/cv_pf.py` supports both legacy paired-well files and separated `inputs/` + `truth/` bundles. In the separated layout, `inputs/<well>__horizontal_well.csv` contains `GR` and `TVT_input`, `inputs/<well>__typewell.csv` contains the reference curve, and `truth/<well>__truth.csv` contains `row,true_tvt`. Truth row indices must exactly match the forecast interval. The visible prefix must remain complete because it is used for GR calibration. Only `TVT_input` and `GR` are passed to the predictor; truth remains separate for scoring.

The outer and inner splits are grouped by well. This is a retrospective artificial-start experiment on synthetic training wells, not an official external holdout.

## Causality boundary

- `smooth=False` returns forward-filter estimates. Its GR preprocessing is causal.
- `smooth=True` applies FFBSi fixed-interval smoothing and therefore uses observations later in the evaluation interval. It is retrospective and must not be described as an online/causal prediction.

## Tests

Run:

```bash
pytest -q tests/test_nan.py tests/test_cv_pf_missing_gr.py tests/test_cv_pf_gap_stats.py
```

Coverage includes scattered, contiguous, evaluation-start/evaluation-end, and all-missing evaluation GR; missing visible calibration GR; infinities; non-contiguous/infinite `TVT_input`; invariance of earlier forward predictions to changed future GR; missing-row preservation; and split-layout truth isolation and row alignment.

Passing unit tests establish behavior on the synthetic fixtures only. They do not establish real-well robustness or geological validity.
