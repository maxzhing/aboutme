"""The lab, fifteenth round: a fair exam of the main idea, riding winners. `python -m engine.lab_fair`

THE PLAN, written down and committed before any result (December 25, 2026).

Why this one. The program's main idea is to buy what has grown the most in the last 12 months, the biggest companies first. All older tests of it here had a hole: the free price file leaves out
most companies that disappeared later. Of the S&P 500 at the end of 2000 it knows about half. Companies that failed are missing, so the winners of the past can look better than they were. This
exam has all of them in it.

THE DATA. Vanguard's S&P 500 funds publish every stock they own at the SEC, with the number of shares and the value: twice a year from the end of 1993, and every quarter from September 2004.
Value divided by shares is the price, also for Enron and Lehman. (The same reports as in round fourteen, see `lab_reports.py`.) `lab_fair.csv.gz` has one line for each company on each of the 108
report days from December 31, 1994 to June 30, 2026: its part of the fund, its price, its growth over the 12 months before, and its growth until the next report.
  Splits       are taken from the number of shares that the funds own, and from the free price file where it knows the company (three quarters of all lines). All splits of the others were looked at one by one.
  Parts        that a company gave to its owners, like Agilent from Hewlett-Packard, count with their price in the next report.
  Endings      A company that was bought counts with what its owners got. Shares of the buyer count with their price in the next report, and cash waits in the fund until then. This was looked up
               for every company in the strongest tenth. The other 344 endings are never picked by the rule. They count like the fund.
  The check    All companies together, each with its part of the fund, have to grow like the S&P 500 itself. The differences of all 108 steps add up to -1.5% in 31.75 years.

THE RULE. Nothing is searched. At every report:
  1. Take all companies in the S&P 500 that cost at least $5.50 and had a price a year before. Two kinds of shares of the same company count once, the bigger one.
  2. The strongest tenth are those that grew the most in the last 12 months. That's about 50 companies.
  3. Buy the biggest of them, in equal parts, and keep them until the next report. Then do it again.
  4. If the S&P 500 is lower than 24 months before, all the money waits in the fund. That's the brake that the live program has too.
Every trade costs 0.10%. 3 tries: the 5 biggest, the 20 biggest, and all of the strongest tenth.
Dividends are left out on both sides, because nobody knows them for the companies that failed. But winners pay less of them. The picks that the free dividend file knows paid 0.6% a year less than
the fund, in all three versions (measured before the first run, dividends only), so 0.6% a year is taken off.

WHAT'S DIFFERENT FROM THE LIVE PROGRAM. It picks again every month, not every 3 or 6 months. It leaves out the last month when it looks at growth. Biggest means the most dollars traded there, and
the most valuable here. And it also buys the biggest company of the hottest industries, which these reports can't tell. So this is an exam of the idea, not of the exact recipe.

A VERSION PASSES IF
  1. the average of its yearly leads over the fund is above 0 in 1995 to 2004, in 2005 to 2014, and from 2015 on, and
  2. it's ahead in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3 (years in which all the money waited in the fund don't count here), and
  3. it's still ahead on average if the best 2% of its picks had only grown like the fund.

WHAT HAPPENS THEN. If the 20 biggest or all of them pass, the short-term version of the program picks that many from its next monthly list on. More stocks mean less luck. If only the 5 biggest
pass, everything stays as it is. If none passes, riding winners isn't a proven lead, and the app says so on its first screen, next to the older and better-looking results. The program goes on
either way, because the live record with practice money is the real exam.

ONLY FOR INFORMATION, none of it decides: the same without the brake; the same with only the companies that the free price file knows, which shows how much the older tests flattered the rule; and
every company in the S&P 500 in equal parts.

A pass is still only a past-data test.

MADE CLEAR BEFORE THE FIRST RUN. The table was put together from the reports and filings alone; no growth of any rule had been computed yet.
  The deals       What the owners of a bought company got is public knowledge and was written down by hand. Each one was held against the last price before. The doubtful ones were looked up in the
                  filings at the SEC (ITT, Seagate, U.S. Healthcare, Rohm & Haas, Frontier).
  New companies   A part that was given away has no growth of its own over the 12 months before, so it can only be picked a year later.
  Renamed         A company that goes on under another name keeps its history. Where two companies became one, it's the history of the one that was in the S&P 500, or of the bigger one.
  Calendar years  1995 to 2026, the last one until September 30.

THE RESULT (December 25, 2026, one run, nothing changed afterwards). ALL THREE FAILED.
                       a year    the fund    ahead in          t     1995-2004  2005-2014  2015-2026   without the best 2%
  the 5 biggest        10.3%     9.3%        13 of 28 years    1.0   +6.7%      -0.7%      +2.5%       -1.0%
  the 20 biggest       11.6%     9.3%        16 of 28 years    1.3   +9.8%      +0.9%      +2.1%       -1.3%
  all of them          9.2%      9.3%        11 of 28 years    0.4   +4.4%      -0.2%      -1.0%       -3.8%
So the short-term version stays as it is, and the app says that its main idea isn't proven. With only the companies that the free price file knows, all S&P 500 companies in equal parts made
10.4% a year, and 9.4% with all of them: old tests of a simple basket were about 1% a year too kind. For the few biggest winners it made almost no difference."""
from __future__ import annotations

