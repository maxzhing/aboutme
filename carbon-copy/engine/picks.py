"""Step 8: the analysts' weekly picks."""
import numpy as np

from . import core, skeptic
from .odds import check, odds


def economy(v, ok, cfg):
    """Four warnings about the economy. Each one that is on moves money from the fund into cash. Missing data can't warn."""
    e = cfg["economy"]
    out = []
    if v.t >= 199:
        if v.spy[-1] < v.spy[-200:].mean():
            out.append("The S&P 500 fund is below its 200-day average")
        with np.errstate(all="ignore"):
            above = (v.f[-1] > v.f[-200:].mean(0))[ok & np.isfinite(v.f[-200:]).all(0)]
        if len(above) and above.mean() < e["breadth"]:
            out.append(f"Only {above.mean():.0%} of stocks are above their 200-day average")
    if v.hy is not None and len(v.hy) > 63 and v.hy[-1] - v.hy[-64] > e["spread_rise"]:
        out.append(f"The high-yield bond spread rose {v.hy[-1] - v.hy[-64]:.1f} points in 3 months")
    if v.vix is not None and v.vix[-1] > e["vix"]:
        out.append(f"The VIX is at {v.vix[-1]:.0f}")
    return out


def theme_matrix(v):
    names = sorted(v.themes)
    m = np.zeros((v.n, len(names)), bool)
    for j, k in enumerate(names):
        for s, part in v.themes[k].items():
            if s in v.at and part >= .25:
                m[v.at[s], j] = True
    return m, names


def decide(v, scores, trust, cfg, held, other, room, brake=None, warnings=(), max_active=None, use_skeptic=True, barred=()):
    """held and other: {sym: weight of the account}. room: how much of the account the analysts' half has.
    Returns targets {sym: weight}, the size factor and notes of each stock looked at, and the cash the economy reader wants."""
    a, d = cfg["account"], cfg["decisions"]
    n = v.n
    h, o = np.zeros(n), np.zeros(n)
    for s, w in held.items():
        if s in v.at:
            h[v.at[s]] = w
    for s, w in other.items():
        if s in v.at:
            o[v.at[s]] = w
    brake = brake or {}
    if brake.get("out"):
        return dict(targets={}, notes={}, order=[], cash=0.0)
    score = np.where(scores.ok, scores.score, np.nan)
    near = np.where((np.nan_to_num(score, nan=-9) >= d["enter_score"]) | (h > 0))[0]
    allowed, shrink, notes = np.zeros(n, bool), np.ones(n), {}
    chatter = v.book.crowd(v.syms)[1] if v.book is not None and v.book.has("crowd") else None
    for i in near:
        good, f, why = skeptic.review(v, scores, i, cfg, chatter) if use_skeptic else (True, 1.0, [])
        good = good and v.syms[i] not in barred                   # just sold in an emergency: not bought back the same morning
        allowed[i], shrink[i] = good, f * (.5 if brake.get("half") else 1.0)
        notes[v.syms[i]] = dict(allowed=bool(good), factor=float(f), notes=why)
    themes, _ = theme_matrix(v)
    sector = np.asarray(v.sector, np.int64)
    no_new = bool(brake.get("pause")) or len(warnings) >= cfg["economy"]["stop_buys_at"]
    target, order = core.pick(score, scores.vol, h, allowed, shrink, sector, themes, o, float(trust), float(room), float(d["main_horizon"]),
                              a["max_position"], max_active if max_active is not None else a["max_active"], a["max_sector"], a["max_theme"],
                              a["max_holdings"], a["min_position"], a["min_change"], a["kelly_fraction"], d["enter_score"],
                              d["exit_score"], d["min_edge"], d["held_head_start"], d["min_trust"], no_new)
    used = float(target.sum())
    cash = min(cfg["economy"]["step"] * len(warnings), max(0.0, room - used))
    return dict(targets={v.syms[i]: float(target[i]) for i in range(n) if target[i] > 0}, notes=notes,
                order=[v.syms[i] for i in order], cash=float(cash))


def ratios(score, trust, normal, cfg):
    """Buy, hold and sell chances for each horizon. trust and normal are keyed by horizon."""
    out = {}
    s = np.clip(score, -3, 3)
    for h, t in trust.items():
        nb, ns = normal[str(h)]["buy"], normal[str(h)]["sell"]
        out[h] = odds(t * s, nb, ns)
        if np.isfinite(out[h][0]).any():
            check(out[h][0], cfg["decisions"]["buy_alarm"])
    return out
