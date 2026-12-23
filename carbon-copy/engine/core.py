"""The formulas that turn skill into money. Compiled, and shared by the live engine, the time machine and the skill test,
so a test of one is a test of all three."""
import math

import numpy as np
from numba import njit


@njit(cache=True)
def raw_size(trust, score, vol, kelly, horizon):
    return max(0.0, kelly * trust * min(score, 3.0) / (vol * math.sqrt(horizon / 252.0)))


@njit(cache=True)
def edge_of(trust, score, vol, horizon):
    return trust * max(-3.0, min(score, 3.0)) * vol * math.sqrt(horizon / 252.0)


@njit(cache=True)
def trust_of(mean_ic, sd_ic, graded_days, horizon, prior_mean, prior_sd, sd_floor):
    """Start from the guess, and let evidence move it. Overlapping days are not separate evidence."""
    n = graded_days / horizon
    p0 = 1.0 / prior_sd ** 2
    p1 = n / max(sd_ic, sd_floor) ** 2
    trust = (prior_mean * p0 + mean_ic * p1) / (p0 + p1)
    sd = math.sqrt(1.0 / (p0 + p1))
    return trust, sd, 0.5 * math.erfc(-trust / sd / math.sqrt(2.0))


@njit(cache=True)
def pick(score, vol, held, allowed, shrink, sector, themes, other, trust, room, horizon,
         max_position, max_active, max_sector, max_theme, max_holdings, min_position, min_change,
         kelly, enter, exit_, min_edge, head, min_trust, no_new):
    """Targets for the analysts' half, as parts of the whole account.

    held: current weight of each stock in this half. other: weight the Rider already has in it.
    shrink: 1, 0.5 or 0.25 from the skeptic. sector: -1 when unknown. themes: stocks x themes, True or False.
    room: how much of the account this half really has. Returns the target weights and the order they were ranked in."""
    n = len(score)
    target = np.zeros(n)
    order = np.zeros(n, np.int64)
    if trust <= min_trust:
        return target, order[:0]
    rank = np.full(n, -np.inf)
    k = 0
    for i in range(n):
        if not np.isfinite(score[i]):
            continue
        if held[i] > 0:
            good = score[i] >= exit_
        else:
            good = (not no_new and allowed[i] and score[i] >= enter
                    and edge_of(trust, score[i], vol[i], horizon) >= min_edge)
        if good:
            rank[i] = score[i] + (head if held[i] > 0 else 0.0)
            k += 1
    order = np.argsort(-rank, kind="mergesort")[:min(k, max_holdings)]
    ns, nt = int(sector.max()) + 1 if n else 0, themes.shape[1]
    by_sector, by_theme = np.zeros(max(ns, 1)), np.zeros(max(nt, 1))
    for i in range(n):
        if other[i] > 0:
            if sector[i] >= 0:
                by_sector[sector[i]] += other[i]
            for j in range(nt):
                if themes[i, j]:
                    by_theme[j] += other[i]
    left = min(max_active, room)
    for i in order:
        x = min(raw_size(trust, score[i], vol[i], kelly, horizon), max_position) * shrink[i]
        x = min(x, max_position - other[i], left)
        kept = held[i] > 0 and (no_new or not allowed[i]) and x >= held[i]
        if kept:
            x = held[i]                                           # what stops a new buy also stops adding to an old one
        if sector[i] >= 0:
            x = min(x, max_sector - by_sector[sector[i]])
        for j in range(nt):
            if themes[i, j]:
                x = min(x, max_theme - by_theme[j])
        if x < min_position and not (kept and x >= held[i]):
            x = 0.0
        use = x
        if held[i] > 0 and x > 0 and abs(x - held[i]) < min_change:
            use = held[i]                     # too small a change to bother with
        target[i] = use
        left = max(0.0, left - use)
        if sector[i] >= 0:
            by_sector[sector[i]] += use
        for j in range(nt):
            if themes[i, j]:
                by_theme[j] += use
    return target, order
