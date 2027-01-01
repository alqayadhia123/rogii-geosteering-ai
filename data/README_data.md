# Data directory

This directory contains two different categories of files:

## Local working datasets

The generated working datasets are created locally and are not committed:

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

These local CSV datasets are ignored by Git. Never commit `test_truth.csv`, real well logs, restricted competition data, or derived restricted data.

## Preserved synthetic uploads

Historical artifacts confirmed as synthetic by the project owner are retained in `data/synthetic_uploads/`:

- `csv/`: historical synthetic CSV files.
- `archives/`: preserved synthetic ZIP bundles.
- `MANIFEST.csv`: original paths, Git blob hashes, and file sizes.

The root-level ZIP files already present in this directory are legacy project bundles. None of these files should be interpreted as real ROGII well data or evidence of field validation. See `data/synthetic_uploads/README.md` for provenance limitations.
