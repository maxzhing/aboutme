"""The lab: all three versions next to each other, on the same years. `python -m engine.lab_three`

THE PLAN, written down and committed before any of these numbers was looked at (December 26, 2026).

Why. The owner wants all three versions at the top of the first page, compared with everything, and every number honest. So far the app couldn't do that. It says 1999 to 2026 for short term, 2010 to 2026 for
long term and 2001 to 2026 for the special offers, and those years weren't equally good.

This isn't a search. No rule is changed and no new one is tried, so the count of tries stays the same. It only cuts results that exist already at the same days.

WHAT IS COMPARED
  Short term and long term: the whole program as it is today, with real company reports, on the companies that were in the S&P 500 on each day. These are the runs whose end stands in PROGRESS.md already:
    short term $48,291, $59,439 and $54,205, long term $42,055, $34,168 and $48,389. If they don't come out the same again, to the dollar, this stops with an error.
  Special offers: the 265 old offers that the tested rules bought (`lab_fee.rows`). $5,000 at the start of each year, at most half of it in one offer, at most 99 shares, and the rest in the fund. That's what the
    third practice account does. Once without a broker's fee, and once with $38 for each offer.
  The S&P 500 fund, with its dividends.
  Random stocks: the typical one of 1,000 pickers, who buy other companies from the same list each time the long-term version buys.

WHICH YEARS. From January 4, 2010, because the company reports that long term needs don't go back further, to November 20, 2026. November 11, 2020 to January 3, 2021 is missing between the two price files, so it's
left out for all of them. Three periods, the same for all: since 2010, the last 10 calendar years (from 2017 on), and since 2023. The table of the special offers had the last two already.

WHAT THE APP SHOWS, whatever comes out:
  1. what each one made a year in all three periods, in one table with the fund and the random stocks,
  2. in how many of the 17 calendar years each one was ahead of the fund, and its worst year,
  3. every single year, in a table that can be opened,
  4. right next to short term's number the one of the fairer test with all the companies that failed (`lab_short.py`: 9.2% a year against 9.3% from 1995 to 2026), and the same test cut to the years since 2010,
  5. one sentence for each version that says how it did in the hardest exam that it had. Those are decided already. Short term failed its fair exam (round thirty). Long term's main idea failed its own (round
     fifteen), and its analysts showed no clear skill. The special offers passed four exams on offers that nobody had looked at (rounds 16, 17, 21 and 24), but they got weaker, and a fee can eat the lead.
Nobody gets called the winner because of a number in this table alone. Short term's rule was chosen on some of the same years, and companies that failed are partly missing from its prices.

ONLY FOR INFORMATION: the special offers with $100, $500 and $1,000, because whoever starts with little money should know what's left of the lead then.

THE RESULT (December 26, 2026, past-data test). A year, since 2010 | in the last 10 years | since 2023, then the years ahead of the fund and the worst year:
  short term                    19.4% | 23.9% | 37.1%    12 of 17    -23.1% (2011)    deepest fall 38%
  long term                     13.8% | 15.7% | 25.6%    10 of 17    -15.2% (2022)    deepest fall 33%
  special offers, no fee        25.9% | 21.5% | 21.0%    16 of 17     -5.1% (2022)
  special offers, $38 each      17.8% | 15.8% | 18.0%    12 of 17    -12.7% (2022)
  the S&P 500 fund              13.0% | 13.3% | 17.8%                -18.2% (2022)    deepest fall 34%
  random stocks                 10.2% |  9.7% | 11.4%     6 of 17    -12.7% (2022)
  Short term in the fairer test, with the companies that failed and without dividends: 10.4% a year since 2010, the fund 12.2%, ahead in 6 of 16 years. So its 19.4% proves nothing, and it never stands alone.
  Special offers with little money, a year since 2010, without a fee | with $38 each: $100 25.6% | everything lost, $500 28.4% | everything lost, $1,000 29.6% | -9.9%.
  181 of the 185 offers since 2010 fit into the $5,000 account.
Counted afterwards, because the owner asked what the special offers are (`made`): 235 of the 265 old offers made money at all without a fee, 30 lost some, and the worst one lost 47%."""
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date

