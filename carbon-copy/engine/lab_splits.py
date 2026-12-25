"""The lab, twenty-fifth round: companies that split their shares. `python -m engine.lab_splits`

THE PLAN, written down and committed before any result (December 25, 2026).

Why this one. When a company splits its shares, one share for $200 becomes two for $100. That changes nothing about the company, and still such stocks are said to do better afterwards: 7.9% better in the first
year (Ikenberry, Rankine and Stice 1996, 1,275 splits from 1975 to 1990), and 0.6% to 0.7% better on the day of the split itself (Lakonishok and Vermaelen 1986 and others). The day of a split is known at least ten
days before, and there are more than a thousand since 1996 among stocks that are easy to trade. So if there's still something in it, that would be many separate bets with a date, and that's what little luck needs.

FIRST TRY: THE DAYS AROUND THE SPLIT. Which splits count:
  - at least 5 new shares for 4 old ones, in small whole numbers (2 for 1, 3 for 2). Other numbers in the file are mostly parts that a company gave away, and those are no splits.
  - U.S. companies in the open price file, from May 1996 on (the fund's prices start in January), that cost at least $5.50 after the split, with at least $5 million traded on a usual day (the middle of the 63 days that end 6 days before the split)
  - prices without a hole. If the price jumps near the split day by more than half of what the split itself would do, up or down, the file is probably wrong there, and the split is left out.
  - the same company under two tickers counts once. A split that the file lists twice, on two days that are less than 60 days apart, is left out, because nobody can say which day is right.
The rule: buy at the average price of the 5th trading day before the split day, sell at the average price of the day after it. At most 10% of the money in each, equal parts if there are more than ten at once,
the rest waits in the fund. Every trade of a stock costs 0.10%, every trade of the fund 0.01%. Dividends are left out on both sides.
IT PASSES IF
  1. there are at least 500 of them, and
  2. their average lead over the S&P 500 fund after costs is above 0 until 2004, in 2005 to 2014 and from 2015 on, with a t of at least 3 (splits of the same month count as one bet), and
  3. before costs they did better in these days than the same stocks in normal days, day 6 to 60 after the split (t at least 2). Otherwise it's only that good stocks go up. And
  4. an account is ahead by at least 1% a year on average, since 1996 and also in the last 10 years, and in at least 3 of 4 years, and
  5. the average is still above 0 without the best 2%.

SECOND TRY: THE YEAR AFTER. The list is the one of the fair exam (`lab_fair.py`): every company that was in the S&P 500 since 1994, the failed ones too, from the reports of the index funds. The number of shares in them shows
the splits. At every report: own all companies that split their shares in the last 12 months, in equal parts, at most 10% of the money in each, and keep them until the next report. They cost at least $5.50. Every trade costs
0.10%, also of the fund. Such companies pay 0.5% a year less dividends than the fund (measured before the first run, dividends only), so 0.5% a year is taken off.
IT PASSES IF
  1. it passes all three parts of the fair exam: ahead on average in all three periods, ahead in 3 of 4 years with a t of at least 3, and still ahead without the best 2% of its picks, and
  2. it beats its twins: for each company, the ten others with the most similar growth in the 12 months before that did not split. The average lead over them has to be above 0 in all three periods, with a t of at least 2.
     Otherwise the split adds nothing to what riding winners does already.

WHAT I KNEW BEFORE. The numbers of the old studies above, and that the extra rise on the split day got smaller after 2001, when prices went from fractions to cents. From the news: Apple and Tesla rose on their split day in
August 2020, and Nvidia before its split of June 2024. How many splits there are, counted before the first run without any growth: 1,151 for the first try, about 80 a
year until 2000 and 16 a year in the last 10 years, and for the second one 50 to 100 companies at each report until 2000 and 1 to 17 since 2009. No growth of any split in these files. I expect both to fail, the first because
others know it too, the second because there are so few now.

WHAT HAPPENS THEN. If the first one passes, the program gets a lookout for coming splits and a practice account for them, if the owner wants that. If the second one passes, companies that split become a third part of the long
term. If neither passes, nothing changes, and the app says so.

ONLY FOR INFORMATION, none of it decides: how the average split went from 20 days before to 60 days after, and the first rule with only the most traded stocks. Anything that looks good there needs new data first.

THE CATCH. The price file only has companies that are still there today. Over 7 days that hardly matters. And until 2001 buying cost more than 0.10%, so the oldest years look too good.

A pass is still only a past-data test.

THE RESULT (December 25, 2026, one run, nothing changed afterwards). BOTH FAILED.
  Around the split    1,151 splits, +0.5% each after costs, 53% ahead of the fund, t 2.1. Until 2004 +0.9%, 2005 to 2014 +0.3%, since 2015 -0.3%. Without the best 2% of them -0.1%.
                      An account with at most 10% in each: +1.8% a year since 1996, but -0.5% a year in the last 10 years, and ahead in 48% of the years.
  The year after      9.7% a year, the fund 9.3%. Ahead in 56% of 32 years, t 0.7. Until 2004 +0.1% a year, 2005 to 2014 +4.0%, since 2015 -0.8%. Without the best 2% of the picks -1.1%.
                      Against its twins +0.5% until the next report, t 0.8.
There was something in the days around a split, more than in normal days of the same stocks (t 2.3). It was there until about 2004, and it's gone. For the year after, today's 1 to 17 companies are far too few to tell a lead from
luck. So nothing changes."""
import json
import math
from collections import defaultdict
from fractions import Fraction

