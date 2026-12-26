"""The lab, sixth round: the list it picks from. `python -m engine.lab_wide build`, then `python -m engine.lab_wide`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

Every test so far used S&P 500 members only, about 500 stocks. The live AI picks from about 1,760. So nobody knows whether its rules work on that longer list.
Prices: 2001 to 2020 from the starter kit's file with 8,994 US symbols, and 2018 to December 2026 from the open "yahoo-finance-data" set on Hugging Face
(defeatbeta, ODC-BY licence) with 12,749. On each day the list is the 250, 500, 1,000 or 1,750 stocks with the most dollars traded over 63 days.

THE CATCH: companies that died before 2020 are missing from the first file, and those that died before 2024 from the second. That makes long lists look too good.
So what counts here is the FAIR LEAD: what a recipe made, divided by what a random picker made from the very same list. The random picker has the same flattery.
Cleaning, by fixed rules: a jump over 40% without 3 times the usual trading, or one that reverses within 3 days, is a bad print and counts as no move. A stock with
more than 5 of them, or with no price change on over 12% of its days, is left out. A ticker with a hole of over 10 days starts after the hole, and a company that is in the file under two tickers counts once. Dividends that the
second file forgot to divide by a later split are put right, and a dividend over 10% of the price only counts if the price really dropped that day. Funds, preferred shares, blank-check companies and foreign companies are left out too.

Question 1: WHICH LIST for today's two rules (the Rider's 10 stocks and short term's 5)? 250, 500 or 1,000 against today's 1,750. Nothing is picked first, so all
  three periods are exams. A shorter list goes into the app if in ALL three periods its fair lead (middle of 4 start days) is higher than today's, and it ends
  ahead of the fund on at least 3 of 4 start days in both later periods. If more than one passes: the one with the best middle fair lead over the three periods.
Question 2: THE BIG SEARCH AGAIN on these lists: 3,456 recipes x 4 lists = 13,824. Ranked on 2001 to 2012 by t of the monthly lead over the random picker.
  Two candidates: the best one, and the best 50 averaged. One passes if in BOTH later periods, on at least 3 of 4 start days, its fair lead is above 1 AND above that
  of today's Rider on today's list, and it ends ahead of the fund.
Luck check for question 2: the same search on shuffled stocks, 8 times.

A pass is still only a past-data test. The live record is the real exam."""
import csv
import json
import os
import sys
import time
from datetime import date

import numpy as np

from . import config, history, lab
from .market import Market

HF = "https://huggingface.co/datasets/defeatbeta/yahoo-finance-data/resolve/main/data/"
LISTS = (250, 500, 1000, 1750)
NOW, LUCK = 1750, 8
SHORT = tuple({**dict(zip(lab.GRID, lab.TODAY)), "n": 0}.values())
ERAS = (*lab.ERAS[:2], ("2021 to Dec 2026", "new", "2020-12-28", "2026-12-22"))
HOME = ("United States", "Ireland", "Bermuda")
BOARDS = ("NMS", "NYQ", "ASE", "NCM", "NGM")
JUMP, BUSY, BACK, REPAIRS, FROZEN, GAP, BIG, SAME, YEAR, LEAP = .4, 3, .12, 5, .12, 10, .1, .999, 252, 10


