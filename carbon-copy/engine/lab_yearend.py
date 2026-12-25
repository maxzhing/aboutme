"""The lab, twenty-seventh round: funds that people sell for the tax at the end of the year. `python -m engine.lab_yearend`

THE PLAN, written down and committed before any result was seen (December 25, 2026). Until now only the number of funds was looked at, and how many of them were down for the year.

Why this one. Whoever sells a fund at a loss before New Year pays less tax. Closed-end funds belong mostly to small savers, and many of them think of that in December. So the losers of the year can get too cheap then, and
nobody big buys them up, because these funds are too small for big investors. In January the selling stops. Brauer and Chang (1990) saw that the prices of such funds rise in January and the things inside them don't. Starks, Yong
and Zheng (2006) saw it in funds of city and state bonds, 2.2% in January on average, and the selling for the tax explained most of it. Carrion and Zhang (2024) looked at 19 more years and found that it had become stronger. And the
next chance is three days away: Monday, December 28.

WHICH FUNDS. The 426 closed-end funds of round thirteen (`lab_funds.py`), with the same three conditions on the day of the decision: 2 years of prices, a price of at least $5.50, and at least $200,000 traded a day.

THE RULE (one try, nothing is searched).
  On the fifth-last trading day of the year, after the close, the 10 funds with the worst result since New Year are picked, dividends included. A fund that isn't down for the year isn't bought.
  On the next trading day each of them gets a tenth of the money, at the average price of that day.
  On the last trading day of January all of them are sold, at the average price of that day.
  Money without a place stays in the S&P 500 fund, and for the rest of the year all of it is there. Each trade in such a fund costs 0.15%, as in round thirteen, because they trade less than big stocks.
The result of a year is how much more the whole account has at the end of January than if it had stayed in the S&P 500 fund.

WHICH YEARS. All 24 turns of the year from December 2002 to January 2026. Before that the file has no two years of prices.

IT PASSES IF all of this is true, after costs:
  1. on average it's at least 1% ahead of the S&P 500 fund, and the t of the 24 results is at least 2, and
  2. on average it's ahead in each of three stretches: bought in 2002 to 2009, in 2010 to 2017 and in 2018 to 2025, and
  3. it's ahead in at least 3 of 4 years, and
  4. on average it's still ahead without its 2 best years, and
  5. on average its funds also did better than all usable funds in each of the three stretches. If they didn't, it isn't the selling for the tax.
A t of 2 is asked and not 3, because the idea comes from three studies and not from a search here. But they looked at many of the same years, so it's no fresh exam either.

WHAT HAPPENS THEN. If it passes, the app shows the ten funds this weekend, in plain words: what to buy on Monday, when to sell, and what it did in this test. No practice account buys them unless the owner wants that. If it fails,
nothing changes.

ONLY FOR INFORMATION, nothing is decided with it: 20 funds and not 10, all usable funds together, the ten best funds of the year, trades that cost 0.5% each, and the same rule at the end of the eleven other months. If it's the tax,
those months shouldn't show it.

THE CATCHES. Some funds that ended are missing from the list (see round thirteen). Most of these funds hold bonds, so in a January in which stocks jump, the account falls behind however well the funds do. Many of them borrow money to
own more, so they fall harder in a crash. And 24 results are few.

A pass is still only a past-data test.

THE RESULT (December 25, 2026, one run, nothing changed afterwards). IT FAILED, parts 3 and 5. The 24 turns of the year, after costs:
                       over the S&P 500 fund     over all usable funds
  all 24               +3.62% (t 3.7)            +0.90% (t 1.1)
  2002 to 2009         +4.66%                    -0.79%
  2010 to 2017         +3.68%                    +2.15%
  2018 to 2025         +2.51%                    +1.34%
It was ahead in 16 of 24 years, and 18 were needed. Without its 2 best years it's +2.66%. The worst was -4.4% (January 2024), the best +15.4% (January 2009).
For information: 20 funds +3.06% (ahead in 18 years), all usable funds together +2.89% without costs (18 years; +5.88%, +1.54%, +1.25%), the ten best funds of the year +2.52% (18 years), trades at 0.5% each +2.97%. At the end of
the other eleven months the same rule made between -2.79% (September) and +3.21% (March), and -0.23% on average.

WHAT IT SAYS. The turn of the year really was good for these funds, and that's what the three studies say too. But it wasn't steady: most of them hold bonds, so whether the account was ahead depended on what the S&P 500 itself did in
January. And it wasn't only the losers: the funds that had the best year did well too, and until 2009 all funds together did better than the losers. So nothing changes in the program, as the plan says.

ONE FRESH EXAM. `lab_yearend.csv` holds what this rule ("losers") and the one of round twenty-eight ("alike") would buy on Monday, December 28, 2026, by the closing prices of December 24. It was written down and committed on December
25, and `exam` below, which looks at it after January 29, 2027, too (Lab workflow, `what` = yearend). It's one year only, so it can't turn a fail into a pass. Nobody buys anything because of it."""
import csv
import json
import os
import sys

