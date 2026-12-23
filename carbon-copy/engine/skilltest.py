"""`carbon skilltest`: fake markets where the true skill is known, run through the real pick, size, cost and trust code.
If an AI with no skill looks good here, something is peeking at the future."""
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numba import njit

from . import config, core

STOCKS, DAYS, STEP, STYLES = 800, 756, 5, 6
HALF_LIFE = 60                   # days for a score to fade by half
TILT = .29                      # how much the score leans on each hidden style, set so the IC swings by about 0.12
STYLE_PART = .065                # part of a stock's own movement that comes from each style
RANK_FIX = 1.055                 # rank correlations read a little lower than plain ones, so plant a little more
LEVELS = (0.0, .02, .04, .06)
REFERENCE = {0.0: (45, 39, -2, .010), .02: (51, 50, 6, .019), .04: (63, 70, 17, .029), .06: (71, 82, 27, .037)}


@njit(cache=True)
def _ranks(x):
    r = np.empty(len(x))
    r[np.argsort(x)] = np.arange(len(x))
    return r


@njit(cache=True)
def market(seed, skill, side=1.0):
    """One fake market. side=-1 gives its mirror image: every hidden draw flipped, so pairs of runs cancel the luck in the measured skill. Returns daily stock returns, the market's returns, the scores and each stock's yearly wiggle."""
    np.random.seed(seed)
    N, T, K = STOCKS, DAYS, STYLES
    vol = np.empty(N)
    for i in range(N):
        vol[i] = min(.80, max(.18, math.exp(math.log(.30) + .38 * np.random.standard_normal())))
    phi = .5 ** (1 / HALF_LIFE)
    push = math.sqrt(1 - phi * phi)
    k = RANK_FIX * skill * math.sqrt(63) / ((1 - phi ** 63) / (1 - phi))
    load, own = side * np.random.standard_normal((N, K)), side * np.random.standard_normal(N)
    own_part = math.sqrt(1 - K * TILT ** 2)
    noise_part = math.sqrt(1 - K * STYLE_PART)
    R, M, S = np.zeros((T, N)), np.zeros(T), np.zeros((T, N))
    for t in range(T):
        if t:
            M[t] = .08 / 252 + .16 / math.sqrt(252) * np.random.standard_t(5) / math.sqrt(5 / 3)
            style = side * np.random.standard_normal(K) * math.sqrt(STYLE_PART)
            for i in range(N):
                x = k * S[t - 1, i] + noise_part * np.random.standard_t(5) / math.sqrt(5 / 3)
                for j in range(K):
                    x += load[i, j] * style[j]
                R[t, i] = max(-.6, M[t] + vol[i] / math.sqrt(252) * x)
        for i in range(N):
            own[i] = phi * own[i] + push * side * np.random.standard_normal()
            s = own_part * own[i]
            for j in range(K):
                load[i, j] = phi * load[i, j] + push * side * np.random.standard_normal()
                s += TILT * load[i, j]
            S[t, i] = s
        S[t] = (S[t] - S[t].mean()) / S[t].std()
    return R, M, S, vol