import numpy as np

from . import backtest, config, history, lab_fee, lab_offers, lab_people, lab_right, lab_short, pastfacts
from .lab_fair import account, by_year, levels, load, span

SHORT = (48291, 59439, 54205)                                             # what $20,000 became in short term, in the three parts of the same run
PERIODS = {"since 2010": 2010, "the last 10 years": 2017, "since 2023": 2023}
YEARS = range(2010, 2027)
START, PART, FEE, SMALL = 5000, .5, 38, (100, 500, 1000)
NAMES = ("short", "long", "offers", "offers_fee", "fund", "random")


class Years(backtest.Replay):
    """The same replay. It also writes down where the random pickers stood at the end of each year."""

    def day(self, t):
        super().day(t)
        self.ends = getattr(self, "ends", {}) | {int(str(self.m.days[t])[:4]): self.rand["long"].copy()}


def era(e):
    _, which, a, b = e[:4]
    m = history.load(which)
    m.book = pastfacts.book(m)[0]
    lab_people.add_clues(m, which)
    r = Years(m, config.load(), config.kit()["votes"], backtest.WITH_FILINGS).run(a, b)
    return {k: [(x["day"], x["ai"] / 100, x["fund"] / 100) for x in v] for k, v in r.rows.items()}, r.ends


def made():
    """(old offers that brought more than they cost, all of them, the worst result), without a broker's fee"""
    _, end, _ = lab_offers.fund()
    gains = [lead + end[back] / end[b] * (1 - lab_offers.FUND) ** 2 - 1 for b, back, _, lead, *_ in lab_fee.rows()]
    return int(sum(g > 0 for g in gains)), len(gains), float(min(gains))


def yearly(line):
    """{year: what $1 became in it} from [(day, value)], which starts at 1"""
    end, out, before = {int(d[:4]): v for d, v in line}, {}, 1.
    for y, v in end.items():
        out[y], before = v / before, v
    return out


def programs():
    """{name: {year: what $1 became}} of both big versions, the fund and the typical random picker, {period: what $1 became with the typical one}, and the deepest falls"""
    out, typical, path = {k: {} for k in ("short", "long", "fund", "random")}, [], {k: [1.] for k in ("short", "long", "fund")}
    with ProcessPoolExecutor(3) as pool:
        for i, (rows, ends) in enumerate(pool.map(era, backtest.FILED_ERAS)):
            money = [round(20000 * x) for x in (rows["short"][-1][1], rows["long"][-1][1], rows["long"][-1][2], float(np.median(ends[max(ends)])))]
            assert money == [SHORT[i], *lab_right.FILED[i][2:5]], f"{money} isn't what the notes say"
            assert max(abs(a[2] - b[2]) for a, b in zip(rows["short"], rows["long"])) < 1e-9 and len(rows["short"]) == len(rows["long"]), "both versions need the same fund"
            lines = dict(short=[x[:2] for x in rows["short"]], long=[x[:2] for x in rows["long"]], fund=[(d, f) for d, _, f in rows["long"]])
            for k, line in lines.items():
                out[k] |= yearly(line)
                path[k] += [path[k][-1] * v for _, v in line]
            before = 1.
            for y, v in ends.items():
                out["random"][y], before = float(np.median(v / before)), v
            typical.append(ends)
    whole = [float(np.median(x[max(x)])) for x in typical]
    late = float(np.median(typical[2][2026] / typical[2][2022]))
    fall = lambda v: float((1 - np.array(v) / np.maximum.accumulate(v)).max())
    return out, {2010: float(np.prod(whole)), 2017: whole[1] * whole[2], 2023: late}, {k: fall(v) for k, v in path.items()}


def length(first):
    """The years from the start of `first` to the end, without the hole between the price files"""
    days = sum((date.fromisoformat(b) - date.fromisoformat(a)).days for a, b, *_ in lab_right.FILED if int(b[:4]) >= first and int(a[:4]) >= first)
    return (days or (date(2026, 11, 20) - date(first - 1, 12, 30)).days) / 365.25


