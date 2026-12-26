"""The lab, thirty-sixth round: what do the analysts' two brakes bring? `python -m engine.lab_brakes`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. Round thirty-five switched off one safety part of the program at a time, on the years since April 2012. Only one of them cost more than 1% a year: the brakes, 1.5%. The plan of that round says that such a part gets an exam
of its own on years which it didn't use. There's a reason to doubt the 1.5%: almost all of it comes from one day. On May 11, 2026 the analysts' half was 20% behind the fund and sold everything, and by the end of November its old
picks had made up 18%. One event is luck, good or bad.

THE TWO BRAKES (the owner's rules, section 11 of SPEC.md). They only watch the analysts' half:
  slow   the half fell 20% from its peak: no new buys for 20 trading days, then only half as much, until half of the loss is made up
  stop   the half fell 20% behind the fund from its best point: it sells everything, and its money waits in the fund for at least 6 months
The Rider's brake and the one of short term stay as they are, because they went off only once or twice in each set. That's too few to learn anything.

YEARS THAT NO TEST OF THE BRAKES HAS SEEN. Hong Kong from 2004 to November 2026 (the 300 most traded companies of each day), the US from 1996 to 2000 (the 1,000 most traded) and the US from 2001 to March 2012 (the 1,750 most
traded). There are only price clues for them. Most companies that disappeared later are missing in these files. It's the same for both versions.
Before this plan was written, only the days were counted on which a brake went off, on one day of the week and with 40 small stocks: slow 12, 1 and 2 times, stop 3, 2 and 1 times. No result was looked at.

WHAT RUNS. The whole long-term program, once as it is and once without the analysts' two brakes. With 40 small stocks (one lucky pick counts less) and with the real 8. And 8 times each, because other days and other stocks make a
brake go off at other times: on the whole list on four days of the week, and on four random halves of the list (the list is cut in two halves twice). One try, no other numbers for the brakes.

THE PROGRAM IS BETTER WITHOUT THEM IF ALL OF THIS HOLDS (always the middle of the 8 runs)
  1. 40 small stocks: without the brakes their half makes more a year in at least 2 of the 3 sets,
  2. and at least 0.5% a year more over all three sets in a row.
  3. The real 8 stocks: not less a year over all three in a row.
  4. The deepest fall is at most 3 points deeper, in both sizes.
  5. The furthest behind the fund is at most 5 points further, in both sizes. That's what the brakes are there for.
It's also written down how it went on after each stop: a year later, was the half better off with the brake or without it? That's only for the explanation.

WHAT HAPPENS THEN. If it passes, nothing changes by itself. The brakes are the owner's rules, so the owner hears the numbers in plain words and decides. If it fails, the brakes stay, and it isn't tried again on these prices.

THE RESULT (December 26, 2026, past-data test, 1 try). It FAILED all five conditions. The program is better with the brakes, so they stay. Their half a year, the middle of the 8 runs:
                                40 small stocks         the real 8 stocks
                                with     without        with     without       the fund
  Hong Kong, 2004 to Nov 2026    9.1%      8.9%          6.5%      5.9%          6.3%
  US, 1996 to 2000              17.2%     16.5%         13.8%     12.3%         18.1%
  US, 2001 to March 2012         7.8%      6.9%          7.0%      5.0%          2.5%
  all three in a row             9.9%      9.3%          7.2%      6.6%          6.6%
  deepest fall                    63%       66%           73%       79%
  furthest behind the fund        41%       41%           58%       67%
Compared run by run (the middle of the 8 differences) the brakes brought 0.5% a year with 40 small stocks, and 1.7% with the real 8.
A brake sold everything 40 times with the small stocks and 111 times with the real 8, often on the same days in several runs. In 89 of those 151 cases the half was better off with the brake a year later, in 62 without it.
So May 11, 2026 was bad luck, and on years that no test of them had seen, the owner's brakes helped.
It also shows how much luck there is in 8 stocks. In Hong Kong the same rule made anything from $1.27 to $14.53 out of $1, depending on the day of the week and on which half of the companies it could choose from. With 40 small
stocks it was $3.31 to $11.29."""
import json
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import backtest, config, lab_big as B, lab_fresh as F, lab_keep as K, lab_list as LL, lab_where as WH, lab_wide as W

SETS = {"Hong Kong, 2004 to Nov 2026": ("HK", 300, "2004-01-02", "2026-11-30"), "US, 1996 to 2000": ("US", 1000, "1996-01-02", "2000-12-29"), "US, 2001 to Mar 2012": ("early", LL.SIZE, "2001-01-02", "2012-03-30")}
SIZES, CUTS = ("slices", "real"), 2
OFF = 9.0                                                       # a brake that waits for a loss of 900% never goes off
SETS_BETTER, MORE, DEEPER, FURTHER, YEAR = 2, .005, .03, .05, 252      # the pass rule


def versions(size):
    off = K.settings("today", size)
    off["brakes"].update(drop_from_peak=OFF, behind_sp500=OFF)
    return {"with": K.settings("today", size), "without": off}


def market(k):
    if k == "early":
        return B.early(*SETS["US, 2001 to Mar 2012"][2:])
    m, most = F.market(k), next(x[1] for x in SETS.values() if x[0] == k)
    m.member = m.member & (W.places(m) <= most)
    return m


def lists(stocks):
    """The 8 runs: (which stocks may count, trading days before the end of a week)"""
    everything = [(np.ones(stocks, bool), late) for late in LL.LATE]
    for cut in range(CUTS):
        first = np.random.default_rng(36 + cut).permutation(stocks) < stocks // 2
        everything += [(first, 0), (~first, 0)]
    return everything


