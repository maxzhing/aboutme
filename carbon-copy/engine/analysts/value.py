"""Value: how much business do you get for each dollar?"""
import numpy as np


def market_value(v):
    """Price people really saw x shares outstanding, with splits since the count put right."""
    if v.book is None:
        return np.full(v.n, np.nan)
    mv = v.raw_last * v.book.shares_now(v.syms)
    with np.errstate(all="ignore"):                           # a company worth under 1.5% of its sales is really a price and a share count of different kinds, like Berkshire's
        return np.where(mv < .015 * v.book.fact(v.syms, "sales_ttm"), np.nan, mv)


def signals(v, ok):
    nan = np.full(v.n, np.nan)
    if v.book is None:
        return {k: (nan, 1) for k in ("earnings", "cash", "sales", "history")}
    g = lambda k: v.book.fact(v.syms, k)
    mv = market_value(v)
    with np.errstate(all="ignore"):
        ev = mv + np.nan_to_num(g("debt")) - np.nan_to_num(g("cash"))
        ps = mv / g("sales_ttm")
        old = v.book.old_price_to_sales(v)
        return {"earnings": (g("earnings_ttm") / mv, 1), "cash": (g("fcf_ttm") / mv, 1),
                "sales": (np.where(ev > 0, g("sales_ttm") / ev, np.nan), 1), "history": (-np.log(ps / old), 1)}
