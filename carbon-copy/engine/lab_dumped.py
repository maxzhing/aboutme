"""The lab, fourteenth round: stocks that were thrown out of the S&P 500. `python -m engine.lab_dumped`

THE PLAN, written down and committed before any result (December 25, 2026).

Why this one. When a company leaves the S&P 500, every index fund has to sell it, at whatever price it gets. Nobody asks if it's cheap. So the price can fall too far and come back later.
That's a reason for a lead that has nothing to do with guessing. Researchers wrote about it (Arnott, Kalesnik and Wu, 2018: in the 12 months after the change, the stocks that were thrown out did
over 22% better than those that came in). All older tests here couldn't look at it, because the free price files leave out most companies that failed later, and companies that get thrown out fail
often.

NEW DATA WITH THE FAILED COMPANIES IN IT. Vanguard's index funds have to publish every stock they own, with the number of shares and the value, in their official reports at the SEC: twice a
year from the end of 1993, and every quarter from September 2004. Value divided by shares is the price, also for Enron and Lehman. The reports come from an open copy of the SEC's daily feed on
Hugging Face (lfqian/sec-edgar-feed). `engine/lab_reports.py` reads the tables, and the values of all stocks in a table have to add up to the total that the report prints.

WHICH STOCKS. A stock counts if Vanguard's S&P 500 funds owned it in one report and sold it before the next one (a leftover of less than 40% counts as sold), and another Vanguard index fund still
owns it in that next report. So the company goes on, and only the S&P 500 funds had to sell. That includes parts that a big company gave to its owners and that didn't stay in the S&P 500.
It doesn't count if
  - another company had already agreed to buy it by that day, because then the price can't move any more,
  - it was only a second kind of share (class A, class B, a preferred share) of a company that stayed in, or
  - it cost less than $5.50.
Foreign companies that left the S&P 500 drop out too, because the other funds only own companies from the United States.

THE RULE. Nothing is searched. It buys at the price in that next report, which is up to 6 months after the stock was thrown out until 2004, and up to 3 months from then on. At every report the
money is split again: every stock it owns gets the same part, but never more than 10% of the account, and what's left is in the fund. Every trade costs 0.10%. 2 tries:
  one year      It keeps each stock for 1 year.
  three years   It keeps each stock for 3 years.
Dividends are left out on both sides, because nobody knows them for the failed companies. The fund is the S&P 500 without dividends.

WHAT HAPPENED TO THOSE THAT DISAPPEAR while the rule owns them is looked up in the companies' own filings and written into the table before the first run:
  bought by another company   They count with the price that the buyer paid, or with their last price in a report if no filing tells it.
  failed                      They count as worth nothing.
  dropped by all the funds    but still there: they count with their last price in a report, or as worth nothing if that was under $1.
From then on the money is in the fund. Splits are taken from the number of shares that the funds own, and checked.

IT PASSES IF, for one year or for three years (2 tries),
  1. the average lead over the fund, stock by stock, is above 0 for those bought until 2004, from 2005 to 2014, and from 2015 on, and
  2. the account is ahead of the fund in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3, and
  3. the average is still above 0 without the 10 best stocks, and
  4. there were at least 5 such stocks a year in the last 10 years.
If it passes, it becomes a part of its own in the program: a stock that is thrown out and goes on is bought on the next morning run.

ONLY FOR INFORMATION, none of it decides: the same without the $5.50 limit, and the stocks that came into the S&P 500.

A pass is still only a past-data test. The live record is the real exam.

MADE CLEAR BEFORE THE FIRST RUN (December 25, 2026). The table had to be put together by hand from the filings, and the plan left some cases open. All of this was decided from the filings alone;
no average, no account and no lead over the fund had been computed yet.
  Same company?       It was thrown out only if neither the company with the old name nor the one with the old number at the SEC is in the S&P 500 funds in the next report. The one that's bought is
                      the one with the old number if another fund owns it, or else the one with the old name.
  Two kinds of shares When a company left with both of them, they count as two stocks (Under Armour A and C).
  Parts               A part that an owned stock gives to its owners counts like a split: with its price in the next report, and the number of shares from the filing. Special cash dividends, shares
                      paid out in place of a cash dividend, and rights to buy something are left out like dividends. Parts that the S&P 500 funds got and sold between two reports don't count.
  Bought in part      If another company bought most of it but some shares stay with the public, it counts (Bruno's, Sprint).
  Paid in shares      The buyer's price on that day if a price file has it, or else its price in the next report.
  Gone early          When no fund owns it any more and it was still there, it's sold at its last price in a report, on that report's day.
  Which stocks count  Stock by stock only those whose 1 (3) years are over. The account uses all of them, until the last report (September 30, 2026).
  Calendar years      1995 to 2026, the last one until September 30. The half year of 1994 isn't counted.
  Costs               0.10% also for the trades of the fund.
  For information     The endings of the stocks under $5.50, and everything about those that came in, are read by the program and not checked by hand: a stock that disappears counts with its last
                      price, or as worth nothing if that was under $1.

WHERE THE TABLES COME FROM. `lab_dumped.csv`: one line per stock that was thrown out, its price in every report from the buying day on (until 3 years later), splits, parts, how it ended, and the
number of the filing that says so. Three prices were wrong, missing or too rough in the reports and come from elsewhere; the line says so. `lab_dumped_in.csv`: the same for the stocks that came in.
`lab_dumped_index.csv`: the S&P 500 without dividends (month ends until 1998 from filing 0000950130-98-003288, the index itself from 2000 to 2020, else the fund SPY times the usual ratio, which
is right to about 0.2%)."""
from __future__ import annotations

