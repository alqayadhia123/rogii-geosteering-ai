"""Local 2-D TopZ gradient transfer for spatially blocked synthetic studies.

The estimator fits a distance-weighted plane to nearby observations from
training wells, then projects the estimated gradient onto each target-path
displacement. The held-out target contributes only X/Y/Z and its observed
TVT_input prefix; target TVT truth is neither accepted nor read.
"""
import numpy as np
from scipy.spatial import cKDTree


def _finite(frame, name):
    if name not in frame.columns:
        raise ValueError(f"well requires {name} column")
    values = frame[name].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"{name} must contain only finite values")
    return values


def _fit_local_gradient(query, points, topz, labels, tree, n_local, power,
                        min_distance, min_wells, max_condition):
    total = len(points)
    count = min(n_local, total)
    while True:
        distances, indices = tree.query(query, k=count)
        distances = np.atleast_1d(distances).astype(float)
        indices = np.atleast_1d(indices).astype(int)
        if len(np.unique(labels[indices])) >= min_wells:
            offsets = points[indices] - query
            scale = max(float(np.median(distances)), min_distance)
            design = np.column_stack((
                np.ones(len(indices)), offsets[:, 0] / scale,
                offsets[:, 1] / scale,
            ))
            weights = 1.0 / np.maximum(distances, min_distance) ** power
            root_w = np.sqrt(weights)
            weighted_design = design * root_w[:, None]
            weighted_values = topz[indices] * root_w
            coefficients, _, rank, _ = np.linalg.lstsq(
                weighted_design, weighted_values, rcond=None
            )
            condition = np.linalg.cond(weighted_design)
            if rank == 3 and np.isfinite(condition) and condition <= max_condition:
                return float(coefficients[1] / scale), float(coefficients[2] / scale)
        if count == total:
            raise ValueError(
                "neighbor geometry is rank-deficient or lacks the required "
                f"{min_wells} distinct wells for a 2-D gradient"
            )
        count = min(total, max(count + 1, count * 2))


def predict_spatial_gradient(
    target, neighbors, n_local=1000, power=2.0, min_wells=3,
    min_distance=10.0, max_condition=1e10,
):
    """Predict post-PS TVT by integrating a local 2-D TopZ gradient.

    A local plane is fitted to the nearest training-well observations at each
    target-path segment midpoint. Its (gx, gy) gradient is projected onto the
    known horizontal displacement and integrated from the final observed
    TopZ anchor. Neighbor points are drawn from complete training wells.

    Parameters
    ----------
    target : pandas.DataFrame
        Held-out well with X, Y, MD, Z and a contiguous TVT_input prefix.
        A target TVT column is rejected to make truth leakage explicit.
    neighbors : iterable[pandas.DataFrame]
        Complete training wells with finite X, Y, MD, Z and TVT columns.
    n_local : int
        Initial maximum number of nearest observations used per local fit.
        The neighborhood expands if it lacks distinct wells or rank.
    power : float
        Inverse-distance weight exponent.
    min_wells : int
        Minimum number of distinct training wells in each local fit.
    min_distance : float
        Positive distance floor in coordinate units.
    max_condition : float
        Maximum accepted condition number for the weighted design matrix.
    """
    if "TVT" in target.columns:
        raise ValueError("target must not contain TVT truth")
    if isinstance(n_local, bool) or not isinstance(n_local, (int, np.integer)) or n_local < 3:
        raise ValueError("n_local must be an integer >= 3")
    if not np.isfinite(power) or power <= 0:
        raise ValueError("power must be finite and > 0")
    if isinstance(min_wells, bool) or not isinstance(min_wells, int) or min_wells < 3:
        raise ValueError("min_wells must be an integer >= 3")
    if not np.isfinite(min_distance) or min_distance <= 0:
        raise ValueError("min_distance must be finite and > 0")
    if not np.isfinite(max_condition) or max_condition <= 1:
        raise ValueError("max_condition must be finite and > 1")

    x = _finite(target, "X")
    y = _finite(target, "Y")
    md = _finite(target, "MD")
    z = _finite(target, "Z")
    if len(target) < 2 or not np.all(np.diff(md) > 0):
        raise ValueError("target MD must be strictly increasing with >=2 rows")
    tvt_input = target["TVT_input"].to_numpy(dtype=float)
    if np.isinf(tvt_input).any():
        raise ValueError("TVT_input must not contain +/-Inf")
    known = np.isfinite(tvt_input)
    if not known.any():
        raise ValueError("target has no observed TVT_input prefix")
    last = int(np.flatnonzero(known)[-1])
    if not np.array_equal(np.flatnonzero(known), np.arange(last + 1)):
        raise ValueError("TVT_input must be a contiguous known prefix")
    unknown = np.arange(last + 1, len(target), dtype=int)
    if not len(unknown):
        raise ValueError("target has no post-PS rows")

    training_wells = list(neighbors)
    if len(training_wells) < min_wells:
        raise ValueError(f"need at least {min_wells} training wells")

    point_parts, value_parts, label_parts = [], [], []
    for label, well in enumerate(training_wells):
        wx = _finite(well, "X")
        wy = _finite(well, "Y")
        wmd = _finite(well, "MD")
        wz = _finite(well, "Z")
        wtvt = _finite(well, "TVT")
        if len(well) < 2 or not np.all(np.diff(wmd) > 0):
            raise ValueError("neighbor MD must be strictly increasing with >=2 rows")
        point_parts.append(np.column_stack((wx, wy)))
        value_parts.append(wtvt + wz)
        label_parts.append(np.full(len(well), label, dtype=int))

    points = np.vstack(point_parts)
    topz = np.concatenate(value_parts)
    labels = np.concatenate(label_parts)
    if not np.isfinite(points).all() or not np.isfinite(topz).all():
        raise ValueError("training spatial observations must be finite")
    tree = cKDTree(points)

    prediction = np.empty(len(unknown), dtype=float)
    previous_x, previous_y = float(x[last]), float(y[last])
    previous_topz = float(tvt_input[last] + z[last])
    for output_index, row_index in enumerate(unknown):
        current_x, current_y = float(x[row_index]), float(y[row_index])
        midpoint = np.array([
            0.5 * (previous_x + current_x),
            0.5 * (previous_y + current_y),
        ])
        gx, gy = _fit_local_gradient(
            midpoint, points, topz, labels, tree, int(n_local),
            float(power), float(min_distance), min_wells, float(max_condition),
        )
        previous_topz += gx * (current_x - previous_x) + gy * (current_y - previous_y)
        prediction[output_index] = previous_topz - z[row_index]
        previous_x, previous_y = current_x, current_y

    if not np.isfinite(prediction).all():
        raise ValueError("spatial gradient model produced non-finite predictions")
    return prediction, unknown
