"""The lab, thirty-third round: buy once, sell once. `python -m engine.lab_keep`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. The analysts look at their stocks every Saturday. On December 23 the live AI bought Eli Lilly, Mastercard, Simon Property and Veeva. Three trading days later it ordered to sell them again (72% of
Mastercard), not because they had got bad, but because "a surer stock needed the money". The old tests show the same: 5 to 8 trades a month for half of the account, the middle stock was held for 6 to 8 weeks,
and only 1 sale in 50 came from a bad score. But the scores are meant for 3 months. Each trade costs 0.10%, so this eats 0.8% to 1.3% of their half in a year, and somebody who copies the AI does all of it by hand.

THE RULE. Two things change, only for the analysts' half:
  1. What is held keeps its size. Nothing is added to it, and nothing is taken away because the formula likes another size this week. The limits for one stock, one sector and one theme still cut it, and so does
     the brake after a big fall. The skeptic's warnings speak against buying, so they don't halve what is held any more.
  2. A new stock only takes the place of a held one if its score is at least 1.5 points better. Today half a point is enough.
Everything that sells a bad stock stays: a score under 0.25, an emergency, the brakes.

HOW THIS RULE WAS CHOSEN. Twelve calmer rules were compared without looking at any profit, only at how many trades they make, what those cost, and how good the scores are that the money sits in. By the
program's own formula for what a score should bring, this one came out best in all three periods:
                          trades a month      cost a year, of their half      the money's average score
  today                   8.4   6.1   5.0       1.32%   0.88%   0.84%            2.90   2.67   2.62
  this rule               2.5   2.5   1.2       0.40%   0.39%   0.18%            2.67   2.39   2.32
  never swap at all       0.9   1.3   0.5       0.13%   0.19%   0.07%            2.27   2.02   1.96
So it should bring about 0.6% a year more in their half, which is 0.3% in all of long term. That's little, and a test with 8 stocks can't see it: a few lucky ones move that number by several percent.

THE EXAM. The whole long-term program of today with the list of about 1,750 stocks that it really uses, on the data of round thirty-two: April 2012 to 2016, 2017 to November 2020, 2021 to November 2026.
Everything runs 4 times: it decides on the last trading day of the week, like the live AI, or one, two or three trading days earlier. Every number below is the middle of the 4. Both rules run in two sizes:
  real      up to 8 stocks with up to 10% each, like the live AI
  slices    the same rule with five times as many stocks that are five times as small, so up to 40 with up to 2% each. One lucky stock counts much less there, so the difference between the two rules shows better.

THE PASS RULE. It goes in if ALL of this is true:
  1. in slices, their half grows more in a year than with today's rule, over the three periods in a row,
  2. in slices, it ends higher in at least 2 of the 3 periods,
  3. with the real 8 stocks it grows at most 1% a year less than with today's rule,
  4. with the real 8 stocks it never falls more than 3 points further behind the fund than with today's rule,
  5. with the real 8 stocks there are at most half as many trades.
If one of them is false, everything stays as it is. One try.

Rules 3 and 4 only look for harm. Luck alone moves those two numbers by about that much.

A pass means the same with far fewer trades. It doesn't prove that the AI beats the fund. The live record is the real exam.

THE RESULT (December 26, 2026, one try): FAILED, 3 of the 5 parts. Everything stays as it is.
                                                          today's rule      buy once, sell once    the fund
  1. in slices, their half, a year since April 2012            11.0%              11.9%              13.1%      true
  2. in slices, $1 in their half, period by period      1.92 1.33 1.80      1.92 1.32 1.97     1.75 1.68 2.01      false, ahead in the last period only, and a hair behind in the other two
  3. real, their half, a year                                  14.2%              13.0%                         false, 1.1% a year less
  4. real, the furthest behind the fund                        33.2%              37.6%                         false
  5. real, trades a month                                        6.2                2.1                         true
All of long term made 14.1% a year with the new rule and 14.7% with today's. None of this can be told from luck: once against today is -1.1% a year with the real 8 stocks, give or take 3.0%, and +0.9% in
slices, give or take 1.6%.
WHAT ELSE IT SHOWED, counted afterwards. With today's rule the analysts' half was ahead of the fund by 1.0% a year with 8 stocks, give or take 3.5%. With 40 stocks that are five times as small, where one lucky
pick counts less, it was 1.8% a year BEHIND, give or take 2.2%, and behind on all four days of the week. So the small lead with 8 stocks may well be luck."""
import json
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numba import njit

from . import backtest, config, core, lab_list as LL

HEAD, SLICE = 1.5, 5
RULES, SIZES = ("today", "once"), ("real", "slices")
LESS, DEEPER, FEWER = .01, .03, .5                              # the pass rule's numbers 3, 4 and 5
PLAIN = core.pick


