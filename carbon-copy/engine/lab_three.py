"""The lab: all three versions next to each other, on the same years. `python -m engine.lab_three`

THE PLAN, written down and committed before any of these numbers was looked at (December 26, 2026).

Why. The owner wants all three versions at the top of the first page, compared with everything, and every number honest. So far the app couldn't do that. It says 1999 to 2026 for short term, 2010 to 2026 for
long term and 2001 to 2026 for the special offers, and those years weren't equally good.

This isn't a search. No rule is changed and no new one is tried, so the count of tries stays the same. It only cuts results that exist already at the same days.

WHAT IS COMPARED
  Short term and long term: the whole program as it is today, with real company reports, on the companies that were in the S&P 500 on each day. These are the runs whose end stands in PROGRESS.md already:
    short term $48,291, $59,439 and $54,205, long term $42,055, $34,168 and $47,402. If they don't come out the same again, to the dollar, this stops with an error.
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
  long term                     14.0% | 15.2% | 16.7%    11 of 17    -15.1% (2022)    deepest fall 33%    (13.7%, 15.5% and 24.9% with S&P 500 companies only)
  special offers, no fee        25.9% | 21.5% | 21.0%    16 of 17     -5.1% (2022)
  special offers, $38 each      17.8% | 15.8% | 18.0%    12 of 17    -12.7% (2022)
  the S&P 500 fund              13.0% | 13.3% | 17.8%                -18.2% (2022)    deepest fall 34%
  random stocks                  7.6% |  6.0% | 13.1%     4 of 17    -21.7% (2022)     (10.2%, 9.7% and 12.0% with S&P 500 companies only)
  Short term in the fairer test, with the companies that failed and without dividends: 10.4% a year since 2010, the fund 12.2%, ahead in 6 of 16 years. So its 19.4% proves nothing, and it never stands alone.
  Special offers with little money, a year since 2010, without a fee | with $38 each: $100 25.6% | everything lost, $500 28.4% | everything lost, $1,000 29.6% | -9.9%.
  181 of the 185 offers since 2010 fit into the $5,000 account.
Counted afterwards, because the owner asked what the special offers are (`made`): 235 of the 265 old offers made money at all without a fee, 30 lost some, and the worst one lost 47%.

CHANGED ON THE SAME DAY, after round thirty-two (`lab_list.py`), because the table wasn't fair to the reader. Long term stood there with S&P 500 companies only, but the real one may buy from about 1,750 stocks.
From April 2, 2012 on there are company reports for all of them now. So from that day on long term is shown as it really runs: a quarter of the money at the start of each period in each of the four runs of round
thirty-two, which decide on different days of the week. Before that day it still has S&P 500 companies only. The random stocks come from the same list as long term each time. Both results were known when this was
decided. It was decided because it's the real list, and it makes long term look worse: 24.9% a year since 2023 with S&P 500 companies only, and 16.7% with the real list."""
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date

import numpy as np

from . import backtest, config, history, lab_fee, lab_list, lab_offers, lab_people, lab_right, lab_short, pastfacts
from .lab_fair import account, by_year, levels, load, span

SHORT = (48291, 59439, 54205)                                             # what $20,000 became in short term, in the three parts of the same run
REAL = ((39934, 37508, 33690, 35994), (38923, 43023, 43118, 45654), (39367, 33873, 33974, 41120))      # and in long term as it really runs, in the four runs of each period of round thirty-two
CUT = lab_list.ERAS[0][2]                                                 # the day from which on there are company reports for the smaller companies too
PERIODS = {"since 2010": 2010, "the last 10 years": 2017, "since 2023": 2023}
YEARS = range(2010, 2027)
START, PART, FEE, SMALL = 5000, .5, 38, (100, 500, 1000)
NAMES = ("short", "long", "offers", "offers_fee", "fund", "random")


class Years(backtest.Replay):
    """The same replay. It also writes down where the random pickers stood at the end of each year, and on the day of the change."""

    def day(self, t):
        super().day(t)
        d = str(self.m.days[t])
        self.ends = getattr(self, "ends", {}) | {k: self.rand["long"].copy() for k in (int(d[:4]), *([CUT] if d == CUT else []))}


class Real(Years, lab_list.Weeks):
    """Long term as it really runs. It can decide on an earlier day of the week, as in round thirty-two."""


def era(e):
    _, which, a, b = e[:4]
    m = history.load(which)
    m.book = pastfacts.book(m)[0]
    lab_people.add_clues(m, which)
    r = Years(m, config.load(), config.kit()["votes"], backtest.WITH_FILINGS).run(a, b)
    return {k: [(x["day"], x["ai"] / 100, x["fund"] / 100) for x in v] for k, v in r.rows.items()}, r.ends


