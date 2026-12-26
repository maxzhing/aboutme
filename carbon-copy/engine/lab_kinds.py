"""The lab, thirty-seventh round: own the kind of fund that grew the most in the last 12 months. `python -m engine.lab_kinds`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. Rounds thirty-two to thirty-five say where the analysts' half loses: they know a little, but the companies that they pick from, mostly middle and small ones, were far behind the biggest ones since 2012. Before 2012 it was the
other way around, and that lasted for years too. So maybe it's enough to follow the kind of company that is leading, without picking a single stock. That needs one order every few months, it works with $100, and one failed
company can't hurt much.
The idea isn't new. That groups of stocks which did well for a year often go on for a while was shown for industries in 1999 (Moskowitz and Grinblatt) and for groups by size and value in 2002 (Lewellen). Their data ended before
2003. So the years since then are the real exam, because a lead that everybody can read about often goes away.

THE DATA. Kenneth French's groups of US stocks from July 1926 to September 2026, every month, with dividends. They are made from all companies that were listed, so the ones that failed are in them. No test in this project has looked
at this question. (The industries and the strongest tenth of the same library were used for the Rider in the first search.)

THE SIX KINDS OF FUNDS, like the well-known ones that can be bought: big, middle and small companies, each split into growth (expensive compared with what the company owns) and value (cheap).
  big      the largest of French's five size groups        about the S&P 500
  middle   the second largest                              about the S&P MidCap 400
  small    the third and the fourth                        about the S&P SmallCap 600. The smallest group is left out, because no such fund can hold it
  growth   the two most expensive of his five groups, value the two cheapest, in equal parts

THE RULE. At the end of each month, look at how much each kind grew in the last 12 months, and own the best one in the next month. If the best one stays the same, nothing is traded.
2 tries: the best one, and the best two in equal parts. Every trade costs 0.10%, as everywhere here.
0.7% a year is taken off all six kinds. Before the first run only this was measured: three real funds (MDY for the middle, IJR for small, VTV for big value) moved like French's groups, 94% to 98% alike, but made 0.5% to 0.9% a
year less than them, because of their fees and because groups on paper cost nothing. No result of the rule was looked at.
Compared with the S&P 500 fund (its real prices with dividends from the first month that the price file has, and before that French's whole market), and with an equal mix of all six kinds.

IT PASSES IF ALL OF THIS HOLDS for one of the two versions, after costs:
  1. from July 1927 to September 2026 at least 2% a year ahead of the fund, with t of at least 2.5 (that's how far the lead stands out from its own ups and downs),
  2. ahead in each of three parts: until 1962, from 1963 to 2002, and since 2003,
  3. since 2003 at least 1% a year ahead, and ahead in the last 10 years,
  4. at least 1% a year ahead of the equal mix, with t of at least 2. Otherwise it isn't the switching that helps,
  5. the same switches made at other times (moved by 2 years or more, all possible ways) do worse in at least 95 of 100 cases,
  6. the deepest fall at most 10 points deeper than the fund's.
In how many calendar years it was ahead is written down too. The owner wants a lead that's steady.

WHAT HAPPENS THEN. If it passes, it's checked on the real prices of the funds that the open price file has, and then the owner is asked whether it should get a practice account. If it fails, it isn't tried again on these numbers with
another number of months or other kinds.

THE RESULT (December 26, 2026, past-data test, 2 tries). Both versions FAILED. A year, after costs:
                         the best one   the best two   the S&P 500 fund   all six in equal parts
  July 1927 to 1962          9.6%          11.1%            9.0%                9.5%
  1963 to 2002              14.6%          15.0%           10.5%               11.9%
  2003 to Sept 2026         11.2%          11.8%           11.5%               11.2%
  the last 10 years         16.1%          14.3%           15.2%               12.9%
  all 99 years              12.0%          12.8%           10.2%               10.9%
  t against the fund         1.7            2.7
The best two passed five of the six conditions. Over all 99 years they were 2.6% a year ahead, better than the equal mix (t 2.8), and the same switches at other times always did worse. So kinds of companies really do go on for a while.
But it failed the one that counts today: since 2003, the years after the papers, only 0.3% a year was left, and in the last 10 years it was 0.9% a year behind. It was ahead in 56 of 100 calendar years, and in 11 of 24 since 2003."""
import json

