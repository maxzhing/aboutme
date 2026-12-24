"""The lab, fifth round: does a machine learn more when it can also read company reports? `python -m engine.lab_company`

THE PLAN, written down and committed before the first result was seen (December 24, 2026), after the fourth round (`engine/lab_learn.py`) passed nothing.

The machines of the fourth round only saw prices. Here they also get every clue that the analysts work out from SEC filings (sales, profit, debt, buybacks,
insider buys, customers and so on), each as it was public on that day. Filings start in 2009, so there are too few years to pick a favourite first.
That's why nothing is picked: every answer below is the average of all recipes, and there's no "best of".
  1. Training: the same three machines, each January again on all earlier months whose results were known. The first year they predict is 2013.
  2. Twins: a machine that only sees the price clues, on exactly the same days, and the analysts' votes from the starter kit.

THE PASS RULES
  A. TRADING. The 72 recipes of the fourth round, averaged, but with the new machine. They pass if in BOTH 2013 to November 2020 and 2021 to November 2026
     they end ahead of today's Rider AND the fund on at least 3 of 4 start days.
     The same for "half Rider, half machine" against today's idea: half Rider, half the 20 stocks with the best votes. It must also beat the fund.
  B. THE SHADOW BRAIN, which only predicts and never trades until it wins on 126 new live days. The new machine takes that place if its score for the next 3 months
     (0 is a coin flip) is above 0, above its price-only twin AND above the votes in BOTH periods, and above the best of 5 machines that learned from shuffled results.

73 recipes. These years have been looked at before with other recipes, so a pass is still only a past-data test. The live record is the real exam."""
import json
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import backtest, challenger, config, history, lab, lab_learn as L, pastfacts, rider, score

ERAS, FIRST_YEAR, LUCK = lab.ERAS[1:], 2013, 5
_m = {}


def market(k):
    if k not in _m:
        _m[k] = history.load(k)
        _m[k].book = pastfacts.book(_m[k])[0]
    return _m[k]


def day(args):
    """All clues of one day. The price clues come first."""
    k, t = args
    m = market(k)
    v = m.as_of(str(m.days[t]))
    with np.errstate(all="ignore"):
        ok = m.member[t] & m.live[t] & m.live[t - 252] & np.isfinite(rider.size_traded(v, t))
        by, zs, _ = score.analyst_scores(v, ok, only=backtest.WITH_FILINGS)
        prices = challenger.clues(v, ok, zs)
        votes = score.combine(by, config.kit()["votes"], ok)[0]
        year, now = v.f[t] / v.f[t - 252] - 1, rider.size_traded(v, t)
        heat = np.full(v.n, np.nan)
        for i in np.unique(m.industry[ok]):
            q = np.where(ok & (m.industry == i))[0]
            if i >= 0 and len(q) >= 3:
                heat[q] = np.average(year[q], weights=now[q])
        x = [np.nan_to_num(prices[c]) for c in sorted(prices)] + [np.nan_to_num(challenger.zrank(heat, ok, np.full(v.n, -1)))]
        company = [np.nan_to_num(zs[a][c]) for a in ("quality", "value", "growth", "owners", "ripple") for c in sorted(zs[a])]
        mid = np.where(np.isfinite(m.avg), m.avg, m.f)
        after = {}
        for h, n in L.SPAN.items():
            r = mid[t + 1 + n] / mid[t + 1] - 1 if t + 1 + n < len(m.days) else np.full(v.n, np.nan)
            good, y = ok & np.isfinite(r), np.full(v.n, np.nan)
            if good.sum() > 50:
                y[good] = np.argsort(np.argsort(r[good])) / (good.sum() - 1) - .5
            after[h] = y
    return str(m.days[t]), ok, np.stack(x + company, 1).astype("f4"), after, votes, len(x)


def skill(lines, get, h=3):
    """How well a score sorted the stocks by what came next: the average rank correlation, and its t over days that don't overlap."""
    from scipy.stats import spearmanr
    out = []
    for r in lines:
        s, y = get(r), r[3][h]
        q = np.isfinite(s) & np.isfinite(y)
        if q.sum() > 50:
            out.append(spearmanr(s[q], y[q])[0])
    x = np.array(out)
    return round(float(x.mean()), 4), round(float(x.mean() / x.std(ddof=1) * np.sqrt(len(x) / (4 * h))), 2)


