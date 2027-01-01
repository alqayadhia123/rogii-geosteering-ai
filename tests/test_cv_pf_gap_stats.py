import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from cv_pf import gr_gap_stats


def test_gr_gap_stats_no_missing_values():
    result = gr_gap_stats([1.0, 2.0, 3.0])
    assert result == {
        "miss_rate": 0.0,
        "max_gap": 0,
        "mean_gap": 0.0,
        "n_gaps": 0,
    }


def test_gr_gap_stats_counts_multiple_runs_and_edges():
    result = gr_gap_stats([np.nan, np.nan, 1.0, np.nan, 2.0, np.nan, np.nan, np.nan])
    assert result["miss_rate"] == pytest.approx(6 / 8)
    assert result["max_gap"] == 3
    assert result["mean_gap"] == pytest.approx(2.0)
    assert result["n_gaps"] == 3


def test_gr_gap_stats_rejects_non_1d_input():
    with pytest.raises(ValueError, match="one-dimensional"):
        gr_gap_stats([[np.nan, 1.0]])
