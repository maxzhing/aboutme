"""The lab, thirty-fourth round: the biggest good ideas first. `python -m engine.lab_big`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. Rounds thirty-two and thirty-three said two things about the analysts. They put the about 1,750 stocks in a better order than a coin flip, in all three periods (0.024, 0.026 and 0.058, with a t of 1.5,
1.3 and 2.6). But nothing of it arrives: with 40 stocks their half was 1.8% a year behind the fund. The reason may be the list. Since 2021 the middle one of their stocks stood at place 613 by dollars traded, so
it was a small company, and the average stock of the list was 0.9% behind the fund in 3 months. The fund is mostly the biggest companies. So a good idea among the small ones first has to make up for being small.

THE RULE. One thing changes: who comes first. A stock still needs a score of 1.75 to be bought, and 1.25 to keep its place. But among all of these the ones with the most dollars traded over the last 63 days
come first, and not the ones with the highest score. (The Rider has always done it like this.) A stock that is held with a lower score than 1.25 comes after all of them. Sizes, limits, costs, the skeptic and
the day of the decision stay as they are.

WHAT WAS COUNTED BEFORE, without looking at any profit (2012 to 2016 | 2021 to 2026): the middle stock's place by dollars traded goes from 199 | 613 to 22 | 12, the average score of the money from 2.90 | 2.62 to
2.16 | 1.92, the trades a month from 8.4 | 5.0 to 7.5 | 3.1. A lower score also means a smaller part, so the stocks take 87% | 69% of their half and not 97% | 83%. The rest waits in the fund.

THE DANGER. Big companies did better than small ones in all these years. So any rule that likes big companies looks good here, without any skill. That's why there is exam B, and why the years from 2001 to 2012 are in
exam A, when the small ones did better.

EXAM A. The whole long-term program with both rules, in the two sizes of round thirty-three: the real 8 stocks, and slices (40 stocks that are five times as small, so one lucky pick counts less). Everything runs
4 times, on four days of the week, and every number is the middle of the 4. Four periods: January 2001 to March 2012, with the price clues only, because there are no company reports for all of them, and the
three periods of round thirty-two. This exact question is new on all of them, but round thirty-two asked a cousin of it: only S&P 500 companies for the analysts. That failed, with more money in the first period and less
in the other two. So this is the second try at "bigger companies for the analysts", and a pass has to be read like that.

EXAM B. 200 made-up analysts who know nothing. Every week they give the same scores as the real ones, but to other companies, and they change their minds as slowly as the real ones. They follow the same new rule, so
they like big companies just as much. What the real ones do better can only come from their scores. This runs in a small copy of the analysts' half: the same rule, trades once a week at the next day's average
price, but without the skeptic, the Rider's stocks, the economy reader and costs, for the real ones and the made-up ones. (Counted before: the made-up ones trade up to a third more. With costs that would flatter
the real ones.)

THE PASS RULE. It goes in if ALL of this is true:
  1. in slices, their half grows more in a year than the fund, over the three periods since April 2012 in a row,
  2. in slices, it ends higher than with today's rule in at least 3 of the 4 periods,
  3. in slices, the real analysts do better than 90% of the made-up ones, over the three periods since April 2012 in a row,
  4. with the real 8 stocks it grows at most 1% a year less than with today's rule since April 2012,
  5. with the real 8 stocks it never falls more than 3 points further behind the fund than with today's rule since April 2012.
If one of them is false, everything stays as it is. One try.

WHAT HAPPENS THEN. A pass changes the order in `core.pick` from the next Saturday on, and every number of long term that the app shows gets measured again. It's still only a past-data test.

THE RESULT (December 26, 2026, one try): FAILED, 4 of the 5 parts. Everything stays as it is.
                                                          today's order         the biggest first       the fund
  1. in slices, their half, a year since April 2012            11.0%                  12.4%               13.1%              false
  2. in slices, $1 in their half in the four periods    2.34 1.92 1.33 1.80    1.82 1.90 1.53 1.83    1.32 1.75 1.68 2.01    false, ahead in 2 of 4
  3. in slices, made-up analysts that did worse             197 of 200             197 of 200                                true
  4. real, their half, a year                                  14.2%                   7.1%               13.1%              false
  5. real, the furthest behind the fund                        33.2%                  59.9%                                  false
WHAT ELSE IT SHOWED. The analysts do seem to know something: with today's order they did better than 197 of the 200 made-up ones with 40 stocks, and better than 190 with 8. But it only makes up for the list that they pick
from. In the small copy, without costs and safety parts, their picks made 14.2% a year with 40 stocks, the middle made-up analyst 9.5%, and the fund 13.1%. Costs are about 1% a year, so nothing is left of the lead.
A MISTAKE, found and corrected the same afternoon. The first version of this result said 18.1% a year for their bare picks. That was wrong. A stock that's kept keeps its size, so the targets can add up to a little more than
100%. The real program then runs out of money for the last buy. The small copy paid itself the extra out of nothing, 2% to 5% a year, for the real analysts and the made-up ones. Round thirty-five found it, because it compared
the small copy with the real program. Now both agree, and `test_money_never_comes_from_nothing` watches over it. Exam A uses the real program and was never touched by it, and the verdict is the same."""
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from numba import njit
from scipy.stats import norm, rankdata

