"""News: the news impulse from section 8. Only stocks whose news was read have a score."""
import numpy as np


def signals(v, ok):
    return {"impulse": (v.book.news_impulse(v.syms, v.days) if v.book is not None else np.full(v.n, np.nan), 1)}
