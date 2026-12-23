"""The answer key: what happened next. Deciding code must never import this file, and a test checks that."""
import numpy as np
from scipy.stats import rankdata


def forward(m, t, h):
    """Result of buying at the next day's average price and holding h days, beyond the S&P 500 fund.
    A stock that stopped trading is graded at its last price."""
    if t + h >= len(m.days):
        return None
    with np.errstate(all="ignore"):
        start = np.where(np.isfinite(m.avg[t + 1]), m.avg[t + 1], m.f[t + 1])
        return m.f[t + h] / start - m.spy[t + h] / m.spy_avg[t + 1]


def ic(x, y, ok):
    """Rank correlation between scores and results."""
    i = ok & np.isfinite(x) & np.isfinite(y)
    if i.sum() < 30:
        return float("nan")
    a, b = rankdata(x[i]), rankdata(y[i])
    if a.std() == 0 or b.std() == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])
