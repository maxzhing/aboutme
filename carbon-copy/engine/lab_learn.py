"""The lab, fourth round: can it learn its way to a bigger lead? `python -m engine.lab_learn`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

Question 1: A MACHINE THAT LEARNS. The rules so far were written by people. Here a machine reads the same 23 price clues as the live shadow brain
(`challenger.clues`) plus how hot each stock's industry is, and learns from old results which mixes came before a rise.
  72 recipes: 3 machines (a straight-line one, 200 small decision trees, both averaged), trained on the next 1 or 3 months, holding the best 10, 20 or 40
  stocks, keeping a stock while it stays in the top 25% or not, and waiting in the fund when it is below 24 months ago or not.
  Every January it is trained again on ALL earlier months whose result was known by then, so it never sees the future. The first year it trades is 2004.
Question 2: SWITCHING. Of the 3,456 recipes of the first search, hold the 10, 50 or 200 that did best against a random picker over the last 3 years,
  5 years, or everything so far. 9 recipes, picked again every month.
Question 3: FOUR SMALL RIDERS. Today's Rider buys its whole list once a month, so a lucky or unlucky day decides a lot. Here it holds four lists,
  a week apart, a quarter of the money in each, and only one quarter changes each week. 1 recipe, day by day, through the live code (`rider.decide`).

Same stocks, dates, costs and 4 start days a month as `engine/lab.py`. The practice years are 2004 to 2012. Then ONE look at 2013 to November 2020 and
2021 to November 2026.

THE PASS RULES
  1 and 2: the best recipe of the practice years (by t of its monthly lead over a random picker), and all recipes of the question averaged, are the two
     candidates. One passes if in BOTH later periods it ends ahead of today's Rider AND of the fund on at least 3 of 4 start days.
  3: it passes if in BOTH later periods it ends no more than 2% behind the average of the four single Riders, AND its worst fall behind the fund is at
     least a tenth smaller than the four single Riders' average worst fall. It doesn't promise more money. It takes luck out.
  Luck check for question 1: the same machines learn from shuffled results, where nothing can be learned, 5 times. The real best has to beat all 5.
  What passes 1 or 2 first has to prove itself live as a shadow, next to the brain in charge. What passes 3 may go in directly, because it only spreads the
  same trades.

These later years have been looked at before with other recipes, so a pass is still only a past-data test. The live record is the real exam."""
import itertools
import json
import sys
import time
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from . import challenger, config, history, lab, rider

MACHINES, AHEAD, HOLD, KEEP, WAIT = ("line", "trees", "both"), (1, 3), (10, 20, 40), (0, 1), (0, 1)
LEARNERS = list(itertools.product(range(3), range(2), HOLD, KEEP, WAIT))
SWITCH = list(itertools.product((10, 50, 200), (36, 60, 0)))
ERAS = (("2004 to 2012", "old", "2003-12-01", "2012-12-31"), *lab.ERAS[1:])
FIRST_YEAR, ROOM, LUCK = 2004, 5, 5
SPAN = {1: 21, 3: 63}


# ---- question 1 -------------------------------------------------------------------------------------------------
def rows(m, late):
    """One line for every stock on every decision day: the clues, and what happened after (nan when it isn't known)."""
    k = np.array([str(d)[:7] for d in m.days])
    e = np.where(k[1:] != k[:-1])[0] + late
    e = e[(e >= 273) & (e + 1 < len(m.days))]
    mid = np.where(np.isfinite(m.avg), m.avg, m.f)

    def day(t):
        v = m.as_of(str(m.days[t]))
        ok = m.member[t] & m.live[t] & m.live[t - 252] & np.isfinite(rider.size_traded(v, t))
        z = challenger.clues(v, ok)
        year, now = v.f[t] / v.f[t - 252] - 1, rider.size_traded(v, t)
        heat = np.full(v.n, np.nan)
        for i in np.unique(m.industry[ok]):
            q = np.where(ok & (m.industry == i))[0]
            if i >= 0 and len(q) >= 3:
                heat[q] = np.average(year[q], weights=now[q])
        x = np.stack([np.nan_to_num(z[c]) for c in sorted(z)] + [np.nan_to_num(challenger.zrank(heat, ok, np.full(v.n, -1)))], 1)
        after = {}
        for h, n in SPAN.items():
            r = mid[t + 1 + n] / mid[t + 1] - 1 if t + 1 + n < len(m.days) else np.full(v.n, np.nan)
            good = ok & np.isfinite(r)
            y = np.full(v.n, np.nan)
            if good.sum() > 50:
                y[good] = np.argsort(np.argsort(r[good])) / (good.sum() - 1) - .5
            after[h] = y
        return str(m.days[t]), ok, x.astype("f4"), after
    with ThreadPoolExecutor(4) as pool, np.errstate(all="ignore"):
        return list(pool.map(day, e))


