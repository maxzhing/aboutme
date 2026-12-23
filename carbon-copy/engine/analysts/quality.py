"""Quality: does the business make real money? Banks, insurers and REITs are judged on return on equity instead."""
import numpy as np


def signals(v, ok):
    if v.book is None:
        x = np.full(v.n, np.nan)
        return {k: (x, 1) for k in ("profit", "cash", "accruals", "margin", "debt")}
    g = lambda k: v.book.fact(v.syms, k)
    return {"profit": (g("gross_to_assets"), 1), "cash": (g("fcf_margin"), 1), "accruals": (-g("accruals"), 1),
            "margin": (g("margin_change"), 1), "debt": (-g("debt_to_income"), 1)}


def money(v):
    return np.array([v.sectors[s] in ("Financials", "Real Estate") if s >= 0 else False for s in v.sector])


def raw(v, values):
    """What a reason may quote. Money companies are judged on one number, so they only get a sentence about that one."""
    if v.book is None:
        return values
    m = money(v)
    return {k: np.where(m, np.nan, x) for k, x in values.items()} | {"return": np.where(m, v.book.fact(v.syms, "return_on_equity"), np.nan)}


def special(v, ok, z, zrank):
    """Two rules that aren't ranks: money companies use return on equity, and a company about to run out of cash is marked down hard."""
    if v.book is None:
        return z
    m = money(v)
    roe = zrank(np.where(m, v.book.fact(v.syms, "return_on_equity"), np.nan), ok & m, np.full(v.n, -1))
    for k in z:
        z[k] = np.where(m, roe, z[k])
    z["runway"] = np.where(v.book.fact(v.syms, "runway_quarters") < 4, -2.0, 0.0)
    return z
