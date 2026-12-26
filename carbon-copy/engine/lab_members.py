"""Who was really in the S&P 500, and when. `python -m engine.lab_members` builds engine/lab_members.csv (today's tickers) and engine/lab_members_2020.csv (the starter kit's).

THE MISTAKE THAT THIS FIXES (found on December 26, 2026). The starter kit's list of S&P 500 companies says that 515 of them joined on January 1, 1999. For many that isn't true: Amazon joined in
November 2005, eBay in July 2002, Google in March 2006, Mastercard in July 2008. The list only knows the changes from about 2007 on. So every older test that picked "S&P 500 companies as they
were on each day" could buy them in 1999, years before they got in. A company gets into the index because it did well, so that was a look into the future. Rule 1 forbids that.

HOW THE RIGHT LIST IS MADE. Vanguard's S&P 500 funds list every stock they own in their reports at the SEC, on 108 days from the end of 1994 to June 2026 (`lab_fair.csv.gz`, see `lab_fair.py`).
A ticker belongs to the company whose price in the reports moved like the ticker's price from one report day to the next. Names aren't needed for that, and a ticker that another company uses
today gives itself away: "LSI" is a storage company now, and "CB" was ACE before 2016. The company counts as a member from the first report that has it until the first one that doesn't. So it
always joins a little late and never too early, and the bad months before it was thrown out are never hidden. Where the kit's list has a day that fits between two reports, that exact day counts.
Companies without a match keep the kit's day only if it's later than January 1, 1999, because those days are real ones.

The reports know the past only every 3 months, and every 6 until 2004. That can't be better with free data."""
from __future__ import annotations

import csv
import gzip
import os
from collections import defaultdict

import duckdb
import numpy as np

from . import config, history

HERE = os.path.dirname(__file__)
NEW, OLD, TABLE = os.path.join(HERE, "lab_members.csv"), os.path.join(HERE, "lab_members_2020.csv"), os.path.join(HERE, "lab_fair.csv.gz")
WRONG, NEVER, KIT_ENDS = "1999-01-01", "9999-12-31", "2020-11-10"
CLOSE, MISS, SURE = .006, -2, 6             # prices moved alike within 0.6%. A step that didn't costs two that did. A pair needs 6 points, and a price that's the same on the day itself is worth half a point
# The company was in the fund before or after the days that match, but the ticker's older or newer prices are another company's
OTHER = {("T", "AT&T Corp."): "before", ("CB", "The Chubb Corp."): "before", ("PLD", "ProLogis REIT"): "before", ("BIIB", "Biogen Inc."): "before", ("USB", "US Bancorp"): "before",
         ("WFC", "Wells Fargo & Co."): "before", ("WM", "WMX Technologies Inc."): "before", ("BAC", "BankAmerica Corp."): "before", ("AA", "Aluminum Co. of America"): "after",
         ("TIE", "Titanium Metals Corp."): "after", ("HNZ", "H.J. Heinz Co."): "after", ("PARA", "CBS Corp."): "after"}
NOT = {"TAP-A", "MKC-V", "BRK-A", "LEN-B", "STZ-B"}         # the same company, but not the kind of share that's in the index
LOST = {"NWSA": "2013-08-01", "NWS": "2015-09-18"}          # the table lost them among the other shares of News Corp. The prices are the right ones
ONCE = {"HWM": "2016-11-01", "GOOGL": "2014-04-03", "UA": "2016-06-30", "MTCH": "2021-09-20"}         # until then the same company counts under another ticker: AA, GOOG, UAA and IAC
LIST_DAY = "2026-12-21"                    # the kit's list of today
INGERSOLL = "2020-03-03"                   # both lists of the kit give today's Ingersoll Rand (IR) the day of the older company of that name, which is called Trane now


def key(ticker: str) -> str:
    return ticker.upper().replace(".", "-").replace("_", "-")


def reports():
    """The report days, the companies, their prices (days x companies) and the first name of each"""
    rows = list(csv.DictReader(gzip.open(TABLE, "rt", encoding="utf-8")))
    days, who = sorted({r["day"] for r in rows}), sorted({int(r["id"]) for r in rows})
    at, col, P, name = {d: k for k, d in enumerate(days)}, {i: j for j, i in enumerate(who)}, np.full((len(days), len(who)), np.nan), {}
    for r in rows:
        P[at[r["day"]], col[int(r["id"])]] = float(r["price"])
        name.setdefault(int(r["id"]), r["name"])
    return days, who, P, name