import csv
import gzip
import json
import math
import os

import numpy as np

from . import config
from .lab_dumped import by_year

HERE = os.path.dirname(__file__)
TABLE, DAYS = os.path.join(HERE, "lab_fair.csv.gz"), os.path.join(HERE, "lab_fair_days.csv")
LEAST, TENTH, SIDE = 5.5, .90, .0010
SIZES = {"5 stocks": 5, "20 stocks": 20, "all of them": 999}
LESS = .006                                # winners pay 0.6% a year less dividends than the fund (1.1% and 1.7%)
ERAS = (("1995 to 2004", 1995, 2004), ("2005 to 2014", 2005, 2014), ("2015 to 2026", 2015, 2026))
T, YEARS, BEST = 3, .75, .02


def load() -> dict:
    """{report day: [one dict per company in the S&P 500]}. next is None if nobody looked up how it ended."""
    out = {}
    for r in csv.DictReader(gzip.open(TABLE, "rt")):
        out.setdefault(r["day"], []).append(dict(id=int(r["id"]), name=r["name"], weight=float(r["weight"]), price=float(r["price"]), year=float(r["year"]) if r["year"] else None,
                                                 next=float(r["next"]) if r["next"] else None, how=r["how"], known=r["known"] == "1", second=r["second"] == "1"))
    return out


def levels() -> tuple[list, dict, dict]:
    """The report days, {day: S&P 500 without dividends}, {day: is it lower than 24 months before?}"""
    rows = list(csv.DictReader(open(DAYS)))
    return [r["day"] for r in rows], {r["day"]: float(r["level"]) for r in rows}, {r["day"]: float(r["level"]) < float(r["level_24_months_before"]) for r in rows}


def pick(rows: list, size: int) -> list:
    """The strongest tenth of the companies by their growth in the last 12 months, and of those the biggest ones"""
    x = [r for r in rows if r["year"] is not None and r["price"] >= LEAST and not r["second"]]
    cut = np.quantile([r["year"] for r in x], TENTH)
    return sorted((r for r in x if r["year"] >= cut), key=lambda r: (-r["weight"], r["id"]))[:size]


def everyone(rows: list, size: int) -> list:
    return [r for r in rows if r["price"] >= LEAST and not r["second"]]


def known(table: dict) -> dict:
    """Only the companies that the free price file knows, as in all the older tests"""
    return {d: [r for r in rows if r["known"]] for d, rows in table.items()}


def span(a: str, b: str) -> float:
    return float((np.datetime64(b) - np.datetime64(a)).astype(int) / 365.25)


def choices(table: dict, days: list, stop: dict, size: int, rule=pick) -> dict:
    return {d: [] if stop[d] else rule(table[d], size) for d in days[:-1]}


def account(chosen: dict, days: list, index: dict, less: float = LESS, like_the_fund=frozenset(), most: float = 1.) -> dict:
    """{report day: (what $1 in the rule became, what $1 in the fund became, stocks it buys)}. At every report the money is split again, in equal parts, and at most `most` of it goes into one stock."""
    total, own, fund, out = 1., {}, 0., {}
    for d, n in zip(days, days[1:]):
        want = chosen[d]
        out[d] = (total, index[d] / index[days[0]], len(want))
        target = {r["id"]: total * min(1 / len(want), most) for r in want}
        rest = total - sum(target.values())
        cost = SIDE * (sum(abs(target.get(i, 0) - own.get(i, 0)) for i in {*target, *own}) + abs(rest - fund))
        keep, move = 1 - cost / total, index[n] / index[d]
        own = {r["id"]: target[r["id"]] * keep * (move if r["next"] is None or (d, r["id"]) in like_the_fund else r["next"] * (1 - less) ** span(d, n)) for r in want}
        fund = rest * keep * move
        total = fund + sum(own.values())
    out[days[-1]] = (total, index[days[-1]] / index[days[0]], 0)
    return out


