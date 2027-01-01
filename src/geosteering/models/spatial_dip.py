"""Spatially weighted dip-transfer baseline for synthetic multi-well studies.

The model transfers the local TopZ-vs-MD slope estimated from training wells.
It anchors the held-out well at its final observed TVT_input and never reads
held-out post-PS TVT values. Neighbor well coordinates are their first X/Y row.
"""
import numpy as np


def _finite_column(frame, name):
    if name not in frame.columns:
        raise ValueError(f"well requires {name} column")
    values = frame[name].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{name} must contain only finite values")
    return values


def _neighbor_slope(frame, k):
    md = _finite_column(frame, "MD")
    z = _finite_column(frame, "Z")
    tvt = _finite_column(frame, "TVT")
    if len(frame) < 2 or not np.all(np.diff(md) > 0):
        raise ValueError("neighbor MD must be strictly increasing with >=2 rows")
    fit_n = min(int(k), len(frame))
    if fit_n < 2:
        raise ValueError("k must be >= 2")
    topz = tvt[-fit_n:] + z[-fit_n:]
    slope = float(np.polyfit(md[-fit_n:], topz, 1)[0])
    if not np.isfinite(slope):
        raise ValueError("neighbor dip estimate is not finite")
    return slope


def predict_spatial_dip(target, neighbors, k=100, power=2.0, min_neighbors=1):
    """Predict post-PS TVT using inverse-distance weighted neighbor dip slopes.

    Parameters
    ----------
    target : pandas.DataFrame
        Held-out horizontal well with X, Y, MD, Z and a contiguous TVT_input
        prefix. Post-PS TVT must not be supplied to this function.
    neighbors : iterable[pandas.DataFrame]
        Training wells with finite X, Y, MD, Z and TVT columns.
    k : int
        Number of latest rows used to estimate each neighbor's TopZ slope.
    power : float
        Inverse-distance weight exponent. Distances are floored to avoid
        singular weights for coincident wellheads.
    min_neighbors : int
        Required number of valid training wells.
    """
    if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 2:
        raise ValueError("k must be an integer >= 2")
    if not np.isfinite(power) or power <= 0:
        raise ValueError("power must be finite and > 0")
    if isinstance(min_neighbors, bool) or not isinstance(min_neighbors, int) or min_neighbors < 1:
        raise ValueError("min_neighbors must be an integer >= 1")

    x = _finite_column(target, "X")
    y = _finite_column(target, "Y")
    md = _finite_column(target, "MD")
    z = _finite_column(target, "Z")
    tvt_input = target["TVT_input"].to_numpy(dtype=float)
    if np.isinf(tvt_input).any():
        raise ValueError("TVT_input must not contain +/-Inf")
    known = np.isfinite(tvt_input)
    if not known.any():
        raise ValueError("target has no observed TVT_input prefix")
    last = int(np.flatnonzero(known)[-1])
    if not np.array_equal(np.flatnonzero(known), np.arange(last + 1)):
        raise ValueError("TVT_input must be a contiguous known prefix")
    if not np.all(np.diff(md) > 0):
        raise ValueError("target MD must be strictly increasing")
    unknown = np.flatnonzero(~known)
    if not len(unknown):
        raise ValueError("target has no post-PS rows")

    target_xy = np.array([x[0], y[0]], dtype=float)
    slopes, distances = [], []
    for neighbor in neighbors:
        nx = _finite_column(neighbor, "X")
        ny = _finite_column(neighbor, "Y")
        slope = _neighbor_slope(neighbor, k)
        distance = float(np.hypot(nx[0] - target_xy[0], ny[0] - target_xy[1]))
        slopes.append(slope)
        distances.append(distance)

    if len(slopes) < min_neighbors:
        raise ValueError(f"need at least {min_neighbors} valid training neighbors")
    slopes = np.asarray(slopes, dtype=float)
    distances = np.asarray(distances, dtype=float)
    weights = 1.0 / np.maximum(distances, 1.0) ** float(power)
    weights /= weights.sum()
    transferred_slope = float(np.sum(weights * slopes))

    anchor_topz = float(tvt_input[last] + z[last])
    predicted_topz = anchor_topz + transferred_slope * (md[unknown] - md[last])
    prediction = predicted_topz - z[unknown]
    if not np.isfinite(prediction).all():
        raise ValueError("spatial dip model produced non-finite predictions")
    return prediction, unknown