# ---- the prices ---------------------------------------------------------------------------------------------------
def companies():
    import bz2
    out = {}
    with bz2.open(os.path.join(history.folder(), "eq.bz2"), "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            s = (r["symbol"] or "").lower()
            odd = "-p" in s or (len(s) == 5 and s[-1] in "pwur")       # preferred shares, warrants, units and rights
            if s and "." not in s and not odd and r["exchange"] in BOARDS and r["country"] in HOME and r["industry"] and "acquisition" not in (r["name"] or "").lower():
                out[s] = 1
    return out


def split_dividends(rows, splits):
    """[(day, amount)] of one stock, oldest first, with amounts the file forgot to divide by a later split put right.
    From the newest back: of the amount as written and the amount divided by later splits, the one closest to the next dividend is taken."""
    out, after = [], None
    for day, a in reversed(rows):
        later, all_ = 1., [a]
        for _, f in sorted((x for x in splits if x[0] > day), reverse=True):
            later *= f
            all_.append(a / later)
        if after:
            a = min(all_, key=lambda x: abs(np.log(x / after)))
        out.append((day, a))
        after = a
    return out[::-1]


def forgotten_split(day, ratio, splits):
    """The file never divides prices older than 30 years by a new split, so 30 years before each split there is a fake jump of exactly that size."""
    for d, f in splits:
        old = date(int(d[:4]) - 30, int(d[5:7]), min(28, int(d[8:10])))
        if abs((date.fromisoformat(day) - old).days) <= 10 and abs(ratio * f - 1) < .06:
            return True
    return False


def repair(r, usd):
    """One stock's daily moves without the bad prints. `usd` is how much was traded each day. Returns the moves and how many were repaired."""
    r, n = r.copy(), 0
    for i in np.where(np.abs(r) > JUMP)[0]:
        if abs(r[i]) <= JUMP:
            continue                                                   # an earlier repair already took it
        usual = np.median(usd[max(0, i - 60):i]) if i else 0
        for k in (1, 2, 3):
            if i + k < len(r) and abs(np.prod(1 + r[i:i + k + 1]) - 1) < BACK:
                r[i], r[i + 1:i + k + 1], n = np.prod(1 + r[i:i + k + 1]) - 1, 0, n + 1
                break
        else:
            if usd[i] < BUSY * usual:
                r[i], n = 0, n + 1
    return r, n


def one_company(C):
    """The same company under an old and a new ticker. Two columns that moved together over a year (0.999 or more) are one listing: the one that ended first loses
    its prices up to the last day they were the same. Changes C. Says which columns have less than a year left. Share classes such as GOOG and GOOGL stay under 0.999."""
    live = np.isfinite(C)
    T, N = C.shape
    last = np.array([np.where(live[:, j])[0][-1] for j in range(N)])
    order = np.lexsort((np.arange(N), -live.sum(0), -last))
    moves = np.zeros(C.shape, "f4")
    moves[1:] = np.nan_to_num(C[1:] / C[:-1] - 1)
    ends = sorted({*range(YEAR, T, YEAR // 2), T - 1, *(last + 1)[last >= YEAR].tolist()})
    for t in ends:
        q = order[live[t - YEAR:t].all(0)[order]]
        x = moves[t - YEAR:t, q]
        x = x - x.mean(0)
        x = x / np.maximum(np.sqrt((x ** 2).sum(0)), 1e-9)
        for a, b in zip(*np.where(np.triu(x.T @ x, 1) > SAME)):
            C[:t, q[b]] = np.nan
    return np.isfinite(C).sum(0) < YEAR


def clean(days, names, P, moves, most=NOW, frozen=FROZEN):
    """P: open, high, low, close, volume (days x stocks). moves: each day's total return. Keeps the stocks that were ever on the longest list."""
    c, usd, shares = P["close"], np.nan_to_num(P["close"] * P["volume"]), np.nan_to_num(P["volume"])
    ever = np.zeros(len(names), bool)
    for t in range(62, len(days), 21):
        x = usd[t - 62:t + 1].mean(0)
        ever |= (x >= np.sort(x)[-min(most, len(x))]) & (x > 0)
    keep, C, bad = [], np.full(c.shape, np.nan, "f8"), 0
    for j in np.where(ever)[0]:
        g = np.where(np.isfinite(c[:, j]) & (c[:, j] > 0))[0]
        gap = np.where(np.diff(g) > GAP)[0]
        if len(gap):
            g = g[gap[-1] + 1:]                                        # a long hole: the ticker was given to another company
        if len(g) < 253:
            continue
        r = np.nan_to_num(moves[g, j])
        r[0] = 0
        r, n = repair(r, shares[g, j])
        if n > REPAIRS or (np.abs(r[1:]) < 1e-9).mean() > frozen:
            bad += 1
            continue
        x = np.cumprod(1 + r)
        C[g, j] = x / x[-1] * c[g[-1], j]
        keep.append(j)
    C = C[:, keep]
    twice = one_company(C)
    C, keep = C[:, ~twice], [j for j, x in zip(keep, twice) if not x]
    out = dict(days=days, names=np.array([names[j] for j in keep]), c=C.astype("f4"), dv=np.where(np.isfinite(C), usd[:, keep], 0).astype("f4"))
    for f in ("open", "high", "low"):
        with np.errstate(all="ignore"):
            x = P[f][:, keep] / c[:, keep]
        x[~(np.abs(x - 1) < JUMP)] = 1
        out[f[0]] = (x * C).astype("f4")
    print(f"  {len(keep):,} stocks were on the list at some point. Left out: {bad} for bad prices, {twice.sum()} that were in the file twice", flush=True)
    return out


def build():
    names_ok, d = companies(), config.data_dir("lab")
    d.mkdir(exist_ok=True)
    root = os.path.join(history.folder(), "us")
    days = np.array([x.strip() for x in open(os.path.join(root, "calendars", "day.txt")) if x.strip()])
    names = sorted(set(os.listdir(os.path.join(root, "features"))) & set(names_ok))

    def read(n, f):
        x, v = np.fromfile(os.path.join(root, "features", n, f + ".day.bin"), "<f4"), np.full(len(days), np.nan, "f4")
        s = int(x[0])
        e = min(len(days), s + len(x) - 1)
        v[s:e] = x[1:1 + e - s]
        return v
    P = {f: np.stack([read(n, f) for n in names], 1) for f in ("open", "high", "low", "close", "volume")}
    m = history.load("old")
    last = np.full(len(names), np.nan)
    moves = np.full(P["close"].shape, np.nan, "f4")
    for t in range(len(days)):
        c = P["close"][t]
        on = np.isfinite(c) & (c > 0)
        moves[t, on] = c[on] / last[on] - 1
        last[on] = c[on]
    np.savez(d / "wide_old.npz", **clean(days, names, P, moves), spy=m.spy, spy_avg=m.spy_avg)

    names, P, moves, days = from_file("US", names_ok, "SPY", "2018-01-02")
    S = names.index("spy")
    fund = np.cumprod(1 + np.nan_to_num(moves[:, S])) * 100
    mid = np.mean([P[f][:, S] for f in ("open", "high", "low", "close")], 0) / P["close"][:, S] * fund
    rest = [j for j in range(len(names)) if j != S]
    P = {f: x[:, rest] for f, x in P.items()}
    np.savez(d / "wide_new.npz", **clean(days, [names[j] for j in rest], P, moves[:, rest]), spy=fund, spy_avg=mid)


def from_file(land, names_ok, clock, since, until="9999", fund="spy"):
    """One country's prices from the open file: names, prices, every day's total return, days. `clock` is a symbol that trades every day."""
    import urllib.request

    import duckdb
    files = {n: config.data_dir("lab") / f"{'' if land == 'US' else land.lower() + '_'}{n}.parquet" for n in ("stock_prices", "stock_dividend_events", "stock_split_events")}
    for n, f in files.items():
        if not f.exists():
            urllib.request.urlretrieve(HF + land + "/" + n + ".parquet", f)
    q = duckdb.connect()
    prices, span = f"'{files['stock_prices']}'", f"report_date >= '{since}' AND report_date < '{until}'"
    days = np.array([str(x[0]) for x in q.execute(f"SELECT DISTINCT report_date FROM {prices} WHERE symbol='{clock}' AND volume > 0 AND {span} ORDER BY 1").fetchall()])
    names = sorted({x[0] for x in q.execute(f"SELECT DISTINCT lower(symbol) FROM {prices} WHERE {span}").fetchall()} & (set(names_ok) | {fund}))
    q.execute("CREATE TABLE n (s VARCHAR, j INTEGER)"), q.execute("CREATE TABLE d (day VARCHAR, i INTEGER)")
    q.executemany("INSERT INTO n VALUES (?, ?)", [(x, j) for j, x in enumerate(names)]), q.executemany("INSERT INTO d VALUES (?, ?)", [(x, i) for i, x in enumerate(days.tolist())])
    t = q.execute(f"SELECT i, j, open::DOUBLE AS open, high::DOUBLE AS high, low::DOUBLE AS low, close::DOUBLE AS close, volume::DOUBLE AS volume FROM {prices} p JOIN n ON n.s = lower(p.symbol) JOIN d ON d.day = p.report_date").fetchnumpy()
    P = {}
    for f in ("open", "high", "low", "close", "volume"):
        P[f] = np.full((len(days), len(names)), np.nan)
        P[f][t["i"], t["j"]] = np.ma.filled(t[f].astype(float), np.nan)
    paid = np.zeros(P["close"].shape)
    cut = {}
    for x, day, f in q.execute(f"SELECT lower(symbol), report_date::VARCHAR, split_factor FROM '{files['stock_split_events']}'").fetchall():
        a, b = (float(y) for y in f.split(":"))
        if a > 0 and b > 0:
            cut.setdefault(x, []).append((day, a / b))
    rows = {}
    for x, day, a in q.execute(f"SELECT lower(symbol), report_date::VARCHAR, sum(amount::DOUBLE) FROM '{files['stock_dividend_events']}' WHERE amount > 0 GROUP BY 1, 2 ORDER BY 1, 2").fetchall():
        rows.setdefault(x, []).append((day, a))
    at, on_day = {x: j for j, x in enumerate(names)}, {x: i for i, x in enumerate(days.tolist())}
    for x, v in rows.items():
        for day, a in split_dividends(v, cut.get(x, [])) if x in at else ():
            if day in on_day:
                paid[on_day[day], at[x]] = a
    last, moves = np.full(len(names), np.nan), np.full(P["close"].shape, np.nan)
    for k in range(len(days)):
        c = P["close"][k]
        on = np.isfinite(c) & (c > 0)
        with np.errstate(all="ignore"):
            part = paid[k, on] / last[on]
            fell = 1 - c[on] / last[on]
        moves[k, on] = c[on] / last[on] - 1 + np.where((part < BIG) | (fell > part / 2), part, 0)      # a huge dividend only counts if the price really dropped that day
        last[on] = c[on]
    for x, v in cut.items():
        for k in np.where(np.abs(moves[:, at[x]]) > JUMP)[0] if x in at else ():
            if forgotten_split(str(days[k]), 1 + moves[k, at[x]], v):
                moves[k, at[x]] = 0
    return names, P, moves, days


def another_company(c):
    """A price more than 10 times as high as the day before: the ticker went to another company, or these are new shares after a bankruptcy. That's no gain, so the stock starts again on that day."""
    c = c.copy()
    with np.errstate(all="ignore"):
        for t, j in zip(*np.where(c[1:] / c[:-1] > LEAP)):
            c[:t + 1, j] = np.nan
    return c


def market(which):
    z = np.load(config.data_dir("lab") / f"wide_{which}.npz")
    lab_of, syms = history.labels(), [str(x) for x in z["names"]]
    industry, industries = history.coded([lab_of.get(s, ("", "", ""))[2] for s in syms])
    sector, sectors = history.coded([lab_of.get(s, ("", "", ""))[1] for s in syms])
    f8 = lambda k: z[k].astype("f8")
    c = another_company(f8("c"))
    dv = np.where(np.isfinite(c), f8("dv"), np.nan)
    m = Market(z["days"], [s.upper() for s in syms], f8("o"), f8("h"), f8("l"), c, dv / c, c, dv, z["spy"], z["spy_avg"], sector=sector, sectors=sectors,
               industry=industry, industries=industries, member=np.isfinite(c), raw_known=False)
    return m


def places(m):
    """Each stock's place by dollars traded over the 63 days up to each day. Only stocks with a price now and a year ago count."""
    T, N = m.f.shape
    x = np.vstack([np.zeros(N), np.cumsum(np.nan_to_num(m.dv), 0)])
    out = np.full((T, N), 10 ** 6, "i4")
    for t in range(252, T):
        usd = np.where(m.live[t] & m.live[t - 252], x[t + 1] - x[t - 62], 0)
        o = np.argsort(-usd, kind="stable")
        o = o[usd[o] > 0]
        out[t, o] = np.arange(1, len(o) + 1)
    return out


# ---- the tests ----------------------------------------------------------------------------------------------------
def grow(r):
    return np.prod(1 + r, -1)


def one_list(m, place, size, recipes, a, b, shuffles=()):
    """All recipes on one list: [per start day (monthly results, random picker, fund)], and the same on shuffled stocks."""
    m.member = place <= size
    out, luck = [], [[] for _ in shuffles]
    for late in lab.LATE:
        p = lab.prepare(m, late, a, b)
        base = lab.pool(p)
        out.append((lab.run(p, recipes), base, p["fund"]))
        for i, seed in enumerate(shuffles):
            luck[i].append((lab.run(p, recipes, np.random.default_rng([seed, late, size])), base))
    return out, luck


def main():
    t0 = time.time()
    say = lambda *a: print(*a, f"  ({time.time() - t0:.0f} s)", flush=True)
    mk = {k: market(k) for k in ("old", "new")}
    rank = {k: places(m) for k, m in mk.items()}
    say("PAST-DATA TEST. Lists ready")
    R = {}
    for n, k, a, b in ERAS:
        for size in LISTS:
            R[n, size], luck = one_list(mk[k], rank[k], size, lab.RECIPES, a, b, range(LUCK) if n == ERAS[0][0] else ())
            if luck:
                R["luck", size] = [float(lab.steady([x for x, _ in one], [y for _, y in one]).max()) for one in luck]
        say(n)
    first, *later = [e[0] for e in ERAS]
    here = {"the Rider": lab.RECIPES.index(lab.TODAY), "short term": lab.RECIPES.index(SHORT)}
    fair = lambda n, size, pick: [float(grow(pick(r)) / grow(p)) for r, p, _ in R[n, size]]
    money = lambda n, size, pick: [round(20000 * float(grow(pick(r)))) for r, _, _ in R[n, size]]
    fund = {n: [round(20000 * float(grow(f))) for _, _, f in R[n, NOW]] for n in (first, *later)}
    out = dict(tried=len(lab.RECIPES) * len(LISTS), fund=fund, lists={}, search={}, passes={})
    print("\n1. WHICH LIST? Money from $20,000 on 4 start days, and the middle fair lead (1.00 is a random picker from the same list)")
    for who, i in here.items():
        pick, mid = (lambda r, i=i: r[i]), {}
        for size in LISTS:
            for n in (first, *later):
                mid[size, n] = float(np.median(fair(n, size, pick)))
                out["lists"][f"{who}, {size}, {n}"] = dict(money=money(n, size, pick), fair=round(mid[size, n], 3))
                print(f"   {who:<11} {size:>5}  {n:<18} {money(n, size, pick)}  fair {mid[size, n]:.2f}")
        ok = [s for s in LISTS if s != NOW and all(mid[s, n] > mid[NOW, n] for n in (first, *later)) and all(sum(x > y for x, y in zip(money(n, s, pick), fund[n])) >= 3 for n in later)]
        out["passes"][f"list for {who}"] = max(ok, key=lambda s: np.median([mid[s, n] for n in (first, *later)])) if ok else None
    print("   the fund:", fund)
    score = {s: lab.steady([r for r, _, _ in R[first, s]], [p for _, p, _ in R[first, s]]) for s in LISTS}
    flat = np.concatenate([score[s] for s in LISTS])
    best = np.argsort(-flat, kind="stable")[:50]
    where = [(LISTS[j // len(lab.RECIPES)], int(j % len(lab.RECIPES))) for j in best]
    luck = [max(R["luck", s][i] for s in LISTS) for i in range(LUCK)]
    print(f"\n2. THE BIG SEARCH. Best t on the practice years {flat[best[0]]:.2f}. Best on shuffled stocks: {[round(x, 2) for x in luck]}")
    for (s, i), j in list(zip(where, best))[:5]:
        print(f"   {flat[j]:.2f}  list {s}, {lab.words(lab.RECIPES[i])}")
    out["best"] = dict(t=round(float(flat[best[0]]), 2), luck=[round(x, 2) for x in luck], list=where[0][0], recipe=lab.words(lab.RECIPES[where[0][1]]))
    top = {n: [np.mean([R[n, s][q][0][i] for s, i in where], 0) for q in range(4)] for n in (first, *later)}
    topbase = {n: [np.mean([R[n, s][q][1] for s, _ in where], 0) for q in range(4)] for n in (first, *later)}
    lines = {}
    for n in (first, *later):
        s, i = where[0]
        lines[n] = {"the best one": (money(n, s, lambda r: r[i]), fair(n, s, lambda r: r[i])),
                    "the best 50": ([round(20000 * float(grow(x))) for x in top[n]], [float(grow(x) / grow(y)) for x, y in zip(top[n], topbase[n])]),
                    "today's Rider": (money(n, NOW, lambda r: r[here["the Rider"]]), fair(n, NOW, lambda r: r[here["the Rider"]]))}
        print(f"   {n}. The fund: {fund[n]}")
        for k, (x, f) in lines[n].items():
            print(f"      {k:<14} {x}  fair {[round(q, 2) for q in f]}")
        out["search"][n] = {k: dict(money=x, fair=[round(q, 3) for q in f]) for k, (x, f) in lines[n].items()}
    for k in ("the best one", "the best 50"):
        out["passes"][k] = all(sum(f > max(1, g) and x > y for f, g, x, y in zip(lines[n][k][1], lines[n]["today's Rider"][1], lines[n][k][0], fund[n])) >= 3 for n in later)
    say("\nPassed:", out["passes"])
    config.data_dir("lab_wide.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    build() if "build" in sys.argv else main()
