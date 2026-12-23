"""Growth and surprises: did the business just do better than usual?"""
import numpy as np


def reaction(v, days=63):
    """Move beyond the market in the 3 days around the last report. Counts for 63 trading days, then it is stale."""
    out = np.full(v.n, np.nan)
    if v.book is None:
        return out
    last = v.book.report_day(v.syms)
    for i, d in enumerate(last):
        if d is None:
            continue
        k = int(np.searchsorted(v.days, d))
        if k > v.t or v.t - k > days or k < 2:
            continue
        e = min(k + 1, v.t)
        with np.errstate(all="ignore"):
            out[i] = v.f[e, i] / v.f[k - 2, i] - v.spy[e] / v.spy[k - 2]
    return out


def signals(v, ok):
    g = (lambda k: v.book.fact(v.syms, k)) if v.book is not None else (lambda k: np.full(v.n, np.nan))
    guide = v.book.guidance(v.syms) if v.book is not None else np.full(v.n, np.nan)
    return {"surprise": (g("eps_surprise"), 1), "sales": (g("sales_growth"), 1), "speeding": (g("sales_speedup"), 1),
            "reaction": (reaction(v), 1), "guidance": (guide, 1)}