def best(chosen: dict, days: list, index: dict) -> frozenset:
    """The best 2% of all picks: how far each one was ahead of the fund until the next report"""
    x = sorted(((r["next"] - index[n] / index[d], d, r["id"]) for d, n in zip(days, days[1:]) for r in chosen[d] if r["next"] is not None), reverse=True)
    return frozenset((d, i) for _, d, i in x[:math.ceil(BEST * len(x))])


def verdict(chosen: dict, days: list, index: dict, less: float, most: float = 1.) -> dict:
    line = account(chosen, days, index, less, most=most)
    every = by_year(line)
    owned = {n[:4] for d, n in zip(days, days[1:]) if chosen[d]}          # the years in which it owned stocks at least for a part
    year = np.array([v for y, v in every.items() if y in owned])
    eras = [(name, float(np.mean([v for y, v in every.items() if a <= int(y) <= b]))) for name, a, b in ERAS]
    t, ahead = float(year.mean() / year.std(ddof=1) * len(year) ** .5), float((year > 0).mean())
    rest = float(np.mean(list(by_year(account(chosen, days, index, less, best(chosen, days, index), most)).values())))
    path = np.array([v[0] for v in line.values()])
    leads = [r["next"] - index[n] / index[d] for d, n in zip(days, days[1:]) for r in chosen[d] if r["next"] is not None]
    parts = dict(always=all(v > 0 for _, v in eras), account=ahead >= YEARS and t >= T, not_a_few=rest > 0)
    return dict(rule=float(path[-1] ** (1 / span(days[0], days[-1])) - 1), fund=float(line[days[-1]][1] ** (1 / span(days[0], days[-1])) - 1), lead=float(np.mean(list(every.values()))), eras=eras,
                ahead=ahead, years=len(year), t=t, without_best=rest, worst=float((path / np.maximum.accumulate(path) - 1).min()), picks=len(leads), better=float(np.mean(np.array(leads) > 0)),
                leads=every, parts=parts, passed=all(parts.values()))


def show(v: dict, head: str):
    print(f"\n{head}: {v['rule']:.1%} a year, fund {v['fund']:.1%} (both without dividends), ahead in {v['ahead']:.0%} of {v['years']} years, t {v['t']:.1f}, worst fall {v['worst']:.0%}")
    print("   average lead a year: " + f"{v['lead']:+.1%}; " + ", ".join(f"{n} {x:+.1%}" for n, x in v["eras"]) + f"; without the best 2% of its picks {v['without_best']:+.1%}")
    print(f"   {v['picks']} picks, {v['better']:.0%} did better than the fund until the next report")
    print("   lead by year:", " ".join(f"{y} {x:+.0%}" for y, x in v["leads"].items()))


def main():
    table, (days, index, stop) = load(), levels()
    never, save = dict.fromkeys(days, False), {}
    for name, size in SIZES.items():
        v = save[name] = verdict(choices(table, days, stop, size), days, index, LESS)
        show(v, f"{name}, {'PASSED' if v['passed'] else 'failed'} {v['parts']}")
    print("\nOnly for information:")
    for name, size in SIZES.items():
        v = save[f"{name}, without the brake"] = verdict(choices(table, days, never, size), days, index, LESS)
        show(v, f"{name}, without the brake")
        v = save[f"{name}, only known companies"] = verdict(choices(known(table), days, stop, size), days, index, LESS)
        show(v, f"{name}, only the companies that the free price file knows")
    for name, t in (("every company in the S&P 500, equal parts", table), ("the same, only known companies", known(table))):
        v = save[name] = verdict(choices(t, days, never, 0, everyone), days, index, -.003)          # they paid 0.3% a year more than the fund
        show(v, name)
    json.dump(save, open(config.data_dir("lab") / "fair.json", "w"), indent=1)


if __name__ == "__main__":
    main()
