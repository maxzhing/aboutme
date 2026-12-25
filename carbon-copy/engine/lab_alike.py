"""The lab, twenty-eighth round: funds that move like the S&P 500, at the turn of the year. `python -m engine.lab_alike`

THE PLAN, written down and committed before any result of this form was seen (December 25, 2026).

Why this one. Round twenty-seven (`lab_yearend.py`) bought the closed-end funds that had lost the most and kept them over the turn of the year. On average that was 3.6% ahead of the S&P 500 fund, but it failed: it was behind in 8 of 24
years. Most of these funds hold bonds, so the result hung on what the S&P 500 itself did in January. The owner wants a lead with little luck in it. So this round takes that luck out: only funds that move like the S&P 500 fund. They
can stand in for it, and then nearly all that's left is the gap between the price of a fund and the things inside it, which is wide in December and closes in January. Round thirteen had the same two forms, "all" and "like".

WHAT I SAW BEFORE THIS PLAN. The whole result of round twenty-seven, so this is no fresh exam: the years are the same, and all usable funds together were 2.9% ahead without costs (5.9%, 1.5% and 1.3% in the three stretches). In its lists
a few funds of this form were visible in one or two years (ADX, GAM, TY and USA in January 2003). For this form itself I only looked at how many such funds there were: 3 or 4 in 2002, 2004, 2005 and 2006, and 11 to 167 in all other years.

THE RULE (one try, no new number). On the fifth-last trading day of the year, after the close, the 10 usable funds are picked whose weekly moves of the last 100 weeks were most like those of the S&P 500 fund, if the correlation is at least
0.75. Everything else is as in round twenty-seven: a tenth of the money each, bought on the next trading day and sold on the last one of January at the average price of the day, 0.15% for each trade, and the rest of the money stays in
the S&P 500 fund. What the funds did during the year doesn't matter.

IT PASSES IF all of this is true for the 24 turns of the year from December 2002 to January 2026, after costs:
  1. on average it's at least 1% ahead of the S&P 500 fund, and the t of the 24 results is at least 3 (more than in round twenty-seven, because the years aren't new to me any more), and
  2. on average it's ahead in each of the three stretches, bought in 2002 to 2009, 2010 to 2017 and 2018 to 2025, and
  3. it's ahead in at least 3 of 4 years, and
  4. on average it's still ahead without its 2 best years, and
  5. the end of December is the best of all twelve ends of a month for the same rule. If it isn't, it has nothing to do with the turn of the year.

WHAT HAPPENS THEN. If it passes, the app shows the ten funds this weekend, in plain words, and says that the first form failed and that this one was tried on the same years. No practice account buys them unless the owner wants that. If it
fails, the idea rests, and nothing changes. Either way the lists of both forms for this turn of the year are written down before Monday, December 28, and looked at again in February. That's a fresh exam, but of one year only.

ONLY FOR INFORMATION, nothing is decided with it: all funds that move like the S&P 500 together, the ten of them with the worst year, trades that cost 0.5% each, and the other eleven months.

A pass is still only a past-data test.

THE RESULT (December 25, 2026, one run, nothing changed afterwards). IT FAILED, parts 1, 3 and 5. After costs it was +0.48% over the S&P 500 fund on average (t 1.5), ahead in 13 of 24 years. In the three stretches +1.06%, +0.18% and
+0.19%, without its 2 best years +0.23%, the worst -1.9%, the best +3.3%. The end of November was just as good (+0.49%).
For information: all funds that move like the S&P 500 together +1.45% without costs (t 3.5, ahead in 16 years), the ten of them with the worst year +1.64% (t 2.5, ahead in 17 years), and trades at 0.5% each -0.15%.

WHAT IT SAYS. Most of the luck is gone, and most of the lead with it. The funds that move most like the S&P 500 are big and well known, and their gap hardly closes at the turn of the year. The lead of round twenty-seven sits in funds that
hold bonds and foreign stocks, and whoever buys those has to live with a January in which the S&P 500 does something else. So the idea rests. The lists of both forms for this turn of the year stand in `lab_yearend.csv`, and
`lab_yearend.exam` looks at them after January 29, 2027."""
import json

