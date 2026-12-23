"""Boom radar: the theme score from section 9, by how much of the company is in the theme."""
import numpy as np


def signals(v, ok):
    if v.book is None or not v.book.stages():
        return {"theme": (np.full(v.n, np.nan), 1)}
    from ..themes import STAGE_SCORE
    out = np.zeros(v.n)
    for name, stage in v.book.stages().items():
        for sym, part in v.themes.get(name, {}).items():
            if sym in v.at:
                out[v.at[sym]] += STAGE_SCORE[stage] * part
    return {"theme": (out, 1)}
