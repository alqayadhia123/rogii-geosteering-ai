# Baseline models

The baseline module provides three deterministic reference methods. All methods consume only test-available columns: `MD`, `Z`, and the observed prefix of `TVT_input`.

## Methods

- **last_tvt** — repeat the final observed TVT value.
- **flat_top** — infer `TopZ = TVT_input + Z` at the final observed row and hold TopZ constant: `TVT_hat = TopZ_last - Z`.
- **lin_top** — fit a least-squares line to `TopZ = TVT_input + Z` over the last K observed rows, then extrapolate against MD and subtract Z.

Run:

```bash
python examples/baseline.py --data data/ --method lin_top --k 50 --out submission_baseline.csv
```

The geometric assumption is intentionally aligned with the synthetic generator. Performance on synthetic data therefore must not be interpreted as evidence of performance on real wells.