import numpy as np

from . import config, lab_fair as Y, lab_wide as W

BEFORE, AFTER, TWICE = 5, 1, 60                                          # trading days before the split day and after it. TWICE: two days for one split
LEAST, USD, USUAL = 5.5, 5e6, 63
NORMAL, FAR, EARLY = (6, 60), 65, 75
SIDE, FUND, PART = .0010, .0001, .10
ERAS, FIRST = Y.ERAS, 1996
SPLITS, T, T_NORMAL, LEAD, YEARS, BEST, LAST = 500, 3, 2, .01, .75, .02, 10
LESS, TWINS, T_TWINS, AGE = .005, 10, 2, .99                             # AGE: a report a year ago doesn't count any more
RATIOS = (5 / 4, 4 / 3, 3 / 2, 5 / 3, 2, 5 / 2, 3, 4, 5, 6, 7, 8, 10, 15, 20, 25, 50)
MANY = 1e8


# ---- the days around the split -----------------------------------------------------------------------------------
def ratio(text):
    """"2:1" -> 2.0. None if it's less than 5 for 4 or no small whole numbers."""
    a, b = (Fraction(x) for x in text.split(":"))
    f = a / b if a > 0 and b > 0 else Fraction(0)
    return float(f) if f >= Fraction(5, 4) and f.denominator <= 4 else None