def new_prices(days):
    """Prices without dividends of every ticker in the open file, on the last trading day until each report day"""
    f, c = str(config.data_dir("lab") / "stock_prices.parquet"), duckdb.connect()
    cal = [r[0] for r in c.execute("select distinct report_date from read_parquet(?) where symbol = 'IBM' order by 1", [f]).fetchall()]
    on = [cal[np.searchsorted(cal, d, side="right") - 1] for d in days]
    rows = c.execute("select symbol, report_date, close from read_parquet(?) where list_contains(?, report_date) and close > 0", [f, sorted(set(on))]).fetchall()
    names = sorted({key(r[0]) for r in rows})
    col, line, R = {s: j for j, s in enumerate(names)}, defaultdict(list), np.full((len(days), len(names)), np.nan)
    for k, d in enumerate(on):
        line[d].append(k)
    for s, d, x in rows:
        R[line[d], col[key(s)]] = float(x)
    return names, R


def old_prices(days):
    """The same from the starter kit's file, which ends in November 2020 and uses the tickers of that time"""
    root = os.path.join(history.folder(), "us")
    cal = np.array([x.strip() for x in open(os.path.join(root, "calendars", "day.txt")) if x.strip()])
    at = np.searchsorted(cal, days, side="right") - 1
    use = (at >= 0) & (np.array(days) <= KIT_ENDS)
    names = sorted(n for n in os.listdir(os.path.join(root, "features")) if not n.startswith("."))
    R = np.full((len(days), len(names)), np.nan)
    for j, n in enumerate(names):
        x, f = (np.fromfile(os.path.join(root, "features", n, q + ".day.bin"), "<f4") for q in ("close", "factor"))
        s = int(x[0])
        for k in np.where(use)[0]:
            i = at[k] - s + 1
            if 1 <= i < min(len(x), len(f)) and f[i] > 0:
                R[k, j] = x[i] / f[i]
    return [key(n) for n in names], np.where(R > 0, R, np.nan)


def pairs(P, R):
    """[(ticker's number, company's number, first and last report day that match)] for every pair that moved alike long enough"""
    out = []
    with np.errstate(all="ignore"):
        gp, gr, lp, lr = np.log(P[1:] / P[:-1]), np.log(R[1:] / R[:-1]), np.log(P), np.log(R)
    for j in range(P.shape[1]):
        d = np.abs(gr - gp[:, j:j + 1])
        w = np.where(np.isfinite(d), np.where(d < CLOSE, 1., MISS), 0.)
        n = R.shape[1]
        now, start, best, a, b = np.zeros(n), np.zeros(n, int), np.zeros(n), np.zeros(n, int), np.zeros(n, int)
        for k in range(len(w)):                                                             # the stretch with the most points, for all tickers at once
            start = np.where(now <= 0, k, start)
            now = np.maximum(now, 0) + w[k]
            up = now > best
            best, a, b = np.where(up, now, best), np.where(up, start, a), np.where(up, k, b)
        for q in np.where(best >= 3)[0]:
            same = np.abs(lr[a[q]:b[q] + 2, q] - lp[a[q]:b[q] + 2, j]) < CLOSE
            if best[q] + .5 * same.sum() >= SURE:
                out.append((int(q), j, int(a[q]), int(b[q]) + 1))
    return out


def chance(days, P, R, found):
    """Pairs that only moved alike by accident: the company also has a ticker that matches much longer, and there the prices of this one don't fit before or after"""
    length = defaultdict(int)
    for q, j, a, b in found:
        length[j] = max(length[j], b - a)
    bad = set()
    for q, j, a, b in found:
        inside = np.isfinite(P[:, j]) & np.isfinite(R[:, q])
        if b - a < 8 and length[j] > 3 * (b - a) and inside.sum() > 2 * (b - a + 1):
            bad.add((q, j))
    return bad