def main():
    warnings.filterwarnings("ignore")
    t0 = time.time()
    say = lambda *a: print(*a, f"  ({time.time() - t0:.0f} s)", flush=True)
    mk = {k: market(k) for k in ("old", "new")}
    todo = []
    for k, m in mk.items():
        d = np.array([str(x) for x in m.days])
        months = np.array([x[:7] for x in d])
        for late in lab.LATE:
            e = np.where(months[1:] != months[:-1])[0] + late
            todo += [(k, late, int(t)) for t in e if t >= 273 and t + 1 < len(d) and d[t] >= "2010-01-01" and (k == "old" or d[t] > str(mk["old"].days[-1]))]
    with ProcessPoolExecutor(4) as pool:
        got = list(pool.map(day, [(k, t) for k, _, t in todo], chunksize=8))
    n = got[0][5]
    days = {k: np.array([str(x) for x in m.days]) for k, m in mk.items()}
    cut = lambda r, w: (r[0], r[1], r[2][:, :w], r[3])
    say(f"PAST-DATA TEST. {sum(int(r[1].sum()) for r in got):,} lines, {n} price clues and {got[0][2].shape[1] - n} company clues")

    def book(w):
        return [(days[k], [cut(r, w) for (q, _, _), r in zip(todo, got) if q == k]) for k in ("old", "new")]
    P = {name: [lab.prepare(mk[k], late, a, b) for late in lab.LATE] for name, k, a, b in ERAS}
    inside = {name: [r for (q, _, _), r in zip(todo, got) if q == k and a <= r[0] <= b and int(r[0][:4]) >= FIRST_YEAR] for name, k, a, b in ERAS}
    L.FIRST_YEAR = FIRST_YEAR

    def machine(w, rng=None):
        B = book(w)
        return {name: L.guesses(B, [(None, [cut(r, w) for r in inside[name]])], rng) for name in P}
    full = machine(None)
    say("The machine with company reports has learned")
    twin = machine(n)
    say("Its price-only twin has learned")
    here, out = lab.RECIPES.index(lab.TODAY), dict(tried=len(L.LEARNERS) + 1, eras={}, skill={})
    vote = {r[0]: r[4] for r in got}
    for name in P:
        rows = {k: [] for k in ("all 72 machines", "half Rider, half machine", "half Rider, half votes", "today's Rider", "the fund", "a random picker")}
        for p in P[name]:
            a, ride = L.held(p, full[name]).mean(0), lab.run(p, [lab.TODAY])[0]
            s = np.stack([np.where(p["size"][i] > 0, vote.get(d, np.full(p["ret"].shape[1], np.nan)), np.nan) for i, d in enumerate(p["days"][:-1])])
            order = np.argsort(np.where(np.isfinite(s), -s, np.inf), axis=1, kind="stable")
            hand = lab.one(s, order, np.isfinite(s).sum(1), p["size"], p["vol"], p["hot"], p["ret"], p["fund"], p["gate"][0], p["sector"].astype(np.int64), 0, 20, 0, 1, 0)
            for k, x in zip(rows, (a, (ride + a) / 2, (ride + hand) / 2, ride, p["fund"], lab.pool(p))):
                rows[k].append(x)
        out["eras"][name] = {k: L.money(x) for k, x in rows.items()}
        pick = lambda g: (lambda r: g[2, 3].get(r[0], np.full(len(r[1]), np.nan)))
        out["skill"][name] = {"with company reports": skill(inside[name], pick(full[name])), "prices only": skill(inside[name], pick(twin[name])), "the votes": skill(inside[name], lambda r: r[4])}
    luck = []
    for i in range(LUCK):
        g = machine(None, np.random.default_rng(20261225 + i))
        luck.append({name: skill(inside[name], lambda r: g[name][2, 3].get(r[0], np.full(len(r[1]), np.nan)))[0] for name in P})
    out["luck"] = luck
    e, k = out["eras"], out["skill"]
    wins = lambda who, others: all(sum(a > max(b) for a, b in zip(e[x][who], zip(*(e[x][o] for o in others)))) >= 3 for x in e)
    out["passes"] = {"A machine": wins("all 72 machines", ("today's Rider", "the fund")), "A half Rider, half machine": wins("half Rider, half machine", ("half Rider, half votes", "the fund")),
                     "B shadow brain": all(k[x]["with company reports"][0] > max(0, k[x]["prices only"][0], k[x]["the votes"][0], *(q[x] for q in luck)) for x in k)}
    for name in P:
        print(name)
        for a, x in e[name].items():
            print(f"   {a:<26} {x}")
        print(f"   score for the next 3 months (t): {k[name]}; learned from shuffled results: {[q[name] for q in luck]}")
    say("Passed:", out["passes"])
    config.data_dir("lab_company.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