import csv
import json
import os

import numpy as np

from . import config

HERE = os.path.dirname(__file__)
OUT, IN, INDEX = (os.path.join(HERE, f"lab_dumped{x}.csv") for x in ("", "_in", "_index"))
LEAST, PART, SIDE = 5.5, .10, .0010
ERAS = (("until 2004", 0, 2004), ("2005 to 2014", 2005, 2014), ("from 2015 on", 2015, 9999))
T, YEARS, BEST, A_YEAR, RECENT = 3, .75, 10, 5, 10


def load(table: str) -> list[dict]:
    """One dict per stock. extra: {report day: (shares it became, value of the parts it gave for each share)}"""
    out = []
    for r in csv.DictReader(open(table)):
        s = dict(name=r["name"], day=r["bought"], prices=[float(x) for x in r["prices"].split()], end=r["end"], paid=float(r["paid"] or 0), how=r["how"], extra={})
        for x in r["splits"].split():
            d, n = x.split(":")
            s["extra"][d] = (float(n), 0.)
        for x in r["parts"].split():          # day:shares of the part for each share:its price
            d, n, p = x.split(":")
            f, v = s["extra"].get(d, (1., 0.))
            s["extra"][d] = (f, v + float(n) * float(p))
        out.append(s)
    return out


def levels() -> tuple[list, dict]:
    """The days of the reports, and {day: S&P 500 without dividends}"""
    rows = list(csv.DictReader(open(INDEX)))
    return [r["day"] for r in rows if r["report"] == "1"], {r["day"]: float(r["level"]) for r in rows}


def later(day: str, years: int) -> str:
    return f"{int(day[:4]) + years}{day[4:]}"


def grow(s: dict, days: list, index: dict) -> dict:
    """{report day: what $1 in the stock became}. Splits and parts that it gave away count. After its end the money is in the fund."""
    i, value, last = days.index(s["day"]), 1., s["prices"][0]
    out = {s["day"]: 1.}
    for d, p in zip(days[i + 1:], s["prices"][1:]):
        shares, part = s["extra"].get(d, (1., 0.))
        value *= (p * shares + part) / last
        out[d] = value
        last = p
    if s["end"]:
        for d in days[i + len(s["prices"]):]:
            out[d] = value * s["paid"] / last * index[d] / index[s["end"]]
    return out


def leads(stocks: list, days: list, index: dict, years: int) -> list[tuple]:
    """(day, name, lead over the fund after costs) of every stock whose time is over."""
    out = []
    for s in stocks:
        end = later(s["day"], years)
        if end <= days[-1]:
            out.append((s["day"], s["name"], grow(s, days, index)[end] * (1 - SIDE) ** 2 - index[end] / index[s["day"]]))
    return out


