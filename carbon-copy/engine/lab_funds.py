"""The lab, thirteenth round: funds that fell behind their twins. `python -m engine.lab_funds`

THE PLAN, written down and committed before the first result was seen (December 25, 2026). Until now only the number of funds in each year was looked at.

Why this one. A closed-end fund is a basket of stocks or bonds with a fixed number of shares. Its price is made by the people who trade those shares, so it can fall below the
value of the basket. Mostly small savers own these funds, and they are too small for big investors, so nobody big closes the gap quickly. Researchers found that gaps close by
half in about 8 months, and that buying the cheap ones paid (Patro, Piccotti and Wu 2017, before costs). There is no free file with the value of the baskets. But nearly every
fund has twins, other funds that move almost the same way because they own almost the same things. If a fund falls behind its twins, most of that is the gap.

WHICH FUNDS. The 426 tickers in engine/lab_funds.csv: funds that file yearly reports as closed-end funds at the SEC and have prices in our file, also many that don't exist any
more. (Funds that ended were mostly paid out at the value of their basket. That was good for their owners, so the missing ones make this result look worse, not better.)
A fund is usable on a day if it has 2 years of prices, costs at least $5.50 and trades at least $200,000 a day (the middle of 63 days).
  all    every usable fund
  like   only those that moved like the S&P 500 fund: correlation of the moves of the last 100 weeks at least 0.75. These could stand in for the S&P 500 fund itself.

THE RULE. Nothing is searched. Once a month, from 4 start days as always. For every usable fund the 10 others are found whose weekly moves were most alike over the last 100
weeks. "Behind" is its result of the last 126 trading days, dividends included, minus that of the average of its twins (times how strongly it usually follows them).
The 10 funds that are furthest behind are bought, each with a tenth of the money. A fund that is held stays until it's no longer among the 20 furthest behind. A fund that isn't
behind at all isn't bought. Money without a place stays in the S&P 500 fund. Everything is traded on the day after the decision at that day's average price. These funds trade
less than big stocks, so each trade costs 0.15% here, not 0.10%.

Periods: 2003 to 2010, 2011 to 2018, 2019 to December 2026. (Before 2002 prices moved in steps of 1/16 dollar, which cost far more.) The random picker holds the average of all
funds on the same list, without costs.

IT PASSES IF, for all or for like (2 tries), the middle of the 4 start days
  1. is ahead of the random picker in all three periods, and the t of its monthly lead over it is at least 3, and
  2. is ahead of the S&P 500 fund in all three periods, by at least 2% a year over all of them, in at least 3 of 4 calendar years, and the t of its monthly lead is at least 3.
What passes both gets a place in the program. What passes only the first is a real effect in a part of the market that doesn't grow like the S&P 500. It gets no money.

THE CATCHES. Some dividends are missing from the file. A fund with a missing dividend looks as if it fell behind and never catches up, so that hurts this result. Some funds
borrow money to own more, and fell harder than the market in 2008 and 2020. The worst fall is shown.

A pass is still only a past-data test. The live record is the real exam."""
import csv
import json
import os

import numpy as np

from . import config, lab_offers as O, lab_wide as W

LIST = os.path.join(os.path.dirname(__file__), "lab_funds.csv")
WEEKS, HISTORY, LEAST, USD, LIKE = 100, 504, 5.5, 200_000, .75
TWINS, BEHIND, BUY, KEEP, SIDE = 10, 126, 10, 20, .0015
LATE = (0, 5, 10, 15)
ERAS = (("2003 to 2010", 2003, 2010), ("2011 to 2018", 2011, 2018), ("2019 to 2026", 2019, 2026))
T, YEARS, NEED = 3, .75, .02