def splits_with_prices():
    """[one split with its prices], days of the fund. a: average price, c: closing price, from EARLY trading days before the split day to FAR after it; fa and fc are the fund's."""
    import duckdb
    q, at, ok = duckdb.connect(), str(config.data_dir("lab")), W.companies()
    spy = q.execute(f"SELECT report_date, (high + low + close)::DOUBLE / 3, close::DOUBLE FROM '{at}/stock_prices.parquet' WHERE symbol = 'SPY' AND volume > 0 ORDER BY 1").fetchall()
    days = [x[0] for x in spy]
    place, fa, fc = {d: i for i, d in enumerate(days)}, np.array([x[1] for x in spy]), np.array([x[2] for x in spy])
    every, want = defaultdict(list), []
    listed = q.execute(f"SELECT DISTINCT symbol, report_date, split_factor FROM '{at}/stock_split_events.parquet' ORDER BY 1, 2").fetchall()
    for s, d, f in listed:
        a, b = (float(x) for x in f.split(":"))
        if a > 0 and b > 0:
            every[s].append((d, a / b))
    for s, d, f in listed:
        if s.lower() in ok and ratio(f) and d >= days[0] and not any(e != d and abs(g - ratio(f)) < .001 and abs((np.datetime64(e) - np.datetime64(d)).astype(int)) < TWICE for e, g in every[s]):
            i = int(np.searchsorted(days, d))
            if EARLY <= i < len(days) - AFTER - 1:
                want.append((len(want), s, i, d, ratio(f), days[i - EARLY], days[min(i + FAR, len(days) - 1)]))
    q.execute("CREATE TABLE e (n INTEGER, s VARCHAR, x VARCHAR, y VARCHAR)")
    q.executemany("INSERT INTO e VALUES (?, ?, ?, ?)", [(n, s, x, y) for n, s, _, _, _, x, y in want])
    bars = defaultdict(list)
    for n, *b in q.execute(f"SELECT n, report_date, high::DOUBLE, low::DOUBLE, close::DOUBLE, volume::DOUBLE FROM '{at}/stock_prices.parquet' p JOIN e ON e.s = p.symbol AND p.report_date BETWEEN e.x AND e.y WHERE close > 0").fetchall():
        bars[n].append(b)
    out, size = [], EARLY + FAR + 1
    for n, s, i, d, f, _, _ in want:
        a, c, usd, fund = (np.full(size, np.nan) for _ in range(4))
        for day, h, l, close, v in bars[n]:
            k = place.get(day, -9 ** 9) - i + EARLY
            if 0 <= k < size:
                a[k], c[k], usd[k] = (h + l + close) / 3, close, close * v
        z = np.arange(i - EARLY, min(i + FAR + 1, len(days)))
        mine, theirs = np.full(size, np.nan), np.full(size, np.nan)
        mine[:len(z)], theirs[:len(z)] = fa[z], fc[z]
        later = math.prod(g for e, g in every[s] if e > d)                # the file's old prices are divided by every later split
        out.append(dict(sym=s, day=days[i], at=i, ratio=f, a=a, c=c, usd=usd, fa=mine, fc=theirs, later=later))
    return out, days


def why_not(x):
    """Why a split doesn't count, or None."""
    k = EARLY - BEFORE - 1
    usual, near = x["usd"][k - USUAL + 1:k + 1], x["c"][k:EARLY + AFTER + 2]
    if np.isfinite(usual).sum() < USUAL * .9 or not np.isfinite(near).all() or not np.isfinite(x["a"][k:EARLY + AFTER + 2]).all():
        return "no prices"
    if x["c"][k] * x["later"] < LEAST:
        return "too cheap"
    if np.nanmedian(usual) < USD:
        return "too little trading"
    if np.abs(np.diff(np.log(near))).max() > math.log(x["ratio"]) / 2 or np.abs(np.log(x["a"][k:EARLY + AFTER + 2] / near)).max() > math.log(x["ratio"]) / 2:
        return "the price jumps"
    return None


def once(rows):
    """The same company under two tickers, or two kinds of its shares, counts once: the one with more trading."""
    out, days = [], defaultdict(list)
    move = lambda x: np.diff(np.log(x["c"][EARLY - BEFORE - USUAL:EARLY - BEFORE]))
    for x in sorted(rows, key=lambda x: (-np.nanmedian(x["usd"][EARLY - BEFORE - USUAL:EARLY - BEFORE]), x["sym"])):
        a = move(x)
        for y in (y for d in (-1, 0, 1) for y in days[x["at"] + d]):
            b = move(y)
            ok = np.isfinite(a) & np.isfinite(b)
            if y["ratio"] == x["ratio"] and np.corrcoef(a[ok], b[ok])[0, 1] > .9:
                break
        else:
            days[x["at"]].append(x)
            out.append(x)
    return sorted(out, key=lambda x: (x["at"], x["sym"]))


def lead(x):
    """What the rule made more than the fund, after costs"""
    b, e = EARLY - BEFORE, EARLY + AFTER
    return x["a"][e] / x["a"][b] * (1 - SIDE) / (1 + SIDE) - 1 - (x["fa"][e] / x["fa"][b] * (1 - FUND) ** 2 - 1)


def extra(x):
    """The same before costs, minus what this stock made more than the fund in as many normal days. nan if those days aren't there."""
    a, b = (EARLY + n for n in NORMAL)
    normal = (math.log(x["c"][b] / x["c"][a]) - math.log(x["fc"][b] / x["fc"][a])) / (b - a) * (BEFORE + AFTER)
    b, e = EARLY - BEFORE, EARLY + AFTER
    return math.log(x["a"][e] / x["a"][b]) - math.log(x["fa"][e] / x["fa"][b]) - normal