from . import backtest, config, core, history, lab_keep as K, lab_list as LL, lab_wide as W, rider
from .market import Market

EARLY = ("2001 to Mar 2012", "early", "2001-01-02", "2012-03-30")
RULES, MADE_UP, BEATS, LESS, DEEPER = ("today", "big"), 200, .90, .01, .03
LAGS = (1, 2, 4, 8, 13, 26, 52)                                 # weeks


@njit(cache=True)
def big(score, vol, held, allowed, shrink, sector, themes, other, trust, room, horizon,
        max_position, max_active, max_sector, max_theme, max_holdings, min_position, min_change,
        kelly, enter, exit_, min_edge, head, min_trust, no_new, place):
    """core.pick with another order. `place`: 0 to 1, the stock with the most dollars traded has 1."""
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
            s = score[i] + (head if held[i] > 0 else 0.0)
            rank[i] = 100.0 + place[i] if s >= enter else s     # the only line that's different: good ideas stand in line by their size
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
        x = min(core.raw_size(trust, score[i], vol[i], kelly, horizon), max_position) * shrink[i]
        x = min(x, max_position - other[i], left)
        kept = held[i] > 0 and (no_new or not allowed[i]) and x >= held[i]
        if kept:
            x = held[i]
        if sector[i] >= 0:
            x = min(x, max_sector - by_sector[sector[i]])
        for j in range(nt):
            if themes[i, j]:
                x = min(x, max_theme - by_theme[j])
        if x < min_position and not (kept and x >= held[i]):
            x = 0.0
        use = x
        if held[i] > 0 and x > 0 and abs(x - held[i]) < min_change:
            use = held[i]
        target[i] = use
        left = max(0.0, left - use)
        if sector[i] >= 0:
            by_sector[sector[i]] += use
        for j in range(nt):
            if themes[i, j]:
                by_theme[j] += use
    return target, order


def places(m, t):
    """0 to 1 for each stock, by the dollars traded in the 63 days up to day t"""
    x = np.nan_to_num(rider.size_traded(m, t))
    return (rankdata(x, "ordinal") - 1) / max(1, len(x) - 1)


# ---- exam A: the whole program ------------------------------------------------------------------------------------
class Big(LL.Weeks):
    """The program of round thirty-two with one of the two rules. It writes down what the analysts knew at each decision, for exam B."""

    def __init__(self, *a, first=False, **k):
        super().__init__(*a, **k)
        self.first, self.trusts, self.ordered = first, [], 0

    def decide(self, t, monthly):
        if self.first:
            place = places(self.m, t)
            core.pick = lambda *a: big(*a, place)
        try:
            super().decide(t, monthly)
        finally:
            core.pick = K.PLAIN
        self.trusts.append(self.trust[63]["trust"])

    def orders(self, k, half, *a):
        n = len(self.open[k])
        super().orders(k, half, *a)
        self.ordered += len(self.open[k]) - n if half == "analysts" else 0


