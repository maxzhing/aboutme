"""What the AI does while the market is open."""
import numpy as np


def moved(ref, now, prev, open_, hi, lo, fund):
    """How far the price is from something it can be compared with: yesterday's close, today's open, the middle of today's range, or the fund's own move."""
    if ref == 0:
        return now / prev - 1
    if ref == 1:
        return now / open_ - 1
    if ref == 2:
        return now / ((hi + lo) / 2) - 1
    return now / prev - 1 - fund


def first(how, side, x):
    """Which look buys: the first at which the move is far enough on the right side, or else the last. `how` counts in usual daily moves."""
    hit = how * side >= x
    hit = np.concatenate([hit[..., :-1], np.ones_like(hit[..., -1:])], -1)
    return hit.argmax(-1)
