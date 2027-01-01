import numpy as np
import pandas as pd
import pytest

from geosteering.models.baseline import predict_well


def sample_well():
    md = np.arange(10, dtype=float)
    z = -100.0 - 0.1 * md
    top = 50.0 + 0.2 * md
    tvt = top - z
    observed = tvt.copy()
    observed[6:] = np.nan
    return pd.DataFrame({"MD": md, "Z": z, "TVT_input": observed})


@pytest.mark.parametrize("method", ["last_tvt", "flat_top", "lin_top"])
def test_baseline_returns_post_ps_rows(method):
    frame = sample_well()
    prediction, indices = predict_well(frame, method=method)
    assert indices.tolist() == [6, 7, 8, 9]
    assert prediction.shape == (4,)
    assert np.isfinite(prediction).all()


def test_baseline_rejects_missing_known_values():
    frame = sample_well()
    frame["TVT_input"] = np.nan
    with pytest.raises(ValueError, match="No finite"):
        predict_well(frame, "lin_top")


def test_package_exports_baseline():
    from geosteering import predict_well as package_predict_well

    assert package_predict_well is predict_well