import numpy as np

from . import config, lab_funds as F, lab_yearend as Y

T = 3


def alike(data, n=Y.BUY, worst=False):
    """A way to pick for `lab_yearend.turn`: the usable funds that moved most like the S&P 500 fund, or, only for comparison, those of them with the worst year."""
    _, _, _, _, _, f, spy, _ = data

    def pick(f_, ok, start, t, _):
        like = F.behind(f, spy, ok, t)[1]
        order = np.where(like >= F.LIKE, f[t] / f[start] if worst else -like, np.nan)
        return [int(j) for j in np.argsort(np.where(np.isfinite(order), order, 9e9), kind="stable")[:n] if np.isfinite(order[j])]
    return pick


def verdict(rows, other):
    """rows: the turns of the year. other: the average lead of the same rule at the end of each other month."""
    v = Y.verdict(rows)
    parts = [bool(v["lead"] >= Y.NEED and v["t"] >= T), *v["parts"][1:4], bool(v["lead"] > max(other))]
    return v | dict(parts=parts, passed=all(parts))


def main():
    data = F.load()
    days, _, c, a, vol, f, _, _ = data
    mid, pick = Y.average_price(c, a, f), alike(data)
    with np.errstate(all="ignore"):
        rows = [Y.turn(data, mid, w, pick=pick) for w in Y.windows(days)]
        months = {m: Y.verdict([Y.turn(data, mid, w, pick=pick) for w in Y.windows(days, m) if F.usable(c, vol, f, w[2]).any()]) for m in range(1, 12)}
        v = verdict(rows, [x["lead"] for x in months.values()])
        whole = [np.where(F.behind(f, data[6], F.usable(c, vol, f, w[2]), w[2])[1] >= F.LIKE)[0] for w in Y.windows(days)]
        more = {"the ten of them with the worst year": Y.verdict([Y.turn(data, mid, w, pick=alike(data, worst=True)) for w in Y.windows(days)]), "trades cost 0.5% each": Y.verdict([Y.turn(data, mid, w, side=.005, pick=pick) for w in Y.windows(days)]),
                "all of them together, without costs": Y.verdict([r | dict(lead=float((mid[w[4], j] / mid[w[3], j]).mean() - 1 - r["market"]) if len(j) else 0.) for r, w, j in zip(rows, Y.windows(days), whole)])}
    print(f"{'PASSED' if v['passed'] else 'failed'}, parts {v['parts']}. {v['n']} turns of the year: {v['lead']:+.2%} on average over the S&P 500 fund (t {v['t']:.1f}), ahead in {v['ahead']}, without the {Y.BEST} best {v['without']:+.2%}, "
          f"worst {v['worst']:+.1%}, best {v['best']:+.1%}")
    for name, x, _ in v["eras"]:
        print(f"   {name}: {x:+.2%}")
    for r in rows:
        print(f"   {r['bought']} to {r['sold']}: lead {r['lead']:+.1%}, the S&P 500 fund {r['market']:+.1%}, bought {len(r['picks'])}: " + " ".join(f"{s} {g:+.0%}" for s, _, g in r["picks"]))
    say = lambda name, v: print(f"   {name}: {v['lead']:+.2%} (t {v['t']:.1f}), ahead in {v['ahead']} of {v['n']}, " + ", ".join(f"{x:+.2%}" for _, x, _ in v["eras"]))
    print("the same rule at the end of the other months, and only for information the rest:")
    for m, x in months.items():
        say(f"end of month {m}", x)
    for name, x in more.items():
        say(name, x)
    line = lambda v: dict(lead=v["lead"], t=v["t"], ahead=v["ahead"], n=v["n"], eras=v["eras"])
    json.dump(dict(rule=v, rows=rows, months={k: line(x) for k, x in months.items()}, information={k: line(x) for k, x in more.items()}), open(config.data_dir("lab") / "alike.json", "w"), indent=1)


if __name__ == "__main__":
    main()
