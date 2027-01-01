# Local data directory

This directory is intentionally data-free in Git. Generate the synthetic files locally:

```bash
python examples/generate_synthetic_data.py --out data/
python examples/check_dataset.py data/
```

Expected local layout:

- `train/*__typewell.csv`
- `train/*__horizontal_well.csv`
- `test/*__typewell.csv`
- `test/*__horizontal_well.csv`
- `sample_submission.csv`
- `test_truth.csv`

**Never commit `test_truth.csv`, real well logs, competition data, or derived data.** All CSV files under this directory are ignored by Git.