def early(first, last):
    """The years before there were company reports for everybody: only prices, and again the 1,750 most traded stocks of each day"""
    m = W.market("old")
    long = W.places(m) <= LL.SIZE
    a, b = max(0, m.index(first) - LL.BEFORE), min(len(m.days), m.index(last) + LL.AHEAD + 2)
    keep = np.where(long[a:b].any(0))[0]
    names = [m.syms[j].lower() for j in keep]
    dear = np.nan_to_num(LL.seen(names, m.days, LL.paid("old", names, m.days, m.c[:, keep], {})))[a:b] > config.load()["universe"]["min_price"]
    cut = lambda x: x[a:b][:, keep]
    vix = {r["DATE"]: float(r["CLOSE"]) for r in csv.DictReader(open(os.path.join(history.folder(), "vix.csv")))}
    return Market(m.days[a:b], [m.syms[j] for j in keep], cut(m.o), cut(m.h), cut(m.l), cut(m.c), cut(m.v), cut(m.c), cut(m.dv), m.spy[a:b], m.spy_avg[a:b], sector=m.sector[keep], sectors=m.sectors,
                  industry=m.industry[keep], industries=m.industries, member=cut(long) & dear, vix=np.array([vix.get(str(d), np.nan) for d in m.days[a:b]]), raw_known=False)


def notebook(which, late):
    return config.data_dir("lab") / f"big_{which}_{late}.npz"


def write_down(m, r, last, file):
    """What the analysts said at each decision, and what every stock did until the next one. The last decision can be on the last day, and nothing happens after that, so it's left out."""
    said = [(p, s, x) for (p, s), x in zip(r.preds, r.trusts) if p < last]
    t = np.array([p for p, _, _ in said])
    mid = np.where(np.isfinite(m.avg), m.avg, m.f)
    a, end = mid[t + 1], np.vstack([mid[t[1:] + 1], m.f[last:last + 1]])
    with np.errstate(all="ignore"):
        move = np.nan_to_num(end / a - 1)
    np.savez(file, score=np.stack([np.where(s.ok, s.score, np.nan) for _, s, _ in said]), vol=np.stack([s.vol for _, s, _ in said]), place=np.stack([places(m, p) for p in t]), trust=np.array([x for _, _, x in said], float),
             sector=np.asarray(m.sector), move=move, fund=np.r_[m.spy_avg[t[1:] + 1], m.spy[last]] / m.spy_avg[t + 1] - 1)


def run(args):
    (name, which, first, last), late, k = args
    m = early(first, last) if which == "early" else LL.market(which, first, last)[0]
    known, out = {}, {}
    for size in K.SIZES:
        for rule in RULES:
            r = Big(m, K.settings("today", size), config.kit()["votes"], backtest.PRICE_ONLY if which == "early" else backtest.WITH_FILINGS, pickers=1, late=late, known=known, first=rule == "big").run(first, last)
            line = r.rows["long"]
            out[f"{size} {rule}"] = dict(half=[q["sides"]["analysts"] / 100 for q in line], fund=[q["fund"] / 100 for q in line], all=[q["ai"] / 100 for q in line], orders=r.ordered)
    if which != "early":
        write_down(m, r, m.index(last), notebook(k, late))
    return name, late, out


# ---- exam B: analysts who know nothing ----------------------------------------------------------------------------
def habits(score):
    """How slowly the analysts change their minds: how alike their scores are 1 to 52 weeks apart, as three parts: one that never changes, a slow one and a fast one.
    Returns (part that never changes, slow part, how much of the slow one is left after a week, the same for the fast one)."""
    z = np.full(score.shape, np.nan)
    for g, x in enumerate(score):
        i = np.where(np.isfinite(x))[0]
        z[g, i] = norm.ppf((rankdata(x[i]) - .5) / max(1, len(i)))
    alike = []
    for k in LAGS:
        c = [np.corrcoef(a[q], b[q])[0, 1] for a, b in zip(z[:-k], z[k:]) if (q := np.isfinite(a) & np.isfinite(b)).sum() > 30]
        alike.append(np.mean(c))
    k, best = np.array(LAGS), (np.inf, None)
    for never in np.arange(0, .61, .05):
        for slow in np.arange(0, 1.001 - never, .05):
            for p in (.9, .93, .95, .97, .98, .99):
                for q in (0, .3, .5, .7, .8):
                    off = ((never + slow * p ** k + (1 - never - slow) * q ** k - alike) ** 2).sum()
                    best = min(best, (off, (float(never), float(slow), p, q)))
    return best[1], alike