import numpy as np

from . import config, history, lab_offers

KINDS = {"big growth": ((4,), (0, 1)), "big value": ((4,), (3, 4)), "middle growth": ((3,), (0, 1)), "middle value": ((3,), (3, 4)), "small growth": ((1, 2), (0, 1)), "small value": ((1, 2), (3, 4))}
BACK, TOPS, SIDE, FEE, SHIFT = 12, (1, 2), .001, .007, 24
PARTS = {"until 1962": (192707, 196212), "1963 to 2002": (196301, 200212), "since 2003": (200301, 999912), "the last 10 years": (201610, 999912)}
LEAD, T, LATER, OVER_MIX, T_MIX, BETTER, DEEPER = .02, 2.5, .01, .01, 2.0, .95, .10       # the pass rule


def six(v):
    """French's 25 groups (5 sizes x 5 prices, smallest and most expensive first) -> the six kinds"""
    return np.column_stack([v[:, [5 * s + b for s in rows for b in cols]].mean(1) for rows, cols in KINDS.values()])


def load():
    """months, the six kinds, the fund. All as fractions a month."""
    history.starter()
    import cleandata as cd
    d, v = cd.table("25_Portfolios_5x5", cd.A)
    e, f = cd.table("F-F_Research_Data_Factors", cd.A)
    whole = dict(zip(e.tolist(), (f[:, 0] + f[:, 3]) / 100))
    days, close, _ = lab_offers.fund()
    month = days.astype("datetime64[M]")
    last = np.flatnonzero(np.r_[month[1:] != month[:-1], False])           # the last day of each month that is over
    real = {int(str(month[b]).replace("-", "")): close[b] / close[a] - 1 for a, b in zip(last[:-1], last[1:])}
    fund = np.array([real.get(q, whole.get(q, np.nan)) for q in d.tolist()])
    ok = np.isfinite(fund) & np.isfinite(six(v)).all(1)
    return d[ok], six(v[ok]) / 100, fund[ok], min(real)


def choose(R, top, back=BACK):
    """What to own in each month: the parts of the six kinds. Only months before it are looked at. Nothing before there are 12 of them."""
    W = np.zeros(R.shape)
    for t in range(back, len(R)):
        W[t, np.argsort(-np.prod(1 + R[t - back:t], 0), kind="stable")[:top]] = 1 / top
    return W


def money(R, W, side=SIDE, fee=FEE):
    """Each month's result after costs. The first purchase costs too."""
    out, had = np.zeros(len(R)), np.zeros(R.shape[1])
    for t in range(len(R)):
        out[t] = (1 - side * np.abs(W[t] - had).sum()) * (1 + W[t] @ R[t] - fee / 12 * W[t].sum()) - 1
        had = W[t] * (1 + R[t])
        had = had / had.sum() if had.sum() > 0 else had
    return out


def a_year(r):
    return float(np.exp(np.log1p(r).mean() * 12) - 1)


def t_of(r, other):
    x = np.log1p(r) - np.log1p(other)
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if x.std() > 0 else 0.0


def fall(r):
    x = np.cumprod(np.r_[1, 1 + r])
    return float((1 - x / np.maximum.accumulate(x)).max())


def years(d, r):
    y = d // 100
    return {int(q): float(np.prod(1 + r[y == q]) - 1) for q in np.unique(y) if (y == q).sum() >= 6}


def moved(R, W, fund):
    """The same switches, made at other times: the lead of every way to move them around the calendar by at least 2 years"""
    n, base = len(R), np.log1p(fund).mean()
    return np.array([(np.log1p(money(R, np.roll(W, k, 0))).mean() - base) * 12 for k in range(SHIFT, n - SHIFT)])