def real(args):
    (_, which, a, b), late = args
    r = Real(lab_list.market(which, a, b)[0], config.load(), config.kit()["votes"], backtest.WITH_FILINGS, pickers=lab_list.PICKERS, late=late).run(a, b)
    return [(x["day"], x["ai"] / 100) for x in r.rows["long"]], r.ends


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
    with ProcessPoolExecutor(3) as pool:
        index = list(pool.map(era, backtest.FILED_ERAS))
        runs = list(pool.map(real, [(e, k) for e in lab_list.ERAS for k in lab_list.LATE]))
    n = len(lab_list.LATE)
    runs = [runs[i:i + n] for i in range(0, len(runs), n)]
    for i, (rows, ends) in enumerate(index):
        money = [round(20000 * x) for x in (rows["short"][-1][1], rows["long"][-1][1], rows["long"][-1][2], float(np.median(ends[max(k for k in ends if k != CUT)])))]
        assert money == [SHORT[i], *lab_right.FILED[i][2:5]], f"{money} isn't what the notes say"
        assert max(abs(a[2] - b[2]) for a, b in zip(rows["short"], rows["long"])) < 1e-9 and len(rows["short"]) == len(rows["long"]), "both versions need the same fund"
        assert (now := tuple(round(20000 * line[-1][1]) for line, _ in runs[i])) == REAL[i], f"{now} isn't what round thirty-two says"
    return together(index, runs)


def together(index, runs):
    """The older runs with S&P 500 companies up to the day of the change, and from then on the four runs with the real list"""
    out, path = {k: {} for k in ("short", "long", "fund", "random")}, {k: [1.] for k in ("short", "long", "fund")}

    def add(k, line):
        for y, v in yearly(line).items():
            out[k][y] = out[k].get(y, 1.) * v
        path[k] += [path[k][-1] * v for _, v in line]
    for rows, _ in index:
        add("short", [x[:2] for x in rows["short"]])
        add("fund", [(d, f) for d, _, f in rows["long"]])
    add("long", [x[:2] for x in index[0][0]["long"] if x[0] <= CUT])
    for part in runs:
        add("long", [(x[0][0], sum(v for _, v in x) / len(x)) for x in zip(*(line for line, _ in part))])
    middle = lambda x: float(np.median(x))
    old = index[0][1]
    pickers = [{2010: old[2010], 2011: old[2011], 2012: old[CUT]}] + [{y: np.concatenate([ends[y] for _, ends in part]) for y in part[0][1] if y != CUT} for part in runs]
    for ends in pickers:
        before = 1.
        for y, v in ends.items():
            out["random"][y], before = out["random"].get(y, 1.) * middle(v / before), v
    whole = [middle(x[max(x)]) for x in pickers]
    fall = lambda v: float((1 - np.array(v) / np.maximum.accumulate(v)).max())
    return out, {2010: float(np.prod(whole)), 2017: whole[2] * whole[3], 2023: middle(pickers[3][2026] / pickers[3][2022])}, {k: fall(v) for k, v in path.items()}


def length(first):
    """The years from the start of `first` to the end, without the hole between the price files"""
    days = sum((date.fromisoformat(b) - date.fromisoformat(a)).days for a, b, *_ in lab_right.FILED if int(b[:4]) >= first and int(a[:4]) >= first)
    return (days or (date(2026, 11, 20) - date(first - 1, 12, 30)).days) / 365.25


def other_days():
    """What long term made a year from the day of the change on, in the worst and in the best of the four runs"""
    days = sum((date.fromisoformat(b) - date.fromisoformat(a)).days for _, _, a, b in lab_list.ERAS)
    each = [float(np.prod([part[k] / 20000 for part in REAL])) ** (365.25 / days) - 1 for k in range(len(lab_list.LATE))]
    return [min(each), max(each)]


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
               falls=falls, since=CUT, days=other_days(), years=[[y, *(x[k][y] - 1 for k in NAMES)] for y in YEARS], fair=fair(),
               small={str(m): {str(f): [(float(np.prod([max(0., v[y]) for y in YEARS if y >= first])) ** (1 / length(first)) - 1) for first in PERIODS.values()] + [n] for f in (0, FEE) for v, n, _ in [offers(x["fund"], m, f)]} for m in SMALL})
    # fees can take more than there is. Then nothing is left, and that's -100%
    print(f"PAST-DATA TEST, {out['first']} to {out['last']}. What each one made a year " + " | ".join(PERIODS) + f", and in how many of {len(YEARS)} years it was ahead of the fund")
    for k in NAMES:
        print(f"   {k:<11}" + " | ".join(f"{v:6.1%}" for v in out["a_year"][k]) + f"   {out['ahead'].get(k, ''):>3}   worst year {out['worst'][k][0]:+.1%} ({out['worst'][k][1]})" + (f"   deepest fall {falls[k]:.0%}" if k in falls else ""))
    print(f"   Long term with its real list since {CUT}, by the day of the week on which it decides: {out['days'][0]:.1%} to {out['days'][1]:.1%} a year")
    print("   year  " + "".join(f"{k:>12}" for k in NAMES))
    for r in out["years"]:
        print(f"   {r[0]}  " + "".join(f"{v:12.1%}" for v in r[1:]))
    print(f"   {took} of {of} offers fit into the account. The fairer test of short term:", {k: {a: round(b, 4) if isinstance(b, float) else b for a, b in v.items()} for k, v in out["fair"].items()})
    print("   with little money, the special offers a year (without a fee, with $38), and how many offers fit:", {m: {f: [round(z, 3) for z in v] for f, v in w.items()} for m, w in out["small"].items()})
    json.dump(out, open(config.data_dir("lab") / "three.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