def made_up(score, habit, seed):
    """The scores of an analyst who knows nothing: every week the same scores as the real ones, given to other companies, with the same habit of changing them slowly"""
    r, (never, slow, p, q) = np.random.default_rng(seed), habit
    G, N = score.shape
    out, base, x, y = np.full((G, N), np.nan), r.standard_normal(N), r.standard_normal(N), r.standard_normal(N)
    for g in range(G):
        if g:
            x, y = p * x + np.sqrt(1 - p * p) * r.standard_normal(N), q * y + np.sqrt(1 - q * q) * r.standard_normal(N)
        i = np.where(np.isfinite(score[g]))[0]
        z = np.sqrt(never) * base[i] + np.sqrt(slow) * x[i] + np.sqrt(max(0, 1 - never - slow)) * y[i]
        out[g, i[np.argsort(z, kind="stable")]] = np.sort(score[g, i])
    return out


@njit(cache=True)
def play(score, vol, place, sector, trust, move, fund, first, rule, cost, fund_cost):
    """What a dollar in the analysts' half becomes. `rule` holds the numbers of core.pick as parts of this half. Returns the result and how much was traded."""
    G, N = score.shape
    (max_position, max_sector, max_holdings, min_position, min_change, kelly, enter, exit_, min_edge, head, min_trust) = rule
    w, yes, ones, none, themes = np.zeros(N), np.ones(N, np.bool_), np.ones(N), np.zeros(N), np.zeros((N, 0), np.bool_)
    value, idle, moved = 1.0, 0.0, 0.0
    for g in range(G):
        if first:
            to, _ = big(score[g], vol[g], w, yes, ones, sector, themes, none, trust[g], 1.0, 63.0, max_position, 1.0, max_sector, 9.0, int(max_holdings), min_position, min_change, kelly, enter, exit_, min_edge, head, min_trust, False, place[g])
        else:
            to, _ = core.pick(score[g], vol[g], w, yes, ones, sector, themes, none, trust[g], 1.0, 63.0, max_position, 1.0, max_sector, 9.0, int(max_holdings), min_position, min_change, kelly, enter, exit_, min_edge, head, min_trust, False)
        over, more = to.sum() - 1.0, np.maximum(to - w, 0.0)
        if over > 0 and more.sum() > 0:                             # what is kept keeps its size, so the targets can be a little more than there is. The program then runs out of money for the last buys
            to = to - more * min(1.0, over / more.sum())
        rest = max(0.0, 1.0 - to.sum())
        turn = np.abs(to - w).sum()
        value *= 1 - cost * turn - fund_cost * abs(rest - idle)
        moved += turn
        now = to * (1 + move[g])
        rest *= 1 + fund[g]
        total = now.sum() + rest
        value *= total
        w, idle = now / total, rest / total
    return value, moved


def numbers(cfg, share=.5):
    """The numbers of core.pick as parts of the analysts' half, which is half of the account"""
    a, d = cfg["account"], cfg["decisions"]
    return (a["max_position"] / share, a["max_sector"] / share, float(a["max_holdings"]), a["min_position"] / share, a["min_change"] / share, a["kelly_fraction"] / share, d["enter_score"], d["exit_score"], d["min_edge"],
            d["held_head_start"], d["min_trust"]), a["cost_per_side"], a["fund_cost"]


def blind(args):
    """The logarithm of what a dollar became, without costs, in one period and on one day of the week: {"size rule": (the real ones, [each made-up one])}, and the fund"""
    k, late = args
    x = np.load(notebook(k, late))
    s, rest = x["score"], (x["vol"], x["place"], x["sector"].astype(np.int64), x["trust"], x["move"], x["fund"])
    habit, alike = habits(s)
    sizes = {z: (numbers(K.settings("today", z))[0], 0.0, 0.0) for z in K.SIZES}
    see = lambda q: {f"{z} {r}": float(np.log(play(q, *rest, r == "big", *n)[0])) for z, n in sizes.items() for r in RULES}
    real, fake = see(s), [see(made_up(s, habit, 1000 * k + j)) for j in range(MADE_UP)]
    return k, late, {v: (real[v], [f[v] for f in fake]) for v in real}, float(np.log1p(x["fund"]).sum()), habit, [float(a) for a in alike]