@njit(cache=True)
def keep(score, vol, held, allowed, shrink, sector, themes, other, trust, room, horizon,
         max_position, max_active, max_sector, max_theme, max_holdings, min_position, min_change,
         kelly, enter, exit_, min_edge, head, min_trust, no_new, brake):
    """core.pick, but what is held keeps its size. `brake`: the analysts' half fell so far that it runs with half sizes."""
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
                    and core.edge_of(trust, score[i], vol[i], horizon) >= min_edge)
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
        most = max_position - other[i]
        if sector[i] >= 0:
            most = min(most, max_sector - by_sector[sector[i]])
        for j in range(nt):
            if themes[i, j]:
                most = min(most, max_theme - by_theme[j])
        x = min(core.raw_size(trust, score[i], vol[i], kelly, horizon), max_position) * shrink[i]
        if held[i] > 0:
            if brake:
                most = min(most, x)
            x = held[i] if held[i] - most < min_change else max(most, 0.0)      # only a limit or the brake makes it smaller
            if x - left >= min_change:
                x = 0.0                                                         # better ones took its place
        else:
            x = min(x, most, left)
        if x < min_position and x != held[i]:
            x = 0.0
        target[i] = x
        left = max(0.0, left - x)
        if sector[i] >= 0:
            by_sector[sector[i]] += x
        for j in range(nt):
            if themes[i, j]:
                by_theme[j] += x
    return target, order


class Once(LL.Weeks):
    """The program of round thirty-two with one of the two rules. It counts what the analysts order."""

    def __init__(self, *a, once=False, **k):
        super().__init__(*a, **k)
        self.once, self.ordered = once, 0

    def decide(self, t, monthly):
        brake = bool(self.acc["long"]["halves"]["analysts"]["brake"].get("half"))
        core.pick = (lambda *a: keep(*a, brake)) if self.once else PLAIN
        try:
            super().decide(t, monthly)
        finally:
            core.pick = PLAIN

    def orders(self, k, half, *a):
        n = len(self.open[k])
        super().orders(k, half, *a)
        self.ordered += len(self.open[k]) - n if half == "analysts" else 0


def settings(rule, size):
    cfg = config.load()
    a, d = cfg["account"], cfg["decisions"]
    if rule == "once":
        d["held_head_start"] = HEAD
    if size == "slices":
        a.update({k: a[k] / SLICE for k in ("max_position", "min_position", "min_change", "kelly_fraction")}, max_holdings=a["max_holdings"] * SLICE)
    return cfg


def run(args):
    (name, which, first, last), late = args
    m, _ = LL.market(which, first, last)
    known, out = {}, {}
    for size in SIZES:
        for rule in RULES:
            r = Once(m, settings(rule, size), config.kit()["votes"], backtest.WITH_FILINGS, pickers=1, late=late, known=known, once=rule == "once").run(first, last)
            line = r.rows["long"]
            out[f"{size} {rule}"] = dict(half=[q["sides"]["analysts"] / 100 for q in line], fund=[q["fund"] / 100 for q in line], all=[q["ai"] / 100 for q in line], orders=r.ordered)
    return name, late, out


def judge(got):
    """got: {period: {late: {"size rule": result}}}. Everything is the middle of the 4 runs."""
    mid, names, lates = lambda x: float(np.median(x)), list(got), list(next(iter(got.values())))
    out = {}
    for v in next(iter(got[names[0]].values())):
        half, fund, whole = ([LL.chain([got[n][k][v][q] for n in names]) for k in lates] for q in ("half", "fund", "all"))
        years = (len(half[0]) - 1) / 252
        out[v] = dict(a_year=mid([h[-1] ** (1 / years) - 1 for h in half]), fund_a_year=mid([f[-1] ** (1 / years) - 1 for f in fund]), whole_a_year=mid([w[-1] ** (1 / years) - 1 for w in whole]),
                      ends={n: mid([got[n][k][v]["half"][-1] for k in lates]) for n in names}, behind=mid([LL.behind(h, f) for h, f in zip(half, fund)]),
                      orders_a_month=mid([sum(got[n][k][v]["orders"] for n in names) / years / 12 for k in lates]))
    a, b, x, y = out["slices today"], out["slices once"], out["real today"], out["real once"]
    rule = {"in slices: grows more a year": b["a_year"] > a["a_year"], "in slices: ahead in 2 of 3 periods": sum(b["ends"][n] > a["ends"][n] for n in names) >= 2,
            "real: at most 1% a year less": y["a_year"] >= x["a_year"] - LESS, "real: not much further behind the fund": y["behind"] <= x["behind"] + DEEPER,
            "real: at most half the trades": y["orders_a_month"] <= FEWER * x["orders_a_month"]}
    for size in SIZES:                                          # how sure the difference is. That decides nothing
        d = [np.diff(np.log(LL.chain([got[n][k][f"{size} once"]["half"] for n in names]) / LL.chain([got[n][k][f"{size} today"]["half"] for n in names]))) for k in lates]
        out[f"{size}: once against today"] = dict(a_year=mid([x.mean() * 252 for x in d]), luck=mid([x.std() * np.sqrt(252) / np.sqrt(len(x) / 252) for x in d]))
    return out | dict(rule=rule, passed=all(rule.values()))


def main():
    t0, got = time.time(), {}
    print("PAST-DATA TEST", flush=True)
    with ProcessPoolExecutor(3) as pool:
        for name, late, r in pool.map(run, [(e, k) for e in LL.ERAS for k in LL.LATE]):
            got.setdefault(name, {})[late] = r
            print(f"{name:<18} {late} days early   " + "   ".join(f"{v}: x{x['half'][-1]:.2f}, {x['orders']} orders" for v, x in r.items()) + f"   fund x{r['real today']['fund'][-1]:.2f}", flush=True)
    out = judge(got)
    for v, x in out.items():
        print(v, x)
    print("PASSED" if out["passed"] else "FAILED", f"({time.time() - t0:.0f} s)")
    (config.data_dir("lab") / "keep.json").write_text(json.dumps(dict(verdict=out, runs=got), default=float))


if __name__ == "__main__":
    main()
