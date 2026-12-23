"""Candles: price patterns, each counted only on at least 1.5 times normal volume. Holds 0 votes at the start."""
import numpy as np

NEED = 85      # rows of prices the patterns look back over


def patterns(o, h, l, c, v):
    """One column of points per day, for the last 5 days. Same rules as the starter kit's candles()."""
    T, N = c.shape
    s = np.zeros((T, N))
    b = np.abs(c - o)
    up, dn = c > o, c < o

    def P(x, k):
        return np.vstack([np.full((k, N), np.nan), x[:-k]])
    av = np.full((T, N), np.nan)
    cs = np.nancumsum(np.nan_to_num(v), 0)
    av[20:] = (cs[20:] - cs[:-20]) / 20
    with np.errstate(all="ignore"):
        busy = v >= 1.5 * P(av, 1)
        r5 = c / P(c, 5) - 1
        us, ls = h - np.maximum(o, c), np.minimum(o, c) - l
        s += (P(dn * 1., 1) == 1) & up & (o <= P(c, 1)) & (c >= P(o, 1))                       # engulfing
        s -= 1. * ((P(up * 1., 1) == 1) & dn & (o >= P(c, 1)) & (c <= P(o, 1)))
        s += (ls >= 2 * b) & (us <= .5 * b) & (b > 0) & (P(r5, 1) < 0)                         # hammer
        s -= 1. * ((us >= 2 * b) & (ls <= .5 * b) & (b > 0) & (P(r5, 1) > 0))                  # shooting star
        s += (P(dn * 1., 2) == 1) & (P(b, 1) < .5 * P(b, 2)) & up & (c > (P(o, 2) + P(c, 2)) / 2)         # morning star
        s -= 1. * ((P(up * 1., 2) == 1) & (P(b, 1) < .5 * P(b, 2)) & dn & (c < (P(o, 2) + P(c, 2)) / 2))   # evening star
        s += (o > P(h, 1)) & (c > o)                                                           # gap that holds
        s -= 1. * ((o < P(l, 1)) & (c < o))
        ins = (P(h, 1) < P(h, 2)) & (P(l, 1) > P(l, 2))                                        # inside-day breakout
        s += ins & (c > P(h, 2))
        s -= 1. * (ins & (c < P(l, 2)))
        for t in range(max(55, T - 5), T):                                                     # new 55-day high or low
            w = c[t - 55:t]
            s[t] += c[t] > np.where(np.isfinite(w), w, -np.inf).max(0)
            s[t] -= 1. * (c[t] < np.where(np.isfinite(w), w, np.inf).min(0))
    return np.where(busy, s, 0.)[-5:]


def signals(v, ok):
    k = min(NEED, v.t + 1)
    return {"patterns": (patterns(v.o[-k:], v.h[-k:], v.l[-k:], v.f[-k:], v.v[-k:]).sum(0), 1)}
