# Results ledger

## Verified repository results

No model benchmark has yet been independently reproduced and recorded from a clean checkout in this repository. CI status and local execution status must be checked before marking any result as verified.

## Historical user-provided synthetic figures (unverified)

### Earlier small synthetic run

The following figures were supplied in project discussion and have not been independently reproduced:

| Method | Reported RMSE | Status |
|---|---:|---|
| last_tvt | 15.20 | User-provided; unverified |
| flat_top | 17.59 | User-provided; unverified |
| lin_top | 5.80 | User-provided; unverified |

These values were reported on 600 synthetic post-PS rows. The generator includes a linear dip component, so lin_top is structurally advantaged.

### Later 20-well GR comparison

A later project update supplied a comparison over 20 test wells and 6,000 post-PS rows:

| Method | Reported overall RMSE | Median per-well RMSE | Worst-well RMSE |
|---|---:|---:|---:|
| last_tvt | 14.58 | 13.16 | 24.32 |
| lin_top | 5.79 | 5.38 | 8.12 |
| Legacy GR matching (window 30, search ±40) | 12.41 | 5.62 | 26.18 |
| Regularized GR matching (window 60, search ±12, shift penalty) | 2.66 | 0.91 | 7.84 |

The update also reports that regularized GR matching beat lin_top on 18 of 20 wells. All values in this subsection are **user-provided and unverified**: source prediction/truth files, exact seeds, frozen parameters, and execution logs were not available for independent audit. The parameter selection was reportedly performed after observing these test wells, so this is not an unbiased holdout estimate.

See [GR-matching benchmark notes](gr_matching_benchmark.md) for interpretation, leakage cautions, and a reproduction protocol.

## Evidence requirements

Do not mark a result verified until the repository contains or references:
- exact generator arguments and seed list;
- frozen model parameters;
- command lines and code revision;
- prediction and truth artifact hashes;
- overall and per-well metrics from a reproducible run;
- evidence that tuning did not use final holdout wells.

These figures are synthetic only. They are not real-data results and do not demonstrate geological or competition performance.