def account(stocks: list, days: list, index: dict, years: int) -> dict:
    """{report day: (what $1 in the rule became, what $1 in the fund became, stocks it owns)}. At every report the money is split again."""
    lines = [(s["day"], min(later(s["day"], years), s["end"] or "9999"), s["end"], grow(s, days, index)) for s in stocks]
    todo = [d for d in days if d >= min(s["day"] for s in stocks)]
    total, own, fund, out = 1., {}, 0., {}
    for d, n in zip(todo, todo[1:] + [None]):
        want = [i for i, (a, b, *_) in enumerate(lines) if a <= d < b]
        out[d] = (total, index[d] / index[todo[0]], len(want))
        if n is None:
            break
        target = {i: min(PART, 1 / len(want)) * total for i in want}
        rest = total - sum(target.values())
        cost = SIDE * (sum(abs(target.get(i, 0) - own.get(i, 0)) for i in {*target, *own}) + abs(rest - fund))
        keep = 1 - cost / total
        own, fund = {}, rest * keep * index[n] / index[d]
        for i, v in target.items():
            now = v * keep * lines[i][3][n] / lines[i][3][d]
            if lines[i][2] and lines[i][2] <= n:
                fund += now * (1 - SIDE)          # it ended on the way, and the money went into the fund
            else:
                own[i] = now
        total = fund + sum(own.values())
    return out


def by_year(line: dict) -> dict:
    """{year: lead of the rule over the fund}, from the first full year on. The last one is as long as the reports go."""
    ends = {d[:4]: d for d in sorted(line)}
    years = sorted(ends)
    return {y: line[ends[y]][0] / line[ends[p]][0] - line[ends[y]][1] / line[ends[p]][1] for p, y in zip(years, years[1:])}


def verdict(stocks: list, days: list, index: dict, years: int) -> dict:
    x = leads(stocks, days, index, years)
    lead = np.array([v for *_, v in x])
    eras = []
    for name, a, b in ERAS:
        z = [v for d, _, v in x if a <= int(d[:4]) <= b]
        eras.append((name, len(z), float(np.mean(z)) if z else float("nan")))
    line = account(stocks, days, index, years)
    year = np.array(list(by_year(line).values()))
    t = float(year.mean() / year.std(ddof=1) * len(year) ** .5)
    ahead, rest = float((year > 0).mean()), float(np.sort(lead)[:-BEST].mean())
    recent = sum(s["day"] > later(days[-1], -RECENT) for s in stocks) / RECENT
    path = np.array([v[0] for v in line.values()])
    span = (np.datetime64(days[-1]) - np.datetime64(min(line))).astype(int) / 365.25
    parts = dict(always=all(v > 0 for *_, v in eras), account=ahead >= YEARS and t >= T, not_a_few=rest > 0, enough=recent >= A_YEAR)
    return dict(n=len(lead), mean=float(lead.mean()), middle=float(np.median(lead)), better=float((lead > 0).mean()), eras=eras, without_best=rest, ahead=ahead, t=t, leads=by_year(line), a_year=recent,
                rule=float(path[-1] ** (1 / span) - 1), fund=float(line[max(line)][1] ** (1 / span) - 1), worst=float((path / np.maximum.accumulate(path) - 1).min()),
                places=float(np.mean([v[2] for v in line.values()])), parts=parts, passed=all(parts.values()))


def show(v: dict, head: str):
    print(f"\n{head}: {v['n']} stocks, lead over the fund per stock {v['mean']:+.1%} (middle {v['middle']:+.1%}, {v['better']:.0%} did better than the fund), without the {BEST} best {v['without_best']:+.1%}")
    print("   " + ", ".join(f"{n}: {k} stocks {x:+.1%}" for n, k, x in v["eras"]))
    print(f"   account: {v['rule']:.1%} a year, fund {v['fund']:.1%} (both without dividends), ahead in {v['ahead']:.0%} of the years, t {v['t']:.1f}, worst fall {v['worst']:.0%}, "
          f"{v['places']:.0f} stocks on average, {v['a_year']:.1f} new ones a year lately")
    print("   lead by year:", " ".join(f"{y} {x:+.0%}" for y, x in v["leads"].items()))


def main():
    days, index = levels()
    every, came = load(OUT), load(IN)
    stocks, save = [s for s in every if s["prices"][0] >= LEAST], {}
    for years in (1, 3):
        v = save[f"{years}"] = verdict(stocks, days, index, years)
        show(v, f"Kept {years} year{'s' * (years > 1)}, {'PASSED' if v['passed'] else 'failed'} {v['parts']}")
    print("\nOnly for information:")
    for years in (1, 3):
        for name, group in (("also under $5.50", every), ("those that came in", came)):
            v = save[f"{years} {name}"] = verdict(group, days, index, years)
            show(v, f"Kept {years} year{'s' * (years > 1)}, {name}")
    json.dump(save, open(config.data_dir("lab") / "dumped.json", "w"), indent=1)


if __name__ == "__main__":
    main()
