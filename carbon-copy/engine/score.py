"""Steps 1 to 5 of the core algorithm: signals, analysts, the combined score, the wiggle and the edge."""
from dataclasses import dataclass, field

import numpy as np
from scipy.stats import norm, rankdata

from . import analysts


def zrank(x, ok, sector):
    """Rank the eligible stocks, turn the rank into a normal score, and take away the sector's average."""
    z = np.full(x.shape, np.nan)
    i = np.where(ok & np.isfinite(x))[0]
    if len(i) < 30:
        return z
    z[i] = norm.ppf((rankdata(x[i]) - .5) / len(i))
    for s in np.unique(sector[i]):
        q = i[sector[i] == s]
        if s >= 0 and len(q) >= 10:
            z[q] -= z[q].mean()
    return z


def standard(x):
    """Mean 0 and standard deviation 1."""
    i = np.isfinite(x)
    y = np.full(x.shape, np.nan)
    if i.sum() < 30 or x[i].std() < 1e-12:
        return y
    y[i] = (x[i] - x[i].mean()) / x[i].std()
    return y


def average(zs, weights, least=.5):
    """A signal that counts triple counts as three. Under half the weight means that the score is missing."""
    Z, w = np.stack(zs), np.array(weights, float)[:, None]
    has = np.isfinite(Z)
    d = (w * has).sum(0)
    with np.errstate(all="ignore"):
        a = np.where(has, Z, 0) * w
        a = a.sum(0) / d
    a[d < w.sum() * least] = np.nan
    a[d == 0] = np.nan
    return a


@dataclass
class Scores:
    day: str
    ok: np.ndarray
    score: np.ndarray                  # full score, for ranking
    vol: np.ndarray                    # yearly wiggle
    data_score: np.ndarray
    by: dict                           # analyst -> score from -3 to 3
    z: dict = field(default_factory=dict)      # analyst -> {signal: z}, kept for the reasons on a ticket and for training
    raw: dict = field(default_factory=dict)    # analyst -> {signal: value}


def analyst_scores(v, ok, only=None):
    by, zs, raws = {}, {}, {}
    for name, mod in analysts.ALL.items():
        if only and name not in only:
            continue
        sig = mod.signals(v, ok)
        z = {k: zrank(np.asarray(x, float), ok, v.sector) for k, (x, _) in sig.items()}
        w = [q for _, q in sig.values()]
        least = .5
        if hasattr(mod, "special"):
            z = mod.special(v, ok, z, zrank)
        if hasattr(mod, "needs"):
            least = mod.needs(len(w)) / sum(w)
        extra = [z.pop(k) for k in list(z) if k not in sig]
        a = average(list(z.values()), w, least)
        for e in extra:
            a = a + e
        by[name] = np.clip(standard(np.where(ok, a, np.nan)), -3, 3)
        zs[name], raws[name] = z, {k: x for k, (x, _) in sig.items()}
        if hasattr(mod, "raw"):
            raws[name] = mod.raw(v, raws[name])
    return by, zs, raws


def combine(by, votes, ok):
    """A missing analyst adds 0, and lowers the data score."""
    raw, data = np.zeros(len(ok)), np.zeros(len(ok))
    total = sum(votes.values()) or 1
    for name, s in by.items():
        has = np.isfinite(s)
        raw += votes.get(name, 0) / 100 * np.where(has, s, 0)
        data += votes.get(name, 0) / total * has
    return standard(np.where(ok & (data > 0), raw, np.nan)), np.where(ok, data, np.nan)


def score_all(v, cfg, votes, ok=None, only=None):
    ok = v.eligible(cfg) if ok is None else ok
    by, zs, raws = analyst_scores(v, ok, only)
    s, data = combine(by, votes, ok)
    return Scores(v.day, ok, s, v.vol(ok, cfg), data, by, zs, raws)