import numpy as np

from . import config, lab_funds as F, lab_offers as O

LIST = os.path.join(os.path.dirname(__file__), "lab_yearend.csv")
LAST, BUY, FIRST, FINAL = 5, 10, 2002, 2025
ERAS = (("2002 to 2009", 2002, 2009), ("2010 to 2017", 2010, 2017), ("2018 to 2025", 2018, 2025))
NEED, T, YEARS, BEST = .01, 2, .75, 2


def windows(days, month=12, first=FIRST, final=FINAL):
    """For the end of this month in every year: (year, the close it's measured from, the decision, the purchase, the sale), as places in the list of days."""
    m, out = days.astype("datetime64[M]"), []
    for y in range(first, final + 1):
        before, now, after = (np.where(m == np.datetime64(f"{y}-{month:02d}") + np.timedelta64(n, "M"))[0] for n in (-12, 0, 1))
        if len(before) and len(now) >= LAST and len(after):
            out.append((y, before[-1], now[-LAST], now[-LAST] + 1, after[-1]))
    return out


def losers(f, ok, start, t, n=BUY):
    """The usable funds that lost the most between the two closes, dividends included. A fund that didn't lose isn't in it."""
    r = np.full(f.shape[1], np.nan)
    r[ok] = f[t, ok] / f[start, ok] - 1
    return [int(j) for j in np.argsort(np.where(np.isfinite(r), r, 9), kind="stable")[:n] if r[j] < 0]


def average_price(c, a, f):
    """The line of each fund with its dividends, at each day's average price."""
    with np.errstate(all="ignore"):
        return np.where(np.isfinite(a / c), np.clip(a / c, .9, 1.1), 1) * f


def turn(data, mid, w, n=BUY, side=F.SIDE, pick=losers):
    """One turn of the year for the whole account: its lead over the S&P 500 fund, its lead over all usable funds in the same places, and what was bought."""
    days, syms, c, a, v, f, spy, avg = data
    y, start, t, b, s = w
    ok = F.usable(c, v, f, t)
    got = pick(f, ok, start, t, n)
    gain, market = mid[s] / mid[b], avg[s] / avg[b]
    keep = (1 - side) / (1 + side) * (1 - O.FUND) ** 2                     # in and out of a fund, and out of the S&P 500 fund and back into it
    lead = sum(gain[j] * keep - market for j in got) / n
    pool = float(np.mean(gain[ok])) if ok.any() else market
    return dict(year=y, decided=str(days[t]), bought=str(days[b]), sold=str(days[s]), usable=int(ok.sum()), lead=float(lead), over=float(lead - len(got) / n * (pool - market)), market=float(market - 1),
                pool=float(pool - 1), picks=[(syms[j], round(float(f[t, j] / f[start, j] - 1), 4), round(float(gain[j] - 1), 4)) for j in got])


def verdict(rows):
    lead, over, y = (np.array([r[k] for r in rows]) for k in ("lead", "over", "year"))
    t = lambda x: float(np.mean(x) / np.std(x, ddof=1) * len(x) ** .5) if np.std(x) else 0.
    per = [(name, float(lead[(y >= a) & (y <= b)].mean()), float(over[(y >= a) & (y <= b)].mean())) for name, a, b in ERAS]
    out = dict(n=len(rows), lead=float(lead.mean()), t=t(lead), over=float(over.mean()), t_over=t(over), ahead=int((lead > 0).sum()), eras=per, without=float(np.sort(lead)[:-BEST].mean()), worst=float(lead.min()), best=float(lead.max()))
    parts = [out["lead"] >= NEED and out["t"] >= T, all(p[1] > 0 for p in per), out["ahead"] >= YEARS * len(rows), out["without"] > 0, all(p[2] > 0 for p in per)]
    return out | dict(parts=[bool(p) for p in parts], passed=bool(all(parts)))


def best(f, ok, start, t, n=BUY):
    """The other end of the list, for comparison: the funds that gained the most."""
    r = np.full(f.shape[1], np.nan)
    r[ok] = f[t, ok] / f[start, ok] - 1
    return [int(j) for j in np.argsort(np.where(np.isfinite(r), -r, 9), kind="stable")[:n] if np.isfinite(r[j])]


