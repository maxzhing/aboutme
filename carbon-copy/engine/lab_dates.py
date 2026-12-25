"""The lab, twelfth round: hundreds of small bets a year, each with a date that is known long before. `python -m engine.lab_dates`

THE PLAN, written down and committed before the first result was seen (December 25, 2026).

Why this one. Luck gets smaller with the number of separate bets. The rules so far make 60 bets a year or fewer, so a good year and a lucky year look the same. These three facts
were published years ago, each with a reason, and each would give hundreds of bets a year among S&P 500 companies:

  reports    Stocks rise a little more than others in the days before and around their earnings report (Frazzini and Lamont 2007, Barber and others 2013, Savor and Wilson 2016).
             The window: from 10 trading days before the EXPECTED day to 1 day after it. The expected day is a report day of last year plus 364 days. The real day of this year
             is never used. Companies with more than 6 such filings in the last year are left out, because they file something every month.
  dividends  Stocks rise a little more than others before they pay a dividend (Hartzmark and Solomon 2013). The window: the 15 trading days before the expected first day without
             the dividend. That's a day of last year plus 364 days too.
  season     Stocks that beat the others in the same month of earlier years do it again (Heston and Sadka 2008). The window: the whole month, for the best fifth by their average
             lead in that month over up to 10 earlier years, at least 5.

THE QUESTION. First the fact, then a rule for buying. Every day: the average move of all S&P 500 companies in the window, minus the average move of all the others on the same day.
Companies count as members only while they were in the index. Moves include dividends. Periods: 2007 to 2012, 2013 to 2020, 2021 to 2026.

What it has to pay for. Whoever moves the same money from window to window pays 0.10% to buy and 0.10% to sell each time. That's about 4.2% a year for reports (21 moves a year),
3.4% for dividends (17), and 2.4% for season (12). This is taken off.

A FACT PASSES IF
  1. after those costs its lead is at least 5% a year over all three periods together, and above 0 in each of them, and
  2. the t of its monthly lead, before costs, is at least 3 (3 tries).
Only a fact that passes gets a rule for buying, and that rule gets its own plan. If none passes, the answer is: real or not, it's too small to live on.

THE CATCH. Members that died or were bought are partly missing from our prices. That touches both sides of the comparison alike.

A pass is still only a past-data test."""
import json

import numpy as np

from . import config, lab_fresh as F, lab_wide as W

ERAS = (("2007 to 2012", "old", "2007-01-01", "2012-12-31"), ("2013 to 2020", "old", "2013-01-01", "2020-11-05"), ("2021 to 2026", "new", "2020-11-06", "2026-12-22"))
YEAR, SIDE = 364, .001
BEFORE, AFTER, BUSY, PAY, OLD, LEAST, BEST = 10, 1, 6, 15, 10, 5, .2
MOVES = dict(reports=252 / (BEFORE + AFTER + 1), dividends=252 / PAY, season=12)
NEED, T = .05, 3


def moves(m):
    """Each day's move of every stock, dividends included. nan where it has no price on that day or the day before."""
    r = np.full(m.f.shape, np.nan)
    with np.errstate(all="ignore"):
        r[1:] = m.f[1:] / m.f[:-1] - 1
    return r


def near(days, n, col, day, before, after):
    """days x stocks: True from `before` trading days ahead of each expected day until `after` trading days behind it."""
    at = np.searchsorted(days, day)                                        # the first trading day on or after it
    x = np.zeros((len(days) + 1, n), "i4")
    ok = (at < len(days)) & (day >= days[0])
    a, b = np.maximum(at[ok] - before, 0), np.minimum(at[ok] + after + 1, len(days))
    np.add.at(x, (a, col[ok]), 1)
    np.add.at(x, (b, col[ok]), -1)
    return x.cumsum(0)[:-1] > 0


def reports(m, days, z):
    col, day = z["reports_col"], z["reports_day"].astype("datetime64[D]")
    n = len(m.syms)
    on = near(days, n, col, day + np.timedelta64(YEAR, "D"), BEFORE, AFTER)
    many = np.zeros((len(days), n), "i4")                                  # filings in the last year, up to the day before
    for j in np.unique(col):
        d = np.sort(np.unique(day[col == j]))
        many[:, j] = np.searchsorted(d, days) - np.searchsorted(d, days - np.timedelta64(365, "D"))
    return on & (many <= BUSY), many > 0