def run(args):
    name, i = args
    k, _, first, last = SETS[name]
    m = market(k)
    may, late = lists(len(m.syms))[i]
    m.member = m.member & may
    known, out = {}, {}
    for size in SIZES:
        for v, cfg in versions(size).items():
            r = WH.Without(m, cfg, config.kit()["votes"], backtest.PRICE_ONLY, pickers=1, late=late, known=known).run(first, last)
            line, days = r.rows["long"], [x["day"] for x in r.rows["long"]]
            hit = [("stop" if "behind" in text else "slow", days.index(day)) for day, text in r.events if text.startswith("The analysts")]
            out[f"{size} {v}"] = dict(half=[1.] + [q["sides"]["analysts"] / 100 for q in line], fund=[1.] + [q["fund"] / 100 for q in line], events=[(a, b + 1) for a, b in hit], stocks=float(np.mean([x["stocks"] for x in r.looked])))
    return name, i, out


# ---- the comparison -------------------------------------------------------------------------------------------------
def numbers(half, fund):
    half, fund = np.asarray(half, float), np.asarray(fund, float)
    a_year = lambda x: float(x[-1] ** (YEAR / (len(x) - 1)) - 1)
    return dict(a_year=a_year(half), fund=a_year(fund), fall=WH.fall(half), behind=LL.behind(half, fund))


def row(parts):
    """Several sets in a row, as one line that starts at 1"""
    out = np.ones(1)
    for p in parts:
        out = np.r_[out, out[-1] * np.asarray(p[1:], float) / p[0]]
    return out


def after(half, other, events, far=YEAR):
    """For each stop: how much better the half without the brakes did than the one with them, from that day until a year later"""
    a, b = np.asarray(half, float), np.asarray(other, float)
    ends = [(t, min(t + far, len(a) - 1)) for kind, t in events if kind == "stop"]
    return [float((b[e] / b[t]) / (a[e] / a[t]) - 1) for t, e in ends if e > t]


def compare(got):
    """got: {set: {run: {'slices with': ..., ...}}}"""
    names, runs, mid = list(got), sorted(next(iter(got.values()))), lambda x: float(np.median(x))
    out = {}
    for size in SIZES:
        both = {n: {v: [numbers(got[n][i][f"{size} {v}"]["half"], got[n][i][f"{size} {v}"]["fund"]) for i in runs] for v in ("with", "without")} for n in names}
        both["all"] = {v: [numbers(row([got[n][i][f"{size} {v}"]["half"] for n in names]), row([got[n][i][f"{size} {v}"]["fund"] for n in names])) for i in runs] for v in ("with", "without")}
        out[size] = {n: {**{f"{q} {v}": mid([x[q] for x in y[v]]) for q in ("a_year", "fund", "fall", "behind") for v in y},
                         **{f"more {q}": mid([b[q] - a[q] for a, b in zip(y["with"], y["without"])]) for q in ("a_year", "fall", "behind")}} for n, y in both.items()}
        for n in names:
            e = [got[n][i][f"{size} with"] for i in runs]
            out[size][n]["slow"], out[size][n]["stop"] = (sum(kind == q for x in e for kind, _ in x["events"]) for q in ("slow", "stop"))
            out[size][n]["after"] = [y for i, x in zip(runs, e) for y in after(x["half"], got[n][i][f"{size} without"]["half"], x["events"])]
    return out


def judge(out):
    small, real = out["slices"], out["real"]
    return {"1. 40 small stocks: more a year in at least 2 of the 3 sets": sum(x["more a_year"] > 0 for n, x in small.items() if n != "all") >= SETS_BETTER,
            "2. 40 small stocks: at least 0.5% a year more over all three": small["all"]["more a_year"] >= MORE,
            "3. the real 8: not less a year over all three": real["all"]["more a_year"] >= 0,
            "4. the deepest fall: at most 3 points deeper": all(x["all"]["more fall"] <= DEEPER for x in out.values()),
            "5. behind the fund: at most 5 points further": all(x["all"]["more behind"] <= FURTHER for x in out.values())}


def main():
    t0, got = time.time(), {}
    print("PAST-DATA TEST", flush=True)
    with ProcessPoolExecutor(3) as pool:
        for name, i, r in pool.map(run, [(n, i) for n in SETS for i in range(len(LL.LATE) + 2 * CUTS)]):
            got.setdefault(name, {})[i] = r
            print(f"{name:<28} run {i}   " + "   ".join(f"{v}: {x['half'][-1]:.2f}" for v, x in r.items()) + f"   fund: {r['real with']['fund'][-1]:.2f}   {time.time() - t0:.0f} s", flush=True)
    out = compare(got)
    (config.data_dir("lab") / "brakes.json").write_text(json.dumps(dict(table=out, runs=got), default=float))
    for size, x in out.items():
        for n, y in x.items():
            print(f"\n{size}, {n}: " + "  ".join(f"{q} {v:+.3f}" for q, v in y.items() if isinstance(v, float)))
            if "after" in y:
                a = y["after"]
                print(f"  slow {y['slow']} times, stop {y['stop']} times. A year after a stop the half was better off without the brake in {sum(v > 0 for v in a)} of {len(a)}, on average {np.mean(a) if a else 0:+.1%}")
    rule = judge(out)
    for k, v in rule.items():
        print(f"{'yes' if v else 'NO ':<4}{k}")
    print("PASSED" if all(rule.values()) else "FAILED", f"({time.time() - t0:.0f} s)")


if __name__ == "__main__":
    main()
