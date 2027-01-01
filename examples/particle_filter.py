#!/usr/bin/env python3
"""Particle filter for TVT tracking: match horizontal-well GR to typewell GR.

API: pf_well(hw, tw, **params) -> (pred, indices)
"""
import numpy as np

DEFAULTS = dict(
    n_particles=2000, bin_size=8, sigma_step=0.15, jump_prob=0.01,
    jump_scale=8.0, init_spread=0.5, obs_sigma=0.6,
    calib_rows=300, smooth_gr=5, ess_frac=0.5, seed=0,
)


def _ma(x, w):
    x = np.asarray(x, dtype=float)
    if w <= 1:
        return x.copy()
    if len(x) == 0:
        return x.copy()
    w = min(int(w), len(x))
    fill = np.nanmean(x)
    if not np.isfinite(fill):
        raise ValueError("cannot smooth an all-NaN array")
    return np.convolve(np.nan_to_num(x, nan=fill), np.ones(w) / w, mode="same")


def _z(x, mu, sd):
    return (x - mu) / (sd if sd > 1e-9 else 1.0)


def pf_well(hw, tw, **kw):
    """Predict post-PS TVT and return predictions with their source row indices."""
    p = {**DEFAULTS, **kw}
    unknown = set(p).difference(DEFAULTS)
    if unknown:
        raise ValueError(f"Unknown particle-filter parameters: {sorted(unknown)}")

    for name in ("n_particles", "bin_size", "calib_rows", "smooth_gr", "seed"):
        if isinstance(p[name], bool) or not isinstance(p[name], (int, np.integer)):
            raise ValueError(f"{name} must be an integer")
    if min(p["n_particles"], p["bin_size"], p["calib_rows"], p["smooth_gr"]) < 1:
        raise ValueError("n_particles, bin_size, calib_rows, and smooth_gr must be >= 1")
    for name in ("sigma_step", "jump_prob", "jump_scale", "init_spread", "obs_sigma", "ess_frac"):
        if not np.isfinite(p[name]):
            raise ValueError(f"{name} must be finite")
    if p["sigma_step"] < 0 or p["jump_scale"] < 0 or p["init_spread"] < 0:
        raise ValueError("sigma_step, jump_scale, and init_spread must be >= 0")
    if not 0 <= p["jump_prob"] <= 1 or not 0 < p["ess_frac"] <= 1 or p["obs_sigma"] <= 0:
        raise ValueError("jump_prob must be in [0,1], ess_frac in (0,1], obs_sigma > 0")

    if not {"TVT_input", "GR"}.issubset(hw.columns):
        raise ValueError("horizontal well requires TVT_input and GR columns")
    if not {"TVT", "GR"}.issubset(tw.columns):
        raise ValueError("typewell requires TVT and GR columns")

    known = hw["TVT_input"].notna().to_numpy()
    if not known.any():
        raise ValueError("no known TVT_input rows")
    ev = np.flatnonzero(~known)
    if len(ev) == 0:
        return np.array([], dtype=float), ev

    last_i = np.flatnonzero(known)[-1]
    last_tvt = float(hw["TVT_input"].iloc[last_i])
    tw = tw.dropna(subset=["TVT", "GR"]).sort_values("TVT")
    tw_t = tw["TVT"].to_numpy(dtype=float)
    tw_g_raw = tw["GR"].to_numpy(dtype=float)
    if (
        len(tw_t) < 2
        or not np.isfinite(tw_t).all()
        or not np.isfinite(tw_g_raw).all()
        or not np.all(np.diff(tw_t) > 0)
    ):
        raise ValueError("typewell TVT/GR must be finite, contain >=2 rows, and TVT must increase")

    hw_gr = hw["GR"].to_numpy(dtype=float)
    if not np.isfinite(hw_gr).all():
        raise ValueError("horizontal-well GR must be finite")

    tw_g = _ma(tw_g_raw, 3)
    gr = _ma(hw_gr, p["smooth_gr"])
    k_idx = np.flatnonzero(known)[-p["calib_rows"]:]
    vis_tvt = hw["TVT_input"].to_numpy(dtype=float)[k_idx]
    tw_at_vis = np.interp(vis_tvt, tw_t, tw_g)
    hw_vis = gr[k_idx]
    mu_t, sd_t = float(np.mean(tw_at_vis)), float(np.std(tw_at_vis))
    mu_h, sd_h = float(np.mean(hw_vis)), float(np.std(hw_vis))
    tw_z = _z(tw_g, mu_t, sd_t)
    hw_z = _z(gr, mu_h, sd_h)

    tail = vis_tvt[-50:]
    drift = float(np.polyfit(np.arange(len(tail)), tail, 1)[0]) if len(tail) >= 10 else 0.0

    n = int(p["n_particles"])
    rng = np.random.default_rng(p["seed"])
    x = last_tvt + rng.normal(0, p["init_spread"], n)
    w = np.full(n, 1.0 / n)
    bin_size = int(p["bin_size"])
    out = np.full(len(ev), np.nan)

    pos = 0
    while pos < len(ev):
        rows = ev[pos:pos + bin_size]
        m = len(rows)
        x += rng.normal(drift * m, p["sigma_step"] * np.sqrt(m), n)
        jumps = rng.random(n) < p["jump_prob"]
        x += jumps * rng.normal(0, p["jump_scale"], n)

        obs = float(np.mean(hw_z[rows]))
        pred_g = np.interp(x, tw_t, tw_z)
        log_likelihood = -0.5 * ((obs - pred_g) / p["obs_sigma"]) ** 2
        log_likelihood -= np.max(log_likelihood)
        w *= np.exp(log_likelihood)
        total = w.sum()
        w = w / total if total > 0 and np.isfinite(total) else np.full(n, 1.0 / n)
        out[pos:pos + m] = np.sum(w * x)

        if 1.0 / np.sum(w ** 2) < p["ess_frac"] * n:
            u = (rng.random() + np.arange(n)) / n
            idx = np.searchsorted(np.cumsum(w), u)
            idx = np.clip(idx, 0, n - 1)
            x = x[idx]
            w.fill(1.0 / n)
        pos += m

    if not np.isfinite(out).all():
        raise ValueError("particle filter produced non-finite predictions")
    return out, ev