def exam(s, bought="2026-12-28", sold="2027-01-29"):
    """The fresh exam, with the live memory's prices: for both lists the lead over the S&P 500 fund, by the same sum as in `turn`, and what each fund did. A list with a missing price has no result.
    Tried on the turn before, whose result was known: -1.80% and +0.35%, and the lab says -1.69% and +0.46%. The memory has the real average price of a day, the lab only had (high + low + close) / 3. With that, both agree within 0.02%."""
    def gain(sym):
        """From the average price of the first day to the average price of the last one, with everything that was paid in between."""
        p = s.rows("SELECT day, c, COALESCE(vw, c) FROM prices WHERE sym=? AND day BETWEEN ? AND ? AND c IS NOT NULL AND src='massive' ORDER BY day", (sym, bought, sold))
        if not p or (p[0][0], p[-1][0]) != (bought, sold):
            return None
        x = p[0][1] / p[0][2] * p[-1][2] / p[-1][1]
        for (a, c0, _), (b, c1, _) in zip(p, p[1:]):
            for kind, v in s.rows("SELECT kind, value FROM actions WHERE sym=? AND day>? AND day<=? ORDER BY kind", (sym, a, b)):
                c1 = c1 + v if kind == "dividend" else c1 * v
            x *= c1 / c0
        return x
    keep, market, out = (1 - F.SIDE) / (1 + F.SIDE) * (1 - O.FUND) ** 2, gain("SPY"), {}
    for form in ("losers", "alike"):
        got = {r["symbol"]: gain(r["symbol"]) for r in csv.DictReader(open(LIST)) if r["form"] == form}
        out[form] = dict(lead=None if None in (market, *got.values()) else sum(g * keep - market for g in got.values()) / BUY, funds=got, market=market)
    return out


def tell(s):
    """The fresh exam in words. The Lab workflow does this with a copy of the live memory (`what` = yearend)."""
    for form, r in exam(s).items():
        print(f"{form}: " + ("no result, because a price is missing" if r["lead"] is None else f"{r['lead']:+.2%} over the S&P 500 fund, which made {r['market'] - 1:+.2%}"))
        print("   " + ", ".join(f"{k} " + ("missing" if g is None else f"{g - 1:+.1%}") for k, g in r["funds"].items()))


def main():
    data = F.load()
    days, _, c, a, _, f, _, _ = data
    mid = average_price(c, a, f)
    rows = [turn(data, mid, w) for w in windows(days)]
    v = verdict(rows)
    print(f"{'PASSED' if v['passed'] else 'failed'}, parts {v['parts']}. {v['n']} turns of the year: {v['lead']:+.2%} on average over the S&P 500 fund (t {v['t']:.1f}), ahead in {v['ahead']}, without the {BEST} best {v['without']:+.2%}, "
          f"worst {v['worst']:+.1%}, best {v['best']:+.1%}. Over all usable funds {v['over']:+.2%} (t {v['t_over']:.1f})")
    for name, x, o in v["eras"]:
        print(f"   {name}: {x:+.2%} over the S&P 500 fund, {o:+.2%} over all usable funds")
    for r in rows:
        print(f"   {r['bought']} to {r['sold']}: lead {r['lead']:+.1%}, the S&P 500 fund {r['market']:+.1%}, all {r['usable']} funds {r['pool']:+.1%}, bought {len(r['picks'])}: " + " ".join(f"{s} {x:+.0%}→{g:+.0%}" for s, x, g in r["picks"]))
    line = lambda v: dict(lead=v["lead"], t=v["t"], ahead=v["ahead"], n=v["n"], eras=v["eras"])
    say = lambda name, v: print(f"   {name}: {v['lead']:+.2%} (t {v['t']:.1f}), ahead in {v['ahead']} of {v['n']}, " + ", ".join(f"{x:+.2%}" for _, x, _ in v["eras"]))
    more = {"20 funds": verdict([turn(data, mid, w, n=20) for w in windows(days)]), "trades cost 0.5% each": verdict([turn(data, mid, w, side=.005) for w in windows(days)]),
            "the ten best of the year": verdict([turn(data, mid, w, pick=best) for w in windows(days)]), "all usable funds, without costs": verdict([r | dict(lead=r["pool"] - r["market"]) for r in rows])}
    print("only for information:")
    for name, x in more.items():
        say(name, x)
    for month in range(1, 12):
        more[f"end of month {month}"] = x = verdict([turn(data, mid, w) for w in windows(days, month) if F.usable(c, data[4], f, w[2]).any()])
        say(f"the same rule at the end of month {month}", x)
    json.dump(dict(rule=v, rows=rows, information={k: line(x) for k, x in more.items()}), open(config.data_dir("lab") / "yearend.json", "w"), indent=1)


if __name__ == "__main__":
    if sys.argv[1:] == ["exam"]:
        from .store import Store
        tell(Store())
    else:
        main()
