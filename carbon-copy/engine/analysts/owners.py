"""Owners: what are the people closest to the company doing with their own money?"""
import numpy as np

from .value import market_value


def signals(v, ok):
    nan = np.full(v.n, np.nan)
    if v.book is None:
        return {"insiders": (nan, 1), "buybacks": (nan, 1), "shares": (nan, 3), "short": (nan, 1), "activist": (nan, 1)}
    b = v.book
    with np.errstate(all="ignore"):
        return {"insiders": (b.insider_buyers(v.syms, 90), 1), "buybacks": (b.fact(v.syms, "buybacks_ttm") / market_value(v), 1),
                "shares": (-b.share_growth(v.syms), 3), "short": (-b.short_interest(v.syms), 1), "activist": (b.activist(v.syms), 1)}
