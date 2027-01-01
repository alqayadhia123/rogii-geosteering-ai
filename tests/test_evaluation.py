import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from evaluate import evaluate


def test_evaluate_exact_predictions(tmp_path):
    truth = tmp_path / "truth.csv"
    pred = tmp_path / "pred.csv"
    pd.DataFrame({"id": ["w1_2", "w1_3"], "tvt": [100.0, 101.0]}).to_csv(truth, index=False)
    pd.DataFrame({"id": ["w1_2", "w1_3"], "tvt": [101.0, 101.0]}).to_csv(pred, index=False)
    result = evaluate(pred, truth)
    assert result["rmse"] == pytest.approx(2 ** -0.5)
    assert result["per_well_rmse"]["w1"] == pytest.approx(2 ** -0.5)


def test_evaluate_rejects_missing_prediction(tmp_path):
    truth = tmp_path / "truth.csv"
    pred = tmp_path / "pred.csv"
    pd.DataFrame({"id": ["w1_2"], "tvt": [100.0]}).to_csv(truth, index=False)
    pd.DataFrame({"id": ["w1_3"], "tvt": [100.0]}).to_csv(pred, index=False)
    with pytest.raises(ValueError, match="Missing predictions"):
        evaluate(pred, truth)
