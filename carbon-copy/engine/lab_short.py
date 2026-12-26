"""The lab, thirtieth round: the short-term version itself, with every company that failed. `python -m engine.lab_short`

THE PLAN, written down and committed before any result (December 25, 2026).

Why this one. The best number that the app shows is the short-term version's: 15.8% a year from 1999 to 2026, the fund 7.9%. But the free price file behind it leaves out most companies that
disappeared later. The fifteenth round (`lab_fair.py`) closed that hole for one half of the rule, the stocks that grew the most. It couldn't test the other half, the hottest industries, because the
table with the failed companies didn't say what they did for a living. Now it does. So this is the first exam of the whole rule with Enron, Lehman and WorldCom in it.

THE DATA. `lab_fair.csv.gz`: all 1,326 companies that were in the S&P 500 on 108 report days from December 31, 1994 to June 30, 2026, with the prices from Vanguard's own reports (see `lab_fair.py`).
New is `lab_industry.csv`, the industry of each company. It was finished before the first run, by four rules:
  1. A company that the program's own list knows has the industry of that list (663 companies).
  2. A company that's gone has the one of the most similar companies in the list, by where most of its sales came from.
  3. If a company changed its business, its industry changes on that day. Enron counts with the gas pipelines until 1996 and with the power traders after that.
  4. Where two industries fit, the second one is written down too (about 90 companies).

THE RULE. It's the one of the live program (`short.py`, `rider.py`). Nothing is searched, so this is 1 try. At every report:
  1. Take all companies in the S&P 500 that cost at least $5.50 and had a price a year before. Two kinds of shares of the same company count once, the bigger one.
  2. An industry's heat is the growth of all its companies over the last 12 months, each with the value it had a year ago. Industries with fewer than 3 companies are left out.
     Buy the biggest company of each of the 3 hottest industries.
  3. Buy the 2 biggest of the strongest tenth, those that grew the most in the last 12 months, if they aren't in the list already.
  4. A fifth of the money goes into each. Keep them until the next report. Then do it again.
  5. If the S&P 500 is lower than 24 months before, all the money waits in the fund.
Every trade costs 0.10%. Dividends are left out on both sides, because nobody knows them for the companies that failed. But the picks pay less of them. The 410 of 440 picks that the free dividend
file knows paid 0.57% a year less than the fund (measured before the first run, dividends only), so 0.6% a year is taken off, as in round fifteen.

WHAT'S DIFFERENT FROM THE LIVE PROGRAM. It picks every month, not every 3 or 6 months. Biggest means the most dollars traded there, and the most valuable here. The strongest tenth leaves out the last
month there. To see how much these differences matter, the same rule also runs with only the companies that the free price file knows.

IT PASSES IF (the same as in round fifteen)
  1. the average of its yearly leads over the fund is above 0 in 1995 to 2004, in 2005 to 2014, and from 2015 on, and
  2. it's ahead in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3 (years in which all the money waited in the fund don't count here), and
  3. it's still ahead on average if the best 2% of its picks had only grown like the fund.

WHAT HAPPENS THEN. Pass or fail, the app shows this number next to the 15.8%, because it's the fairer one. If it passes, the app may say that the short-term version has beaten the fund in a fair
past-data test. If it fails, the app keeps saying that it isn't proven. The program's rule and its part of the money stay as they are either way: one try on old prices is no reason to change them.

ONLY FOR INFORMATION, none of it decides: only the companies that the free price file knows; without the brake; with the second industry wherever two fit; and the Rider's list from the long-term
version (5 industries and 5 of the strongest), although the live one picks from more companies than the S&P 500.

WHAT WAS KNOWN BEFORE. The strongest tenth alone made 10.3% a year with 5 stocks, the fund 9.3% (round fifteen). With prices that miss the failed companies, the whole rule was far ahead. How the
hottest industries did with the failed companies in it, nobody had looked at.

THE RESULT (one run, December 25, 2026): FAILED, all three parts. 9.2% a year from 1995 to 2026, the fund 9.3%. Ahead in 13 of 28 years, t 0.4. By decades +5.0%, -0.4% and -1.3% a year on average.
Without the best 2% of its picks it's 2.4% a year behind. Worst fall 71%. With only the companies that the free price file knows it's 10.2%, without the brake 7.6%, with the second industries 7.9%,
and the Rider's list makes 9.5%. So most of the lead on the free prices doesn't come from the missing companies. What it does come from is in PROGRESS.md.
The 15.8% in this plan was measured with a wrong list of members. With the right one it's 14.1% (`lab_members.py`)."""
from __future__ import annotations

import csv
import json
import os

import numpy as np

from . import config
from .lab_fair import HERE, LEAST, TENTH, known, levels, load, show, verdict

INDUSTRY = os.path.join(HERE, "lab_industry.csv")
HOT, STRONG, FEWEST = 3, 2, 3
LESS = .006                                # what the picks pay less in dividends than the fund, a year. Measured before the first run


def industries(second: bool = False) -> dict:
    """{company: [(from this day on, its industry)]}, or the second one that fits where there is one"""
    out = {}
    for r in csv.DictReader(open(INDUSTRY)):
        out.setdefault(int(r["id"]), []).append((r["from"], r["second"] if second and r["second"] else r["industry"]))
    return out


def of(table: dict, company: int, day: str) -> str:
    return [name for start, name in table[company] if start <= day][-1]


def pick(rows: list, day: str, table: dict, hot: int = HOT, strong: int = STRONG) -> list:
    """The biggest company of each of the hottest industries, then the biggest of the strongest tenth"""
    x = [r for r in rows if r["year"] is not None and r["price"] >= LEAST and not r["second"]]
    group = {}
    for r in x:
        group.setdefault(of(table, r["id"], day), []).append(r)
    heat = {name: sum(r["weight"] for r in g) / sum(r["weight"] / r["year"] for r in g) for name, g in group.items() if len(g) >= FEWEST}
    size = lambda r: (-r["weight"], r["id"])
    out = [min(group[name], key=size) for name in sorted(heat, key=lambda n: (-heat[n], n))[:hot]]
    cut, have = np.quantile([r["year"] for r in x], TENTH), {r["id"] for r in out}
    return out + sorted((r for r in x if r["year"] >= cut and r["id"] not in have), key=size)[:strong]


def choices(table: dict, days: list, stop: dict, kinds: dict, hot: int = HOT, strong: int = STRONG) -> dict:
    return {d: [] if stop[d] else pick(table[d], d, kinds, hot, strong) for d in days[:-1]}


def main():
    table, (days, index, stop), kinds = load(), levels(), industries()
    never, save = dict.fromkeys(days, False), {}
    v = save["the rule"] = verdict(choices(table, days, stop, kinds), days, index, LESS)
    show(v, f"the short-term rule, {'PASSED' if v['passed'] else 'failed'} {v['parts']}")
    print("\nOnly for information:")
    for name, chosen in (("only the companies that the free price file knows", choices(known(table), days, stop, kinds)), ("without the brake", choices(table, days, never, kinds)),
                         ("with the second industry wherever two fit", choices(table, days, stop, industries(True))), ("the Rider's list, 5 and 5", choices(table, days, stop, kinds, 5, 5))):
        v = save[name] = verdict(chosen, days, index, LESS)
        show(v, name)
    json.dump(save, open(config.data_dir("lab") / "short.json", "w"), indent=1)


if __name__ == "__main__":
    main()