def t_by_month(v, months):
    """The t of an average, if everything in one month counts as one bet"""
    v, box = np.asarray(v, float), defaultdict(float)
    for x, m in zip(v - v.mean(), months):
        box[m] += x
    wide = sum(x * x for x in box.values()) ** .5
    return float(v.sum() / wide) if wide else 0.


def years(rows, leads, part=PART):
    """{year: how far an account was ahead}. Equal parts if more are open at once than the account has room for."""
    out = dict.fromkeys(range(FIRST, ERAS[-1][2] + 1), 0.)
    first, last = np.array([x["at"] - BEFORE for x in rows]), np.array([x["at"] + AFTER for x in rows])
    for i, (x, v) in enumerate(zip(rows, leads)):
        full = max(int(((first <= d) & (last >= d)).sum()) for d in range(first[i], last[i] + 1))
        out[int(x["day"][:4])] += min(part, 1 / full) * v
    return out


def era_means(v, year):
    return [(n, float(np.mean([x for x, y in zip(v, year) if a <= y <= b]))) if any(a <= y <= b for y in year) else (n, float("nan")) for n, a, b in ERAS]


def first_verdict(rows):
    v, year, month = np.array([lead(x) for x in rows]), [int(x["day"][:4]) for x in rows], [x["day"][:7] for x in rows]
    more = [(extra(x), m) for x, m in zip(rows, month)]
    more = [(x, m) for x, m in more if np.isfinite(x)]
    eras, acc = era_means(v, year), np.array(list(years(rows, v).values()))
    rest = np.sort(v)[:len(v) - math.ceil(BEST * len(v))]
    t, t2 = t_by_month(v, month), t_by_month(*zip(*more))
    parts = dict(enough=len(v) >= SPLITS, always=all(x > 0 for _, x in eras) and t >= T, special=t2 >= T_NORMAL,
                 account=bool(acc.mean() >= LEAD and acc[-LAST:].mean() >= LEAD and (acc > 0).mean() >= YEARS), not_a_few=bool(rest.mean() > 0))
    return dict(splits=len(v), mean=float(v.mean()), middle=float(np.median(v)), better=float((v > 0).mean()), eras=eras, t=t, more=float(np.mean([x for x, _ in more])), t_more=t2, account=float(acc.mean()),
                account_last=float(acc[-LAST:].mean()), ahead=float((acc > 0).mean()), worst_year=float(acc.min()), without_best=float(rest.mean()), years=acc.tolist(), parts=parts, passed=all(parts.values()))


def path(rows, a=-20, b=60):
    """The average lead over the fund from day a on, before costs, by closing prices"""
    x = np.array([np.log(r["c"][EARLY + a:EARLY + b + 1] / r["c"][EARLY + a]) - np.log(r["fc"][EARLY + a:EARLY + b + 1] / r["fc"][EARLY + a]) for r in rows])
    return np.nanmean(x, 0)


# ---- the year after ----------------------------------------------------------------------------------------------
def seen(table, days):
    """{report day: the companies whose shares were split since the report before}. The growth in the table counts splits, the prices don't."""
    out = {}
    for a, b in zip(days, days[1:]):
        then = {r["id"]: r["price"] for r in table.get(b, [])}
        for r in table[a]:
            if r["next"] and r["id"] in then:
                n = r["next"] * r["price"] / then[r["id"]]
                if n > 1.2 and min(abs(math.log(n / x)) for x in RATIOS) < .004:
                    out.setdefault(b, set()).add(r["id"])
    return out


def split_lately(table, days, when, d):
    ids = set().union(*(when.get(e, set()) for e in days if e <= d and Y.span(e, d) < AGE))
    return ids, [r for r in table[d] if r["id"] in ids and r["price"] >= LEAST and not r["second"]]