def look(d, R, fund, top):
    W = choose(R, top)
    go = slice(BACK, None)                                                 # the first 12 months are only looked at
    d, r, f, mix = d[go], money(R[go], W[go]), fund[go], money(R[go], np.full(R[go].shape, 1 / R.shape[1]), 0)
    parts = {"all": np.ones(len(d), bool), **{k: (d >= a) & (d <= b) for k, (a, b) in PARTS.items()}}
    mine, theirs = years(d, r), years(d, f)
    lead = (np.log1p(r).mean() - np.log1p(f).mean()) * 12
    return dict(months=len(d), first=int(d[0]), last=int(d[-1]),
                parts={k: dict(a_year=a_year(r[o]), fund=a_year(f[o]), mix=a_year(mix[o]), t=t_of(r[o], f[o]), fall=fall(r[o]), fund_fall=fall(f[o])) for k, o in parts.items()},
                t_mix=t_of(r, mix), better=float((moved(R[go], W[go], f) < lead).mean()), switches=float((np.abs(np.diff(W[go], axis=0)).sum(1) > 0).sum() / len(d) * 12),
                years={y: (mine[y], theirs[y]) for y in mine}, owned={k: float(x) for k, x in zip(KINDS, W[go].mean(0))}, now=[k for k, x in zip(KINDS, W[-1]) if x > 0])


def judge(x):
    p = x["parts"]
    lead = lambda k: p[k]["a_year"] - p[k]["fund"]
    return {"1. at least 2% a year ahead of the fund, t 2.5": lead("all") >= LEAD and p["all"]["t"] >= T,
            "2. ahead in each of the three parts": all(lead(k) > 0 for k in ("until 1962", "1963 to 2002", "since 2003")),
            "3. since 2003 at least 1% a year ahead, and ahead in the last 10 years": lead("since 2003") >= LATER and lead("the last 10 years") > 0,
            "4. at least 1% a year ahead of the equal mix, t 2": p["all"]["a_year"] - p["all"]["mix"] >= OVER_MIX and x["t_mix"] >= T_MIX,
            "5. the same switches at other times do worse in 95 of 100 cases": x["better"] >= BETTER,
            "6. the deepest fall at most 10 points deeper": p["all"]["fall"] - p["all"]["fund_fall"] <= DEEPER}


def main():
    d, R, fund, real = load()
    print(f"PAST-DATA TEST, {d[0]} to {d[-1]}. The fund's real prices from {real} on")
    out = {}
    for top in TOPS:
        x = out[top] = look(d, R, fund, top)
        print(f"\nThe best {top} of six, {x['first']} to {x['last']}: {x['switches']:.1f} switches a year")
        for k, p in x["parts"].items():
            print(f"  {k:<18} {p['a_year']:6.1%} a year   fund {p['fund']:6.1%}   equal mix {p['mix']:6.1%}   t {p['t']:+.1f}   deepest fall {p['fall']:.0%} (fund {p['fund_fall']:.0%})")
        for name, since in (("all years", 0), ("since 2003", 2003)):
            y = {q: a - b for q, (a, b) in x["years"].items() if q >= since}
            print(f"  {name}: ahead in {sum(v > 0 for v in y.values())} of {len(y)}, worst {min(y, key=y.get)} ({min(y.values()):+.1%}), best {max(y, key=y.get)} ({max(y.values()):+.1%})")
        print(f"  t against the equal mix {x['t_mix']:+.1f}. The same switches at other times did worse in {x['better']:.1%}. Owned: " + ", ".join(f"{k} {v:.0%}" for k, v in x["owned"].items()) + f". Now: {', '.join(x['now'])}")
        x["rule"] = judge(x)
        for k, v in x["rule"].items():
            print(f"  {'yes' if v else 'NO ':<4}{k}")
        print("  PASSED" if all(x["rule"].values()) else "  FAILED")
    (config.data_dir("lab") / "kinds.json").write_text(json.dumps(out, default=float))


if __name__ == "__main__":
    main()