def dividends(m, days):
    """The expected days come from the days on which each stock paid a year before."""
    import duckdb
    q, at = duckdb.connect(), str(config.data_dir("lab"))
    place = {s: j for j, s in enumerate(m.syms)}
    rows = [(place[s], np.datetime64(d)) for s, d in q.execute(f"SELECT symbol, report_date FROM '{at}/stock_dividend_events.parquet'").fetchall() if s in place]
    col, day = np.array([a for a, _ in rows]), np.array([b for _, b in rows], "datetime64[D]")
    return near(days, len(m.syms), col, day + np.timedelta64(YEAR, "D"), PAY, -1), None


def season(m, days, r, member):
    """The best fifth of the members by their average lead in this month of earlier years."""
    month = days.astype("datetime64[M]")
    names = np.unique(month)
    with np.errstate(all="ignore"):
        total = np.stack([np.where(np.isfinite(r[month == k]).sum(0) >= 10, np.nanprod(1 + r[month == k], 0) - 1, np.nan) for k in names])
        lead = total - np.nanmedian(total, 1, keepdims=True)
    on, known = np.zeros(r.shape, bool), np.zeros(r.shape, bool)
    for i, k in enumerate(names):
        past = [i - 12 * y for y in range(1, OLD + 1) if i - 12 * y >= 0]
        if len(past) < LEAST:
            continue
        x, today = lead[past], np.where(month == k)[0]
        have = np.isfinite(x).sum(0) >= LEAST
        q = np.where(have & member[today[0]])[0]
        if len(q) < 50:
            continue
        s = np.nanmean(x[:, q], 0)
        best = q[np.argsort(-s, kind="stable")[:round(BEST * len(q))]]
        on[np.ix_(today, best)] = True
        known[np.ix_(today, q)] = True
    return on, known


def lead(r, on, off):
    """Every day: the average move of the stocks in the window minus that of the others."""
    a, b = np.where(on, r, np.nan), np.where(off, r, np.nan)
    few = (np.isfinite(a).sum(1) < 5) | (np.isfinite(b).sum(1) < 5)
    with np.errstate(all="ignore"):
        x = np.nanmean(a, 1) - np.nanmean(b, 1)
    return np.where(few, np.nan, x)


def t_of(x):
    return float(np.mean(x) / np.std(x, ddof=1) * len(x) ** .5)


def main():
    out = {k: [] for k in MOVES}
    mk = {k: W.market(k) for k in ("old", "new")}
    for k, m in mk.items():
        days, r = m.days.astype("datetime64[D]"), moves(m)
        member = F.member_days(m.syms, m.days, k == "old") & np.isfinite(r)
        z = np.load(config.data_dir("lab") / f"people_{k}.npz")
        for fact, (on, known) in dict(reports=reports(m, days, z), dividends=dividends(m, days), season=season(m, days, r, member)).items():
            ok = member if known is None else member & known
            x = lead(r, on & ok, ~on & ok)
            for name, which, a, b in ERAS:
                if which == k:
                    q = (days >= np.datetime64(a)) & (days <= np.datetime64(b)) & np.isfinite(x)
                    month = days[q].astype("datetime64[M]")
                    out[fact].append((name, x[q], [x[q][month == v].sum() for v in np.unique(month)], float((on & ok)[q].sum(1).mean()), float((~on & ok)[q].sum(1).mean())))
    save = {}
    for fact, eras in out.items():
        cost = MOVES[fact] * 2 * SIDE
        every, months = np.concatenate([e[1] for e in eras]), np.concatenate([e[2] for e in eras])
        year = [float(e[1].mean() * 252) for e in eras]
        total, t = float(every.mean() * 252), t_of(months)
        ok = total - cost >= NEED and all(y - cost > 0 for y in year) and t >= T
        save[fact] = dict(year=year, total=total, cost=cost, t=t, passed=bool(ok))
        print(f"\n{fact}: {'PASSED' if ok else 'failed'}. Lead before costs {total:+.1%} a year (t {t:.1f}), after costs of {cost:.1%}: {total - cost:+.1%}")
        for e, y in zip(eras, year):
            print(f"   {e[0]}: {y:+.1%} before costs, {y - cost:+.1%} after, on average {e[3]:.0f} stocks in the window and {e[4]:.0f} others")
    json.dump(save, open(config.data_dir("lab") / "dates.json", "w"), indent=1)


if __name__ == "__main__":
    main()