def known(m_days, day, h):
    """The day on which the result of a decision was public."""
    i = int(np.searchsorted(m_days, day)) + 1 + SPAN[h]
    return m_days[i] if i < len(m_days) else "9999"


def learn(book, h, year, rng=None):
    """Two machines trained on every line whose result was known before January 1 of `year`."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import Ridge
    X, y = [], []
    for days, lines in book:
        for d, ok, x, after in lines:
            if known(days, d, h) < f"{year}-01-01":
                q = ok & np.isfinite(after[h])
                X.append(x[q])
                y.append(after[h][q] if rng is None else rng.permutation(after[h][q]))
    X, y = np.concatenate(X), np.concatenate(y)
    line = Ridge(alpha=len(y) * .01).fit(X, y)
    trees = HistGradientBoostingRegressor(max_iter=200, learning_rate=.03, max_leaf_nodes=16, min_samples_leaf=2000, l2_regularization=50, random_state=0).fit(X, y)
    return line, trees


def guesses(book, wanted, rng=None):
    """{(machine, months ahead): {day: score of every stock}}, each made by the machine of that year."""
    out = {(a, h): {} for a in range(3) for h in SPAN}
    flat = [r for _, lines in wanted for r in lines]
    for h in SPAN:
        for year in range(FIRST_YEAR, max(int(d[:4]) for d, *_ in flat) + 1):
            todo = [r for r in flat if int(r[0][:4]) == year]
            if not todo:
                continue
            line, trees = learn(book, h, year, rng)
            for d, ok, x, _ in todo:
                a, b = np.full(len(ok), np.nan), np.full(len(ok), np.nan)
                a[ok], b[ok] = line.predict(x[ok]), trees.predict(x[ok])
                z = lambda s: (s - np.nanmean(s)) / (np.nanstd(s) + 1e-12)
                out[0, h][d], out[1, h][d], out[2, h][d] = a, b, z(a) + z(b)
    return out


def held(p, g):
    """The 72 recipes over one set of months. recipes x months."""
    out, none = np.zeros((len(LEARNERS), len(p["fund"]))), np.full(p["ret"].shape[1], np.nan)
    for a in range(3):
        for i, h in enumerate(SPAN):
            s = np.stack([np.where(p["size"][k] > 0, g[a, h].get(d, none), np.nan) for k, d in enumerate(p["days"][:-1])])
            order = np.argsort(np.where(np.isfinite(s), -s, np.inf), axis=1, kind="stable")
            for j, (b, u, n, keep, wait) in enumerate(LEARNERS):
                if (b, u) == (a, i):
                    out[j] = lab.one(s, order, np.isfinite(s).sum(1), p["size"], p["vol"], p["hot"], p["ret"], p["fund"], p["gate"][wait], p["sector"].astype(np.int64), 0, n, 0, keep, 0)
    return out


# ---- question 2 -------------------------------------------------------------------------------------------------
def switching(before, now, base_before, base_now):
    """For each month of `now`, the average of the recipes that led a random picker most steadily up to the month before."""
    r = np.concatenate([before, now], 1) if before is not None else now
    b = np.concatenate([base_before, base_now]) if before is not None else base_now
    lead, k = np.log1p(r) - np.log1p(b), r.shape[1] - now.shape[1]
    out = np.zeros((len(SWITCH), now.shape[1]))
    for j, (best, back) in enumerate(SWITCH):
        for g in range(now.shape[1]):
            past = lead[:, max(0, k + g - back) if back else 0:k + g]
            if past.shape[1] >= 24:
                t = past.mean(1) / (past.std(1) + 1e-9)
                out[j, g] = now[np.argsort(-t, kind="stable")[:best], g].mean()
            else:
                out[j, g] = b[k + g]
    return out


# ---- question 3 -------------------------------------------------------------------------------------------------
def riders(m, first, last, cfg):
    """Day by day: today's Rider from 4 start weeks, and one Rider that holds the 4 newest weekly lists at once. Also the fund."""
    t0, t1 = np.searchsorted(m.days.astype(str), first), np.searchsorted(m.days.astype(str), last, side="right") - 1
    weeks = np.arange(t0 - 15, t1, 5)
    mid = np.where(np.isfinite(m.avg), m.avg, m.f)

    def names(t):
        v = m.as_of(str(m.days[t]))
        r = rider.decide(v, m.member[t], cfg)
        w = np.zeros(m.f.shape[1])
        for p in r["picks"]:
            w[p["i"]] = 1 / (cfg["rider"]["industries"] + cfg["rider"]["winners"])
        return w
    with ThreadPoolExecutor(4) as pool, np.errstate(all="ignore"):
        lists = np.array(list(pool.map(names, weeks)))

    def walk(when, target, slot):
        """Buy the target at the next day's average price, then let it run. The rest sits in the fund."""
        own, fund, wealth, out, last_px = np.zeros(m.f.shape[1]), 0.0, 1.0, [], np.ones(m.f.shape[1])
        at, close_to = {int(t): w for t, w in zip(when, target)}, cfg["rider"]["min_change"] / cfg["rider"]["share"] * slot / single_slot
        at.setdefault(t0, target[np.where(when <= t0)[0][-1]])                    # on the first day: the newest list that existed by then
        for t in range(t0, t1):
            if t in at:
                px = np.where(np.isfinite(mid[t + 1]), mid[t + 1], last_px)
                was, spy = own * px, m.spy_avg[t + 1]
                now = was.sum() + fund * spy if t > t0 else 1.0
                want = np.where(np.isfinite(mid[t + 1]), at[t] * now, 0.0)         # a stock that is gone is sold at its last price
                want = np.where((was > 0) & (want > 0) & (np.abs(want - was) < close_to * now), was, want)
                rest = now - want.sum()
                cost = lab.SIDE * (np.abs(want - was).sum() + abs(rest - fund * spy))
                own, fund = want / px, (rest - cost) / spy
            last_px = np.where(np.isfinite(m.f[t + 1]), m.f[t + 1], last_px)
            wealth = float(own @ last_px) + fund * m.spy[t + 1]
            out.append(wealth)
        return np.array(out)
    single_slot = 1 / (cfg["rider"]["industries"] + cfg["rider"]["winners"])
    single = [walk(weeks[s::4], lists[s::4], single_slot) for s in range(4)]
    four = walk(weeks[3:], np.array([lists[i - 3:i + 1].mean(0) for i in range(3, len(weeks))]), single_slot / 4)
    return single, four, m.spy[t0 + 1:t1 + 1] / m.spy_avg[t0 + 1]


