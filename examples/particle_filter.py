#!/usr/bin/env python3
"""Particle filter + optional FFBSi smoothing for TVT tracking.

API:
    pf_well(hw, tw, smooth=True, **params) -> (pred, indices)

The state is TVT at each GR-observation bin. The forward filter uses a
random-walk/drift motion model with rare jump component and a Gaussian GR
likelihood. With smooth=True, FFBSi samples trajectories backward from the
stored filtering distributions to produce a fixed-interval smoothed estimate.
"""
import numpy as np

DEFAULTS = dict(
    n_particles=2000,
    bin_size=8,
    sigma_step=0.15,
    jump_prob=0.01,
    jump_scale=8.0,
    init_spread=0.5,
    obs_sigma=0.6,
    calib_rows=300,
    smooth_gr=5,
    ess_frac=0.5,
    seed=0,
    n_traj=200,
)


def _ma(x, window):
    """Centered moving average for finite reference signals."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("moving-average reference signal must be finite and one-dimensional")
    if len(x) == 0 or window <= 1:
        return x.copy()
    window = min(int(window), len(x))
    return np.convolve(x, np.ones(window) / window, mode="same")


def _causal_ma_finite(x, window):
    """Trailing finite-only mean; preserves missing rows and never looks ahead."""
    x = np.asarray(x, dtype=float)
    if x.ndim != 1:
        raise ValueError("moving-average input must be one-dimensional")
    if len(x) == 0 or window <= 1:
        return x.copy()
    finite = np.isfinite(x)
    values = np.where(finite, x, 0.0)
    sums = np.r_[0.0, np.cumsum(values)]
    counts = np.r_[0, np.cumsum(finite.astype(np.int64))]
    ends = np.arange(1, len(x) + 1)
    starts = np.maximum(0, ends - int(window))
    window_sums = sums[ends] - sums[starts]
    window_counts = counts[ends] - counts[starts]
    out = np.full(len(x), np.nan, dtype=float)
    valid = finite & (window_counts > 0)
    out[valid] = window_sums[valid] / window_counts[valid]
    return out


def _z(x, mean, std):
    return (x - mean) / (std if std > 1e-9 else 1.0)


def _log_normal_pdf(delta, sigma):
    sigma = max(float(sigma), 1e-12)
    return -0.5 * (delta / sigma) ** 2 - np.log(sigma) - 0.5 * np.log(2.0 * np.pi)


def _log_transition(x_next, x_prev, mean_step, sigma, jump_prob, jump_scale):
    """Log p(x_next | x_prev) for the Gaussian/no-jump + jump mixture."""
    delta = x_next[:, None] - x_prev[None, :] - mean_step
    log_base = _log_normal_pdf(delta, sigma)
    if jump_prob <= 0.0 or jump_scale <= 0.0:
        return log_base
    log_jump = _log_normal_pdf(delta, np.sqrt(sigma ** 2 + jump_scale ** 2))
    return np.logaddexp(
        np.log1p(-jump_prob) + log_base,
        np.log(jump_prob) + log_jump,
    )


def _validate_params(params):
    integer_names = ("n_particles", "bin_size", "calib_rows", "smooth_gr", "seed", "n_traj")
    for name in integer_names:
        value = params[name]
        if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)):
            raise ValueError(f"{name} must be an integer")
    for name in ("n_particles", "bin_size", "calib_rows", "smooth_gr", "n_traj"):
        if params[name] < 1:
            raise ValueError(f"{name} must be >= 1")
    for name in ("sigma_step", "jump_prob", "jump_scale", "init_spread", "obs_sigma", "ess_frac"):
        if not np.isfinite(params[name]):
            raise ValueError(f"{name} must be finite")
    if params["sigma_step"] <= 0 or params["obs_sigma"] <= 0:
        raise ValueError("sigma_step and obs_sigma must be > 0")
    if params["jump_scale"] < 0 or params["init_spread"] < 0:
        raise ValueError("jump_scale and init_spread must be >= 0")
    if not 0 <= params["jump_prob"] <= 1:
        raise ValueError("jump_prob must be in [0, 1]")
    if not 0 < params["ess_frac"] <= 1:
        raise ValueError("ess_frac must be in (0, 1]")


def pf_well(hw, tw, smooth=True, **kw):
    """Return post-PS TVT estimates and original row indices.

    smooth=False returns causal filtering means. smooth=True (default) returns
    FFBSi fixed-interval smoothed means, which use observations from the full
    evaluation interval and are therefore non-causal.
    """
    params = {**DEFAULTS, **kw}
    unknown = set(params).difference(DEFAULTS)
    if unknown:
        raise ValueError(f"Unknown particle-filter parameters: {sorted(unknown)}")
    if not isinstance(smooth, (bool, np.bool_)):
        raise ValueError("smooth must be boolean")
    _validate_params(params)

    if not {"TVT_input", "GR"}.issubset(hw.columns):
        raise ValueError("horizontal well requires TVT_input and GR columns")
    if not {"TVT", "GR"}.issubset(tw.columns):
        raise ValueError("typewell requires TVT and GR columns")

    tvt_input = hw["TVT_input"].to_numpy(dtype=float)
    if np.isinf(tvt_input).any():
        raise ValueError("TVT_input must not contain +/-Inf")
    known = ~np.isnan(tvt_input)
    if not known.any():
        raise ValueError("no known TVT_input rows")
    last_known_index = int(np.flatnonzero(known)[-1])
    if not known[:last_known_index + 1].all():
        raise ValueError("TVT_input must be a contiguous known prefix followed by missing rows")
    ev = np.flatnonzero(~known)
    if len(ev) == 0:
        return np.array([], dtype=float), ev

    last_i = last_known_index
    last_tvt = float(tvt_input[last_i])
    if not np.isfinite(last_tvt):
        raise ValueError("last known TVT_input must be finite")

    typewell_values = tw[["TVT", "GR"]].to_numpy(dtype=float)
    if not np.isfinite(typewell_values).all():
        raise ValueError("typewell TVT/GR must contain only finite values")
    typewell = tw.sort_values("TVT")
    tw_t = typewell["TVT"].to_numpy(dtype=float)
    tw_gr_raw = typewell["GR"].to_numpy(dtype=float)
    if (len(tw_t) < 2 or not np.all(np.diff(tw_t) > 0)):
        raise ValueError("typewell TVT/GR must be finite, have >=2 rows, and TVT must strictly increase")

    hw_gr = hw["GR"].to_numpy(dtype=float)
    if np.isinf(hw_gr).any():
        raise ValueError("horizontal-well GR must not contain +/-Inf")
    if not np.isfinite(hw_gr[:last_i + 1]).all():
        raise ValueError("visible pre-PS horizontal-well GR must be finite for calibration")

    tw_gr = _ma(tw_gr_raw, 3)
    gr = _causal_ma_finite(hw_gr, params["smooth_gr"])
    # A missing current observation stays missing; prior samples must not
    # manufacture a likelihood update at this row.
    known_idx = np.flatnonzero(known)[-params["calib_rows"]:]
    visible_tvt = tvt_input[known_idx]
    if not np.isfinite(visible_tvt).all():
        raise ValueError("known TVT_input values must be finite")
    typewell_visible_gr = np.interp(visible_tvt, tw_t, tw_gr)
    horizontal_visible_gr = gr[known_idx]

    tw_mean, tw_std = float(np.mean(typewell_visible_gr)), float(np.std(typewell_visible_gr))
    hw_mean, hw_std = float(np.mean(horizontal_visible_gr)), float(np.std(horizontal_visible_gr))
    tw_z = _z(tw_gr, tw_mean, tw_std)
    hw_z = _z(gr, hw_mean, hw_std)

    tail = visible_tvt[-50:]
    drift = (float(np.polyfit(np.arange(len(tail)), tail, 1)[0])
             if len(tail) >= 10 else 0.0)

    n = int(params["n_particles"])
    bin_size = int(params["bin_size"])
    sigma_step = float(params["sigma_step"])
    jump_prob = float(params["jump_prob"])
    jump_scale = float(params["jump_scale"])
    rng = np.random.default_rng(params["seed"])
    particles = last_tvt + rng.normal(0.0, params["init_spread"], n)
    weights = np.full(n, 1.0 / n)
    bins = [ev[i:i + bin_size] for i in range(0, len(ev), bin_size)]

    # Store post-observation filtering particles and weights before resampling.
    filtered_particles, filtered_weights = [], []
    transition_sigmas, transition_means = [], []
    filtered_means = np.empty(len(bins), dtype=float)

    for t, rows in enumerate(bins):
        m = len(rows)
        motion_sigma = sigma_step * np.sqrt(m)
        mean_step = drift * m
        transition_means.append(mean_step)
        transition_sigmas.append(motion_sigma)

        particles = particles + rng.normal(mean_step, motion_sigma, n)
        if jump_prob > 0 and jump_scale > 0:
            jumps = rng.random(n) < jump_prob
            particles = particles + jumps * rng.normal(0.0, jump_scale, n)

        observed = hw_z[rows]
        observed = observed[np.isfinite(observed)]
        if observed.size:
            observation = float(np.mean(observed))
            predicted_gr = np.interp(particles, tw_t, tw_z)
            log_likelihood = -0.5 * ((observation - predicted_gr) / params["obs_sigma"]) ** 2
            log_likelihood -= np.max(log_likelihood)
            weights *= np.exp(log_likelihood)
            total = float(weights.sum())
            if total <= 0 or not np.isfinite(total):
                weights.fill(1.0 / n)
            else:
                weights /= total
        # An all-missing observation bin contributes no likelihood update.
        # The state still propagates under the motion model.

        filtered_particles.append(particles.copy())
        filtered_weights.append(weights.copy())
        filtered_means[t] = float(np.sum(weights * particles))

        ess = 1.0 / float(np.sum(weights ** 2))
        if ess < params["ess_frac"] * n:
            positions = (rng.random() + np.arange(n)) / n
            ancestors = np.searchsorted(np.cumsum(weights), positions)
            ancestors = np.clip(ancestors, 0, n - 1)
            particles = particles[ancestors]
            weights.fill(1.0 / n)

    if not smooth:
        bin_estimates = filtered_means
    else:
        # FFBSi: sample terminal states, then sample each predecessor from
        # filtering_weight * transition_density(next_state | predecessor).
        n_traj = int(params["n_traj"])
        n_bins = len(bins)
        trajectories = np.empty((n_traj, n_bins), dtype=float)
        terminal_indices = rng.choice(n, size=n_traj, p=filtered_weights[-1])
        trajectories[:, -1] = filtered_particles[-1][terminal_indices]

        for t in range(n_bins - 2, -1, -1):
            next_bin_rows = len(bins[t + 1])
            log_transition = _log_transition(
                trajectories[:, t + 1],
                filtered_particles[t],
                transition_means[t + 1],
                transition_sigmas[t + 1],
                jump_prob,
                jump_scale,
            )
            log_backward = log_transition + np.log(np.maximum(filtered_weights[t], 1e-300))[None, :]
            log_backward -= np.max(log_backward, axis=1, keepdims=True)
            backward_weights = np.exp(log_backward)
            normalizers = backward_weights.sum(axis=1, keepdims=True)
            backward_weights /= np.maximum(normalizers, 1e-300)
            cdf = np.cumsum(backward_weights, axis=1)
            uniforms = rng.random((n_traj, 1))
            selected = np.sum(cdf < uniforms, axis=1)
            selected = np.minimum(selected, n - 1)
            trajectories[:, t] = filtered_particles[t][selected]

        bin_estimates = trajectories.mean(axis=0)

    out = np.empty(len(ev), dtype=float)
    pos = 0
    for rows, estimate in zip(bins, bin_estimates):
        out[pos:pos + len(rows)] = estimate
        pos += len(rows)

    if not np.isfinite(out).all():
        raise ValueError("particle filter produced non-finite predictions")
    return out, ev
