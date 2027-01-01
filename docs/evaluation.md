# Evaluation protocol

Predictions are generated without access to `test_truth.csv`. The truth file is used only by the separate local evaluator after prediction.

```bash
python examples/baseline.py --data data/ --method lin_top --out submission_baseline.csv
python examples/gr_match.py --data data/ --out submission_gr.csv
python examples/evaluate.py --pred submission_baseline.csv --truth data/test_truth.csv
python examples/evaluate.py --pred submission_gr.csv --truth data/test_truth.csv
```

The evaluator validates required columns, unique/non-null IDs, finite numeric values, and one-to-one matching. It reports overall and per-well RMSE. Extra prediction IDs are reported as a warning; missing truth IDs are a hard error.

Report each experiment with generator parameters, random seeds, model settings, code revision, prediction file hash, and evaluation output. Never publish local truth data.
