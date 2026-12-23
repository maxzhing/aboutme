"""Crowd: how people who post feel, and whether there is suddenly too much noise."""
import numpy as np


def signals(v, ok):
    if v.book is None:
        x = np.full(v.n, np.nan)
        return {"mood": (x, 1), "chatter": (x, 1)}
    mood, chatter = v.book.crowd(v.syms)
    return {"mood": (mood, 1), "chatter": (np.where(np.isfinite(chatter), -(chatter > 3).astype(float), np.nan), 1)}