@njit(cache=True)
def play(R, M, S, vol, g):
    """The practice account on one fake market. Decides on a close, trades at the next day's average price."""
    (max_position, max_active, max_holdings, min_position, min_change, kelly, enter, exit_, min_edge, head, min_trust, cost,
     fund_cost, prior_mean, prior_sd, floor, cap) = g
    T, N = R.shape
    held, fund, V, F = np.zeros(N), 1.0, np.ones(T), np.ones(T)          # money in each stock, and in the fund
    yes, ones, none = np.ones(N, np.bool_), np.ones(N), np.zeros(N)
    sector, themes = np.full(N, -1), np.zeros((N, 0), np.bool_)
    ics, at = np.zeros(T), np.zeros(T, np.int64)
    n_ic, trust, biggest, trades = 0, prior_mean, 0.0, 0
    target = np.full(N, -1.0)
    trusts = np.zeros(T)
    move = np.minimum(vol * math.sqrt(1.3) / math.sqrt(252), cap)
    for t in range(1, T):
        half = np.sqrt(np.maximum(1 + R[t], .01))                        # the average price sits halfway through the day's move
        fund_half = math.sqrt(1 + M[t])
        if target[0] >= 0:
            base = V[t - 1]
            held *= half
            fund *= fund_half
            for i in range(N):                                           # sells first
                cur = held[i] / half[i] / base
                if held[i] > 0 and target[i] < cur - 1e-12:
                    out = held[i] * (1.0 if target[i] == 0 else 1 - target[i] / cur)
                    held[i] -= out
                    fund += out * (1 - cost) * (1 - fund_cost)
                    trades += 1
            for i in range(N):
                cur = held[i] / half[i] / base
                if target[i] > cur + 1e-12 and half[i] <= 1 + move[i]:   # above the skip price nothing is bought
                    usd = min((target[i] - cur) * base, fund)
                    fund -= usd
                    held[i] += usd * (1 - fund_cost) / (1 + cost)
                    biggest = max(biggest, usd / base)
                    trades += 1
            held *= (1 + R[t]) / half
            fund *= (1 + M[t]) / fund_half
            target[:] = -1.0
        else:
            held *= 1 + R[t]
            fund *= 1 + M[t]
        V[t] = held.sum() + fund
        F[t] = F[t - 1] * (1 + M[t])
        if t % STEP == 0:
            if t >= 63 + STEP:                                           # grade the prediction made 63 days ago
                p = t - 63
                res = np.ones(N)
                for d in range(p + 1, t + 1):
                    res *= 1 + R[d]
                a, b = _ranks(S[p]), _ranks((res - F[t] / F[p]) / vol)
                ics[n_ic] = np.corrcoef(a, b)[0, 1]
                at[n_ic] = p
                n_ic += 1
            if (t // STEP) % 4 == 0 and n_ic > 1:
                x = ics[:n_ic]
                trust = core.trust_of(x.mean(), x.std(), n_ic * STEP, 63, prior_mean, prior_sd, floor)[0]
            w = held / V[t]
            tg, _ = core.pick(S[t], vol, w, yes, ones, sector, themes, none, trust, 1.0, 63.0, max_position, max_active, 9.0, 9.0,
                              int(max_holdings), min_position, min_change, kelly, enter, exit_, min_edge, head, min_trust, False)
            target[:] = tg
        trusts[t] = trust
    return V, F, ics[:n_ic], trust, biggest, trades


def settings(cfg):
    a, d, k = cfg["account"], cfg["decisions"], cfg["trust"]
    return (a["max_position"], .80, 12.0, a["min_position"], a["min_change"], a["kelly_fraction"], d["enter_score"], d["exit_score"],
            d["min_edge"], d["held_head_start"], d["min_trust"], a["cost_per_side"], a["fund_cost"], k["prior_mean"], k["prior_sd"],
            k["ic_sd_floor"], a["skip_move_cap"])


def one(args):
    seed, skill, g = args
    R, M, S, vol = market(seed // 2, skill, 1.0 if seed % 2 else -1.0)
    V, F, ics, trust, biggest, trades = play(R, M, S, vol, g)
    lead = V / F - 1
    apart = ics[::13]                                                    # windows that don't overlap
    return lead[252], lead[-1], ics.mean(), apart.std(), trust, biggest, trades


def run(cfg=None, runs=200, levels=LEVELS, quiet=False):
    cfg = cfg or config.load()
    g = settings(cfg)
    one((0, 0.0, g))                                                     # compile once before the workers start
    out = {}
    with ProcessPoolExecutor(min(os.cpu_count() or 1, 8)) as pool:
        for q in levels:
            x = np.array(list(pool.map(one, [(s, q, g) for s in range(runs)], chunksize=8)))
            out[q] = dict(runs=runs, ahead_1y=float((x[:, 0] > 0).mean()), ahead_3y=float((x[:, 1] > 0).mean()), lead_3y=float(x[:, 1].mean()),
                          measured_ic=float(x[:, 2].mean()), ic_swing=float(x[:, 3].mean()), trust=float(x[:, 4].mean()),
                          biggest=float(x[:, 5].max()), trades_a_month=float(x[:, 6].mean() / 36))
            if not quiet:
                r, ref = out[q], REFERENCE.get(q)
                print(f"  planted {q:.2f} | measured {r['measured_ic']:+.4f} (swing {r['ic_swing']:.2f}) | ahead after 1 year {r['ahead_1y']:.0%}, "
                      f"3 years {r['ahead_3y']:.0%} | average lead {r['lead_3y']:+.1%} | trust {r['trust']:.3f} | biggest trade {r['biggest']:.1%}"
                      + (f"   [reference {ref[0]}%, {ref[1]}%, {ref[2]:+d}%, {ref[3]:.3f}]" if ref else ""), flush=True)
    return out


def verdict(out):
    """The pass rules from section 17. Returns what failed."""
    bad = [f"planted {q} but measured {r['measured_ic']:.4f}" for q, r in out.items() if abs(r["measured_ic"] - q) > .006]
    a, b = out.get(0.0), out.get(.04)
    if a and not -.07 <= a["lead_3y"] <= .03:
        bad.append(f"no skill has an average lead of {a['lead_3y']:+.1%}")
    if a and a["trust"] >= .014:
        bad.append(f"no skill ends with trust {a['trust']:.3f}")
    if b and b["ahead_3y"] < .60:
        bad.append(f"0.04 skill is ahead in only {b['ahead_3y']:.0%} of runs")
    if b and b["trust"] <= .024:
        bad.append(f"0.04 skill ends with trust {b['trust']:.3f}")
    if max(r["biggest"] for r in out.values()) < .095:
        bad.append("the biggest trade never reached 9.5% of the account")
    return bad
