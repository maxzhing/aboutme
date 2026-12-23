"""Trend: is the stock already winning, and how steadily?"""
import numpy as np


def signals(v, ok):
    t = v.t
    f = v.f
    beta, rest = v.beta_and_rest
    with np.errstate(all="ignore"):
        year = f[t - 21] / f[t - 252] - 1
        half = f[t - 21] / f[t - 126] - 1
        own = rest[:-21].sum(0) / rest[:-21].std(0)          # the 12-month move without the market, divided by its wobble
        high = f[t] / f[t - 251:t + 1].max(0)
        y = np.log(f[t - 125:t + 1])
        y = y - y.mean(0)
        tt = np.arange(126) - 62.5
        tt = tt / np.sqrt((tt ** 2).sum())
        smooth = (tt[:, None] * y).sum(0) / np.sqrt((y ** 2).sum(0))
        week = -(f[t] / f[t - 5] - 1)
    return {"year": (year, 3), "half": (half, 1), "own": (own, 1), "high": (high, 1), "smooth": (smooth, 1), "week": (week, .5)}