def stretches(days, who, P, name, tickers, R, last):
    """{ticker: [(first report day in the index, first one after it, the report before, the last one in it)]}"""
    found = pairs(P, R)
    bad, on = chance(days, P, R, found), defaultdict(set)
    for q, j, a, b in found:
        if (q, j) in bad or tickers[q] in NOT:
            continue
        cut = OTHER.get((tickers[q], name[who[j]]), "")
        for k in np.where(np.isfinite(P[:, j]))[0]:
            if k <= last and (a <= k <= b or (k < a and cut != "before") or (k > b and cut != "after")):
                on[tickers[q]].add(int(k))
    out = {}
    for s, ks in on.items():
        runs, ks = [], sorted(ks)
        for k in ks:
            if runs and k == runs[-1][1] + 1:
                runs[-1][1] = k
            else:
                runs.append([k, k])
        out[s] = [(days[a], days[b + 1] if b < last else NEVER, days[a - 1] if a else "", days[b]) for a, b in runs]
    return out


def exact(runs, kit):
    """The same stretches, with the kit's exact day wherever it fits between two reports. `kit` holds (first day, last day)."""
    out = []
    for first, gone, before, last in runs:
        a = [x for x, _ in kit if before < x <= first and x != WRONG]
        e = [y for _, y in kit if last <= y < gone and y[:4] < "2099"]
        out.append((max(a) if a else first if before else "1990-01-01", max(e) if e else gone))       # two lists with two days: the later one, so nobody is in it too early
    return out


def kit_list():
    out = defaultdict(list)
    for x in open(os.path.join(history.folder(), "us", "instruments", "sp500.txt")):
        if x.strip():
            s, a, b = x.strip().split("\t")
            out[key(s)].append((a, b))
    return out


def alone(days, s, x, tickers, R, enough=SURE):
    """What the kit says about a ticker without a match. Its day counts if it's a real one. But if there were enough prices to find the company and none fits, they're another company's."""
    q = tickers.index(s) if s in tickers else None
    for a, b in x:
        priced = 0 if q is None else sum(np.isfinite(R[k, q]) for k, d in enumerate(days) if a <= d <= b)
        if a > WRONG and priced < enough:
            yield s, a, b if b[:4] < "2099" else NEVER


def save(path, rows):
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([("symbol", "from", "gone"), *sorted((s.lower(), a, b) for s, a, b in rows)])


def main():
    days, who, P, name = reports()
    kit = kit_list()
    now = {key(r["symbol"]): INGERSOLL if key(r["symbol"]) == "IR" else r["joined"] for r in csv.DictReader(open(os.path.join(os.path.dirname(history.folder()), "members_2026.csv")))}
    known = lambda s: [(INGERSOLL if s == "IR" else a, b) for a, b in kit.get(s, [])] + ([(now[s], NEVER)] if s in now else [])
    for path, prices, last in ((OLD, old_prices, max(k for k, d in enumerate(days) if d <= KIT_ENDS)), (NEW, new_prices, len(days) - 1)):
        tickers, R = prices(days)
        runs = stretches(days, who, P, name, tickers, R, last)
        rows = {(s, a, b) for s, x in runs.items() for a, b in exact(x, known(s))}
        if path == OLD:
            rows |= {r for s in kit if s not in runs and s not in LOST for r in alone(days, s, known(s), tickers, R)} | {(s, a, NEVER) for s, a in LOST.items() if s not in runs}
        else:
            rows = {(s, a, b if b != NEVER or s in now else LIST_DAY) for s, a, b in rows}          # left after the last report. The day isn't known, so it counts until today's list
            rows |= {r for s, a in now.items() if s not in runs for r in ([(s, a, NEVER)] if s in LOST else alone(days, s, [(a, NEVER)], tickers, R, 2 * SURE))}      # joined lately
            rows |= {(s, a, NEVER) for s, a in now.items() if s in runs and runs[s][-1][1] != NEVER and a >= runs[s][-1][1]}                                             # came back
        rows = {(s, max(a, ONCE.get(s, a)), b) for s, a, b in rows if b > ONCE.get(s, "")}
        save(path, rows)
        print(f"{os.path.basename(path)}: {len(rows)} lines, {len({r[0] for r in rows})} tickers, {len(runs)} of them matched by their prices")


if __name__ == "__main__":
    main()