def offers(fund, start, fee, part=PART):
    """{year: what $1 became}: the fund, and on top of it what the offers of that year brought"""
    days, inside = lab_offers.fund()[0], [(np.datetime64(a), np.datetime64(b)) for a, b, *_ in lab_right.FILED]
    r = [x for x in lab_fee.rows() if any(a <= days[x[0]] and days[x[1]] <= b for a, b in inside)]
    lead, took = lab_fee.account(r, start, part, fee, look=False, years=YEARS)
    return {y: fund[y] + float(x) for y, x in zip(YEARS, lead)}, int(took.sum()), len(r)


def fair():
    """The fairer test of short term, without dividends: all of it, and only since 2010"""
    (days, index, stop), out = levels(), {}
    chosen = lab_short.choices(load(), days, stop, lab_short.industries())
    line, owned = account(chosen, days, index, lab_short.LESS), {n[:4] for d, n in zip(days, days[1:]) if chosen[d]}          # years in which all the money waits in the fund don't count, as in round thirty
    for name, first in (("all", days[0]), ("since 2010", max(d for d in days if d <= "2010-01-04"))):
        a, b = line[first], line[days[-1]]
        lead = [v for y, v in by_year(line).items() if y in owned and int(y) >= int(first[:4]) + (name != "all")]
        out[name] = dict(first=first, last=days[-1], short=(b[0] / a[0]) ** (1 / span(first, days[-1])) - 1, fund=(b[1] / a[1]) ** (1 / span(first, days[-1])) - 1, ahead=sum(v > 0 for v in lead), of=len(lead))
    return out


def main():
    x, typical, falls = programs()
    x["offers"], took, of = offers(x["fund"], START, 0)
    x["offers_fee"] = offers(x["fund"], START, FEE)[0]
    grew = lambda k, first: typical[first] if k == "random" else float(np.prod([x[k][y] for y in YEARS if y >= first]))
    out = dict(first=lab_right.FILED[0][0], last=lab_right.FILED[-1][1], fee=FEE, start=START, part=PART, offers=of, took=took,
               a_year={k: [grew(k, first) ** (1 / length(first)) - 1 for first in PERIODS.values()] for k in NAMES},
               ahead={k: sum(x[k][y] > x["fund"][y] for y in YEARS) for k in NAMES if k != "fund"}, of=len(YEARS), worst={k: min((x[k][y] - 1, y) for y in YEARS) for k in NAMES},
               falls=falls, years=[[y, *(x[k][y] - 1 for k in NAMES)] for y in YEARS], fair=fair(),
               small={str(m): {str(f): [(float(np.prod([max(0., v[y]) for y in YEARS if y >= first])) ** (1 / length(first)) - 1) for first in PERIODS.values()] + [n] for f in (0, FEE) for v, n, _ in [offers(x["fund"], m, f)]} for m in SMALL})
    # fees can take more than there is. Then nothing is left, and that's -100%
    print(f"PAST-DATA TEST, {out['first']} to {out['last']}. What each one made a year " + " | ".join(PERIODS) + f", and in how many of {len(YEARS)} years it was ahead of the fund")
    for k in NAMES:
        print(f"   {k:<11}" + " | ".join(f"{v:6.1%}" for v in out["a_year"][k]) + f"   {out['ahead'].get(k, ''):>3}   worst year {out['worst'][k][0]:+.1%} ({out['worst'][k][1]})" + (f"   deepest fall {falls[k]:.0%}" if k in falls else ""))
    print("   year  " + "".join(f"{k:>12}" for k in NAMES))
    for r in out["years"]:
        print(f"   {r[0]}  " + "".join(f"{v:12.1%}" for v in r[1:]))
    print(f"   {took} of {of} offers fit into the account. The fairer test of short term:", {k: {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()} for k, v in out["fair"].items()})
    print("   with little money, the special offers a year (without a fee, with $38), and how many offers fit:", {m: {f: [round(z, 3) for z in v] for f, v in w.items()} for m, w in out["small"].items()})
    json.dump(out, open(config.data_dir("lab") / "three.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