def load():
    """days, tickers, close, average, dollars traded (days x funds), the total-return line of each fund, and the S&P 500 fund (close, average)."""
    import duckdb
    days, fc, fa = O.fund()
    syms = [r["symbol"] for r in csv.DictReader(open(LIST))]
    q, at = duckdb.connect(), str(config.data_dir("lab"))
    q.execute("CREATE TABLE s (symbol VARCHAR)")
    q.executemany("INSERT INTO s VALUES (?)", [(s,) for s in syms])
    splits, paid = {}, {}
    for s, d, f in q.execute(f"SELECT symbol, report_date, split_factor FROM '{at}/stock_split_events.parquet' SEMI JOIN s USING (symbol) ORDER BY 1, 2").fetchall():
        a, b = f.split(":")
        splits.setdefault(s, []).append((d, float(a) / float(b)))
    for s, d, a in q.execute(f"SELECT symbol, report_date, amount::DOUBLE FROM '{at}/stock_dividend_events.parquet' SEMI JOIN s USING (symbol) ORDER BY 1, 2").fetchall():
        paid.setdefault(s, []).append((d, a))
    row, col = {str(d): i for i, d in enumerate(days)}, {s: j for j, s in enumerate(syms)}
    c, a, v, n, div = (np.full((len(days), len(syms)), np.nan) for _ in range(5))
    for s, d, h, l, x, k in q.execute(f"""SELECT symbol, report_date, high::DOUBLE, low::DOUBLE, close::DOUBLE, volume::DOUBLE FROM '{at}/stock_prices.parquet'
                                          SEMI JOIN s USING (symbol) WHERE close > 0""").fetchall():
        if d in row:
            i, j = row[d], col[s]
            c[i, j], a[i, j], v[i, j], n[i, j] = x, (h + l + x) / 3, k * x, k
    div[:] = 0
    for s, r in paid.items():
        for d, x in W.split_dividends(r, splits.get(s, [])):
            if d in row:
                div[row[d], col[s]] += x
    return days, syms, c, a, v, line(c, div, n), fc, fa


def line(c, div, shares):
    """What $1 in each fund became, dividends included, without the bad prints. Before the first price nan, after the last one flat."""
    f = np.full(c.shape, np.nan)
    for j in range(c.shape[1]):
        g = np.where(np.isfinite(c[:, j]))[0]
        if len(g) < 2:
            continue
        x, r = c[g, j], np.zeros(len(g))
        paid = np.array([div[a + 1:b + 1, j].sum() for a, b in zip(g[:-1], g[1:])])
        r[1:] = (x[1:] + paid) / x[:-1] - 1
        r, _ = W.repair(r, np.nan_to_num(shares[g, j]))
        full = np.zeros(len(c))
        full[g] = r
        f[g[0]:, j] = np.cumprod(1 + full)[g[0]:]
    return f


def usable(c, v, f, t):
    """Known at the end of day t."""
    with np.errstate(all="ignore"):
        return (np.isfinite(c[t - HISTORY + 1:t + 1]).sum(0) >= HISTORY - 9) & (np.nanmedian(np.nan_to_num(v[t - 62:t + 1]), 0) >= USD) & (c[t] >= LEAST) & np.isfinite(f[t - HISTORY + 1])


def behind(f, spy, ok, t):
    """How far each usable fund is behind its twins, and how alike its moves are to those of the S&P 500 fund."""
    q = np.where(ok)[0]
    weeks = np.arange(t - 5 * WEEKS, t + 1, 5)
    x, m = np.diff(np.log(f[np.ix_(weeks, q)]), axis=0), np.diff(np.log(spy[weeks]))
    x, m = x - x.mean(0), m - m.mean()
    size = np.maximum(np.sqrt((x ** 2).sum(0)), 1e-12)
    same = (x / size).T @ (x / size)
    np.fill_diagonal(same, -2)
    pals = np.argsort(-same, 1, kind="stable")[:, :TWINS]
    group = x[:, pals].mean(2)
    slope = (x * group).sum(0) / np.maximum((group ** 2).sum(0), 1e-12)
    own = np.log(f[t, q] / f[t - BEHIND, q])
    lag, like = np.full(len(ok), np.nan), np.full(len(ok), np.nan)
    lag[q] = own - slope * own[pals].mean(1)
    like[q] = (x * m[:, None]).sum(0) / (size * np.sqrt((m ** 2).sum()))
    return lag, like


def months(days, late):
    """The decision days: the last trading day of each month, `late` trading days later."""
    m = days.astype("datetime64[M]")
    return np.where(m[1:] != m[:-1])[0] + late


