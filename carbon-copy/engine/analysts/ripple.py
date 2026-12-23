"""Ripple: news reaches some companies late. Watch their customers, their industry's leaders and their competitors."""
import numpy as np

from .growth import reaction


def signals(v, ok):
    n = v.n
    cust, lead, peer = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    month, week = v.move(21), v.move(5)
    if v.book is not None:
        for sym, line in v.book.customers().items():
            i = v.at.get(sym)
            js = [(v.at[c], w) for c, w in line if c in v.at and np.isfinite(month[v.at[c]])]
            if i is not None and js:
                cust[i] = np.average([month[j] for j, _ in js], weights=[w for _, w in js])
    size = v.dollar_volume
    react = reaction(v, 30)
    for k in np.unique(v.industry[ok]):
        q = np.where(ok & (v.industry == k))[0]
        if k < 0 or len(q) < 5:
            continue
        top = q[np.argsort(-size[q])[:max(2, len(q) // 5)]]
        lead[q] = np.nanmean(week[top]) - week[q]
        told = q[np.isfinite(react[q])]
        if len(told) >= 2:                                    # competitors that already reported this season
            wait = q[~np.isfinite(react[q])]
            peer[wait] = react[told].mean()
    return {"customers": (cust, 1), "leaders": (lead, 1), "competitors": (peer, 1)}


def needs(count):
    """Most 10-Ks don't name a customer, so one of the three signals is enough here."""
    return 1