# ---- the verdict --------------------------------------------------------------------------------------------------
def compare(got):
    """{"size rule": the share of the made-up analysts that the real ones beat, over all periods in a row and as the average of the days of the week}, and the middle of the made-up ones"""
    lates = sorted({late for _, late in got})
    out = {}
    for v in next(iter(got.values())):
        real, fake = np.mean([sum(x[v][0] for (_, l), x in got.items() if l == late) for late in lates]), np.mean([np.sum([x[v][1] for (_, l), x in got.items() if l == late], 0) for late in lates], 0)
        out[v] = dict(real=float(real), middle=float(np.median(fake)), beats=float((fake < real).mean()))
    return out


def judge(got, blind_):
    """got: {period: {late: {"size rule": result}}}, the early period first. Everything is the middle of the 4 runs."""
    mid, names, lates = lambda x: float(np.median(x)), list(got), list(next(iter(got.values())))
    later, out = names[1:], {}
    for v in next(iter(got[names[0]].values())):
        half, fund, whole = ([LL.chain([got[n][k][v][q] for n in later]) for k in lates] for q in ("half", "fund", "all"))
        years = (len(half[0]) - 1) / 252
        out[v] = dict(a_year=mid([h[-1] ** (1 / years) - 1 for h in half]), fund_a_year=mid([f[-1] ** (1 / years) - 1 for f in fund]), whole_a_year=mid([w[-1] ** (1 / years) - 1 for w in whole]),
                      ends={n: mid([got[n][k][v]["half"][-1] for k in lates]) for n in names}, funds={n: mid([got[n][k][v]["fund"][-1] for k in lates]) for n in names},
                      behind=mid([LL.behind(h, f) for h, f in zip(half, fund)]), orders_a_month=mid([sum(got[n][k][v]["orders"] for n in later) / years / 12 for k in lates]))
    a, b, x, y = out["slices today"], out["slices big"], out["real today"], out["real big"]
    rule = {"in slices: more than the fund": b["a_year"] > b["fund_a_year"], "in slices: ahead of today's rule in 3 of 4 periods": sum(b["ends"][n] > a["ends"][n] for n in names) >= 3,
            "in slices: better than 90% of those who know nothing": blind_["slices big"]["beats"] >= BEATS, "real: at most 1% a year less": y["a_year"] >= x["a_year"] - LESS,
            "real: not much further behind the fund": y["behind"] <= x["behind"] + DEEPER}
    return out | dict(blind=blind_, rule=rule, passed=all(rule.values()))


def exam_b(pool):
    seen = {}
    for k, late, r, fund, habit, alike in pool.map(blind, [(k, late) for k in range(1, 1 + len(LL.ERAS)) for late in LL.LATE]):
        seen[k, late] = r
        print(f"who know nothing: period {k}, {late} days early, fund x{np.exp(fund):.2f}, habit {np.round(habit, 2).tolist()}, alike {np.round(alike, 2).tolist()}   " + "   ".join(f"{v}: real x{np.exp(x[0]):.2f}, middle of the made-up x{np.exp(np.median(x[1])):.2f}" for v, x in r.items()), flush=True)
    return seen


def main(only=""):
    """`python -m engine.lab_big blind` repeats exam B alone, with what exam A wrote down"""
    t0, got, file = time.time(), {}, config.data_dir("lab") / "big.json"
    print("PAST-DATA TEST", flush=True)
    with ProcessPoolExecutor(3) as pool:
        if only == "blind":
            got = json.loads(file.read_text())["runs"]
        else:
            for name, late, r in pool.map(run, [(e, late, k) for k, e in enumerate((EARLY, *LL.ERAS)) for late in LL.LATE]):
                got.setdefault(name, {})[late] = r
                print(f"{name:<18} {late} days early   " + "   ".join(f"{v}: x{x['half'][-1]:.2f}, {x['orders']} orders" for v, x in r.items()) + f"   fund x{r['real today']['fund'][-1]:.2f}", flush=True)
        seen = exam_b(pool)
    out = judge(got, compare(seen))
    for v, x in out.items():
        print(v, x)
    print("PASSED" if out["passed"] else "FAILED", f"({time.time() - t0:.0f} s)")
    file.write_text(json.dumps(dict(verdict=out, runs=got, blind={f"{k} {late}": x for (k, late), x in seen.items()}), default=float))


if __name__ == "__main__":
    main(*sys.argv[1:])