def against_twins(table, days, index, when):
    """[(year, average growth of those that split minus that of the companies most like them)], one line for each report"""
    out = []
    for d, n in zip(days, days[1:]):
        ids, mine = split_lately(table, days, when, d)
        move = index[n] / index[d]
        others = sorted((r["year"], r["next"] if r["next"] is not None else move) for r in table[d] if r["id"] not in ids and r["year"] is not None and r["price"] >= LEAST and not r["second"])
        if not others:
            continue
        grown, nxt, leads = np.array([x[0] for x in others]), np.array([x[1] for x in others]), []
        for r in mine:
            if r["year"] is not None and r["next"] is not None:
                near = np.argsort(np.abs(grown - r["year"]), kind="stable")[:TWINS]
                leads.append(r["next"] - nxt[near].mean())
        if leads:
            out.append((int(n[:4]), float(np.mean(leads))))
    return out


def second_verdict(table, days, index):
    when = seen(table, days)
    chosen = {d: split_lately(table, days, when, d)[1] for d in days[:-1]}
    v, twins = Y.verdict(chosen, days, index, LESS, PART), against_twins(table, days, index, when)
    year, x = zip(*twins)
    eras, x = era_means(x, year), np.array(x)
    t = float(x.mean() / x.std(ddof=1) * len(x) ** .5)
    v["twins"] = dict(eras=eras, mean=float(x.mean()), t=t, reports=len(x))
    v["parts"]["twins"] = all(y > 0 for _, y in eras) and t >= T_TWINS
    v["passed"], v["owned"] = all(v["parts"].values()), {d: len(x) for d, x in chosen.items()}
    return v


def main():
    rows, _ = splits_with_prices()
    no = [why_not(x) for x in rows]
    good = once([x for x, w in zip(rows, no) if w is None])
    print(f"{len(rows)} splits with a price around them.", {w: no.count(w) for w in sorted({w for w in no if w})}, f"| {no.count(None) - len(good)} are the same company twice")
    v = first_verdict(good)
    print(f"\nFIRST TRY, the days around the split: {'PASSED' if v['passed'] else 'failed'} {v['parts']}")
    print(f"   {v['splits']} splits, {v['mean']:+.2%} on average after costs, middle {v['middle']:+.2%}, {v['better']:.0%} better than the fund, t {v['t']:.1f}; " + ", ".join(f"{n} {x:+.2%}" for n, x in v["eras"]))
    print(f"   more than in normal days {v['more']:+.2%} (t {v['t_more']:.1f}); without the best 2% {v['without_best']:+.2%}")
    print(f"   account: {v['account']:+.2%} a year, last 10 years {v['account_last']:+.2%}, ahead in {v['ahead']:.0%} of the years, worst {v['worst_year']:+.1%}")
    print("   by year: " + " ".join(f"{y}:{x:+.1%}" for y, x in zip(range(FIRST, ERAS[-1][2] + 1), v["years"])))
    table, (days, index, _) = Y.load(), Y.levels()
    w = second_verdict(table, days, index)
    Y.show(w, f"SECOND TRY, the year after, {'PASSED' if w['passed'] else 'failed'} {w['parts']}")
    print(f"   against its twins {w['twins']['mean']:+.2%} until the next report, t {w['twins']['t']:.1f}; " + ", ".join(f"{n} {x:+.2%}" for n, x in w["twins"]["eras"]))
    print("\nOnly for information:")
    for name, a, b in (*ERAS, ("last 10 years", 2017, 2026)):
        p = path([x for x in good if a <= int(x["day"][:4]) <= b])
        print(f"   {name}, average lead since 20 days before, before costs: " + ", ".join(f"day {k:+d} {p[k + 20]:+.1%}" for k in (-10, -6, -3, -1, 0, 1, 3, 5, 10, 20, 40, 60)))
    big = [x for x in good if np.nanmedian(x["usd"][EARLY - BEFORE - USUAL:EARLY - BEFORE]) >= MANY]
    z = first_verdict(big)
    print(f"   only stocks with $100 million a day: {z['splits']} splits, {z['mean']:+.2%} on average, t {z['t']:.1f}; " + ", ".join(f"{n} {x:+.2%}" for n, x in z["eras"]))
    json.dump(dict(first=v, second=w, big=z, each=[dict(sym=x["sym"], day=x["day"], ratio=x["ratio"], lead=lead(x)) for x in good]), open(config.data_dir("lab") / "splits.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