def run(data, late, which, first=2003):
    """Monthly results after costs of the rule, of the average fund on the list, and of the S&P 500 fund. The first month starts at the end of 2002."""
    days, syms, c, a, v, f, spy, avg = data
    with np.errstate(all="ignore"):
        mid = np.where(np.isfinite(a / c), np.clip(a / c, .9, 1.1), 1) * f    # the total-return line at each day's average price
    ts = [t for t in months(days, late) if days[t] >= np.datetime64(f"{first - 1}-12-15") and t + 2 < len(days)]
    out, held, w, fw, when = [], [], {}, 1., []
    for t, u in zip(ts[:-1], ts[1:]):
        ok = usable(c, v, f, t)
        lag, like = behind(f, spy, ok, t)
        if which == "like":
            lag = np.where(like >= LIKE, lag, np.nan)
        line_up = [j for j in np.argsort(np.where(np.isfinite(lag), lag, 9), kind="stable") if np.isfinite(lag[j]) and lag[j] < 0]
        stay = [j for j in line_up[:KEEP] if j in w]
        new = (stay + [j for j in line_up if j not in stay])[:BUY]
        target = {j: 1 / BUY for j in new}
        nf = 1 - len(new) / BUY
        cost = SIDE * sum(abs(target.get(j, 0) - w.get(j, 0)) for j in {*target, *w}) + O.FUND * abs(nf - fw)
        gain = lambda j: mid[u + 1, j] / mid[t + 1, j]
        market = avg[u + 1] / avg[t + 1]
        w = {j: x * gain(j) for j, x in target.items()}
        fw = nf * market
        total = sum(w.values()) + fw
        pool = np.where(np.isfinite(lag))[0]
        out.append((total * (1 - cost) - 1, float(np.mean([gain(j) for j in pool])) - 1 if len(pool) else market - 1, market - 1))
        w, fw = {j: x / total for j, x in w.items()}, fw / total
        held.append(len(new))
        when.append(str(days[u])[:4])
    return np.array(out), np.array(when, int), np.array(held)


def verdict(runs):
    """runs: [(months x (rule, random, fund), year of each month)] for the 4 start days."""
    grow = lambda x, n: np.prod(1 + x) ** (12 / n) - 1
    per, ok1, ok2 = [], True, True
    for name, a, b in ERAS:
        x = np.median([[grow(r[(y >= a) & (y <= b), k], ((y >= a) & (y <= b)).sum()) for k in range(3)] for r, y in runs], 0)
        per.append((name, *map(float, x)))
        ok1, ok2 = ok1 and x[0] > x[1], ok2 and x[0] > x[2]
    whole = np.median([[grow(r[:, k], len(r)) for k in range(3)] for r, _ in runs], 0)
    t = [float(np.median([np.mean(d) / np.std(d, ddof=1) * len(d) ** .5 for d in (r[:, 0] - r[:, k] for r, _ in runs)])) for k in (1, 2)]
    years = sorted(set(runs[0][1].tolist()))
    lead = [float(np.median([np.prod(1 + r[y == k, 0]) - np.prod(1 + r[y == k, 2]) for r, y in runs])) for k in years]
    ahead = float(np.mean(np.array(lead) > 0))
    worst = float(np.median([(np.cumprod(1 + r[:, 0]) / np.maximum.accumulate(np.cumprod(1 + r[:, 0])) - 1).min() for r, _ in runs]))
    ok1 = bool(ok1 and t[0] >= T)
    ok2 = bool(ok2 and whole[0] - whole[2] >= NEED and ahead >= YEARS and t[1] >= T)
    return dict(periods=per, year=list(map(float, whole)), t_random=t[0], t_fund=t[1], ahead=ahead, leads=dict(zip(map(str, years), lead)), worst=worst, real=ok1, passed=ok1 and ok2)


def main():
    data, save = load(), {}
    for which in ("all", "like"):
        runs = [run(data, k, which) for k in LATE]
        v = save[which] = verdict([(r, y) for r, y, _ in runs])
        print(f"\n{which}: {'PASSED' if v['passed'] else 'only the first part passed' if v['real'] else 'failed'}. A year: rule {v['year'][0]:.1%}, random picker {v['year'][1]:.1%}, S&P 500 fund {v['year'][2]:.1%}. "
              f"t over random {v['t_random']:.1f}, over the fund {v['t_fund']:.1f}. Ahead of the fund in {v['ahead']:.0%} of years. Worst fall {v['worst']:.0%}. Places filled {np.mean([h.mean() for *_, h in runs]):.1f} of {BUY}")
        for n, a, b, c in v["periods"]:
            print(f"   {n}: rule {a:.1%}, random {b:.1%}, fund {c:.1%}")
        print("   lead by year:", " ".join(f"{y} {x:+.0%}" for y, x in v["leads"].items()))
    json.dump(save, open(config.data_dir("lab") / "funds.json", "w"), indent=1)


if __name__ == "__main__":
    main()