def behind(x, fund):
    """The worst fall of the lead over the fund."""
    r = x / fund
    return float((1 - r / np.maximum.accumulate(r)).max())


# ---- all of it ---------------------------------------------------------------------------------------------------
def money(r):
    return [round(float(20000 * np.prod(1 + x))) for x in r]


def verdict(rows_by_era, names):
    return {k: all(sum(a > max(b, c) for a, b, c in zip(e[k], e["today's Rider"], e["the fund"])) >= 3 for e in rows_by_era) for k in names}


def main():
    warnings.filterwarnings("ignore")
    t0, cfg = time.time(), config.load()
    say = lambda *a: print(*a, f"  ({time.time() - t0:.0f} s)", flush=True)
    mk = {k: history.load(k) for k in ("old", "new")}
    P = {name: [lab.prepare(mk[k], late, a, b) for late in lab.LATE] for name, k, a, b in ERAS}
    here = lab.RECIPES.index(lab.TODAY)
    out = dict(tried=len(LEARNERS) + len(SWITCH) + 1)
    base = {n: [lab.pool(p) for p in P[n]] for n in P}
    every = {n: [lab.run(p, lab.RECIPES) for p in P[n]] for n in P}
    say("PAST-DATA TEST. Data ready")

    lines = {k: [rows(m, late) for late in lab.LATE] for k, m in mk.items()}
    days = {k: np.array([str(d) for d in m.days]) for k, m in mk.items()}
    end = days["old"][-1]
    book = [(days["old"], r) for r in lines["old"]] + [(days["new"], [x for x in r if x[0] > end]) for r in lines["new"]]
    say(f"{sum(int(x[1].sum()) for _, r in book for x in r):,} lines to learn from")

    def machine(rng=None, eras=P):
        need = [(None, [x for r in lines[k] for x in r if a <= x[0] <= b and int(x[0][:4]) >= FIRST_YEAR]) for n, k, a, b in ERAS if n in eras]
        got = [guesses(book, [w], rng) for w in need]
        return {n: [held(p, g) for p in P[n]] for n, g in zip(eras, got)}
    learned = machine()
    say("The machines have learned")
    first = ERAS[0][0]
    score = lab.steady(learned[first], base[first])
    best = int(np.argmax(score))
    luck = [float(lab.steady(machine(np.random.default_rng(20261224 + i), {first: 0})[first], base[first]).max()) for i in range(int(sys.argv[1]) if len(sys.argv) > 1 else LUCK)]
    say(f"1. Best machine on the practice years: t {score[best]:.2f}, {dict(zip(('machine', 'ahead', 'hold', 'keep', 'wait'), (MACHINES[LEARNERS[best][0]], AHEAD[LEARNERS[best][1]], *LEARNERS[best][2:])))}. Best of 72 when nothing can be learned: {[round(x, 2) for x in luck]}")

    old = [lab.prepare(mk["old"], late, "2001-01-01", "2020-11-05") for late in lab.LATE]
    longer, pools = [lab.run(p, lab.RECIPES) for p in old], [lab.pool(p) for p in old]
    switched = {}
    for n, k, a, b in ERAS:
        switched[n] = []
        for i, p in enumerate(P[n]):
            known_before = [j for j, d in enumerate(old[i]["days"][1:]) if d <= p["days"][0]]
            switched[n].append(switching(longer[i][:, known_before], every[n][i], pools[i][known_before], base[n][i]))
    s2 = lab.steady(switched[first], base[first])
    best2 = int(np.argmax(s2))
    say(f"2. Best way to switch on the practice years: t {s2[best2]:.2f}, {SWITCH[best2]}")

    out["eras"] = {}
    for n in P:
        out["eras"][n] = {"the best machine": money(r[best] for r in learned[n]), "all 72 machines": money(r.mean(0) for r in learned[n]), "the best switcher": money(r[best2] for r in switched[n]),
                          "all 9 switchers": money(r.mean(0) for r in switched[n]), "today's Rider": money(r[here] for r in every[n]), "the fund": money(p["fund"] for p in P[n]), "a random picker": money(base[n])}
    later = [out["eras"][n] for n in list(P)[1:]]
    out["passes"] = verdict(later, ["the best machine", "all 72 machines", "the best switcher", "all 9 switchers"])
    out["luck"] = dict(real=round(float(score[best]), 2), shuffled=[round(x, 2) for x in luck])
    for k in ("the best machine", "all 72 machines"):
        out["passes"][k] = bool(out["passes"][k] and score[best] > max(luck))
    out["riders"], ok3 = {}, []
    for n, k, a, b in ERAS:
        single, four, fund = riders(mk[k], max(a, str(mk[k].days[330])), b, cfg)
        r = dict(four=round(20000 * four[-1]), single=[round(20000 * x[-1]) for x in single], fund=round(20000 * fund[-1]), behind_four=round(behind(four, fund), 3), behind_single=[round(behind(x, fund), 3) for x in single])
        out["riders"][n] = r
        ok3.append(r["four"] >= .98 * np.mean(r["single"]) and r["behind_four"] <= .9 * np.mean(r["behind_single"]))
    out["passes"]["four small Riders"] = bool(all(ok3[1:]))
    for n in P:
        print(n)
        for k, x in out["eras"][n].items():
            print(f"   {k:<20} {x}")
        print(f"   {'riders':<20} {out['riders'][n]}")
    say("Passed:", out["passes"])
    config.data_dir("lab_learn.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
