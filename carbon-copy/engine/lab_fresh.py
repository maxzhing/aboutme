"""The lab, seventh round: data no test has ever looked at. `build`, then `members`, then `python -m engine.lab_fresh`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

The sixth round showed that the live AI rides on a list nobody had tested. Its two rules (the Rider's 10 stocks and short term's 5) were always tested on
S&P 500 members, but the live AI picks from the 1,750 most traded US stocks. On that longer list the Rider ended 2021 to 2026 behind the fund on 3 of 4 start days.
There is a reason to expect that: "the most traded of the strongest stocks" on a long list are often companies without profits that everybody is suddenly
talking about, and those tend to crash. A company only gets into the S&P 500 if it's big, easy to trade, American, and made money over the last year.

NEW DATA: US stocks from January 1999 to December 2000, and Hong Kong stocks from 2004 to November 2026. No recipe in this project has ever been run on either.
Prices come from the same open file as in round six, through the same cleaning. Dead companies are missing here too. So next to each result stands what a random
picker made from the very same list ("fair" is the result divided by that).

Question 1: DOES RIDING WINNERS WORK AT ALL on stocks it has never seen? Both rules on Hong Kong's 200 most traded stocks. No decision hangs on it, but if a rule makes
  less than a random picker there on 3 of 4 start days, the app has to say so, and no later round may give that rule more money.
Question 2: S&P 500 MEMBERS ONLY, as they were on each day, or today's list? Each rule by itself, in four periods. The last three were seen before on other
  price files: 2001 to 2012 and 2021 on pointed to members, 2013 to 2020 pointed to the long list. So 1999 and 2000 decide. Members only goes into the app if
    a. in 1999 and 2000 its middle result over 4 start days is higher than today's list gives (there, the 1,000 most traded, because the file has fewer stocks), and
    b. it's also higher in at least 2 of the 3 periods seen before, and
    c. it ends ahead of the fund on at least 3 of 4 start days in both later periods, and
    d. its deepest fall from a peak (middle of 4 start days) is smaller in at least 3 of the 4 periods.
Question 3: THE SAME IDEA IN HONG KONG. The 75 most traded companies, about as many as its main index has, or the 300 most traded? Only shown, because it isn't the same rule.

A pass is still only a past-data test. The live record is the real exam."""
import bz2
import csv
import json
import os
import sys

import numpy as np

from . import config, history, lab
from . import lab_wide as W
from .market import Market

SETS = {"US": dict(land="US", clock="IBM", fund="spy", since="1994-11-30", until="2001-02-01", most=1000), "HK": dict(land="HK", clock="0005.HK", fund="2800.hk", since="2000-01-03", until="2026-12-05", most=600)}
MEMBERS = os.path.join(os.path.dirname(__file__), "lab_members.csv")
FROZEN, INDEX = .30, 50                  # small price steps (1/8 dollar, or 1 cent on a 50 cent share) make many days without a change


def hong_kong():
    """symbol -> (name, sector, industry) of the companies on the Hong Kong exchange."""
    with bz2.open(os.path.join(history.folder(), "eq.bz2"), "rt", encoding="utf-8") as f:
        return {r["symbol"].lower(): (r["name"], r["sector"] or "", r["industry"]) for r in csv.DictReader(f) if r["symbol"].endswith(".HK") and r["exchange"] == "HKG" and r["industry"]}


def index(C, usd, known):
    """The fund, day by day. Before its first price: the 50 most traded companies, weighted by the money traded in the 63 days before."""
    T, N = C.shape
    total = np.vstack([np.zeros(N), np.cumsum(np.nan_to_num(usd), 0)])
    out = np.zeros(T)
    for t in range(1, T):
        if np.isfinite(known[t]):
            out[t] = known[t]
            continue
        w = np.where(np.isfinite(C[t]) & np.isfinite(C[t - 1]), total[t] - total[max(0, t - 63)], 0)
        top = np.argsort(-w, kind="stable")[:INDEX]
        if w[top].sum() > 0:
            top = top[w[top] > 0]
            out[t] = np.average(C[t, top] / C[t - 1, top] - 1, weights=w[top])
    return 100 * np.cumprod(1 + out)


def build():
    for k, x in SETS.items():
        names_ok = W.companies() if k == "US" else hong_kong()
        names, P, moves, days = W.from_file(x["land"], names_ok, x["clock"], x["since"], x["until"], x["fund"])
        S = names.index(x["fund"])
        rest = [j for j in range(len(names)) if j != S]
        known = np.where(np.isfinite(P["close"][:, S]), moves[:, S], np.nan)
        shape = np.mean([P[f][:, S] for f in ("open", "high", "low", "close")], 0) / P["close"][:, S]
        out = W.clean(days, [names[j] for j in rest], {f: v[:, rest] for f, v in P.items()}, moves[:, rest], x["most"], FROZEN)
        fund = index(out["c"].astype("f8"), out["dv"], known)
        np.savez(config.data_dir("lab") / f"fresh_{k}.npz", **out, spy=fund, spy_avg=fund * np.where(np.isfinite(shape), shape, 1))


# ---- who was in the S&P 500 on each day ---------------------------------------------------------------------------
def members_file():
    """engine/lab_members.csv: symbol, first day, day it was gone, with today's symbols. 1999 to November 2020 is the starter kit's list. After that: the kit's list of
    December 2026 with its joining days, and dated lists from the packages pytickersymbols (MIT) and index-constituents-sp500. A company that left between two lists
    counts as a member until the later one, so the bad months before it was thrown out are never hidden."""
    old = [x.strip().split("\t") for x in open(os.path.join(history.folder(), "us", "instruments", "sp500.txt")) if x.strip()]
    now = {r["symbol"]: r["joined"] for r in csv.DictReader(open(os.path.join(os.path.dirname(history.folder()), "members_2026.csv")))}
    lists = json.loads((config.data_dir("lab") / "snapshots.json").read_text())
    dates, new_name = sorted(lists), renamed({a.lower().replace(".", "-") for a, _, _ in old})
    in_list = {}
    for d in dates:
        for x in lists[d]:
            in_list.setdefault(new_name.get(x, x), []).append(d)

    def gone(x):
        seen = in_list.get(x)
        after = [d for d in dates if d > seen[-1]] if seen else dates[:1]
        return after[0] if after else "9999-12-31"
    rows, last = [], {}
    for a, s, e in old:
        a = a.lower().replace(".", "-")
        x = new_name.get(a, a)
        if e < "2020-12-01":
            rows.append((x, s, e))
        else:
            last[x] = s
    for x, s in last.items():
        rows.append((x, s, "9999-12-31" if x in now else gone(x)))
    for x, s in now.items():
        if x not in last:
            rows.append((x, max(s, "2020-12-01"), "9999-12-31"))
    for x, seen in in_list.items():
        if x not in last and x not in now:
            rows.append((x, seen[0], gone(x)))
    with open(MEMBERS, "w", newline="") as f:
        csv.writer(f).writerows([("symbol", "from", "gone"), *sorted(set(rows))])


def renamed(symbols):
    """Old ticker -> today's ticker, for companies that moved exactly alike in the two price files from November 2018 to November 2020."""
    a, b = np.load(config.data_dir("lab") / "wide_old.npz"), np.load(config.data_dir("lab") / "wide_new.npz")
    days = [d for d in a["days"] if d in set(b["days"])][-500:]
    ia, ib = np.searchsorted(a["days"], days), np.searchsorted(b["days"], days)

    def moves(z, i, names):
        j = [k for k, x in enumerate(z["names"]) if str(x) in names]
        c = z["c"][i][:, j].astype("f8")
        ok = np.isfinite(c).all(0)
        r = c[1:, ok] / c[:-1, ok] - 1
        r = r - r.mean(0)
        return [str(z["names"][k]) for k, q in zip(j, ok) if q], r / np.sqrt((r ** 2).sum(0))
    have = {str(x) for x in b["names"]}
    na, ra = moves(a, ia, set(symbols) - have)
    nb, rb = moves(b, ib, have)
    c = ra.T @ rb
    return {x: nb[int(k)] for x, k, v in zip(na, c.argmax(1), c.max(1)) if v > W.SAME}


def member_days(syms, days, own_names=False):
    """days x stocks: who was in the index. `own_names` is for the starter kit's prices, which use the tickers of 2020."""
    if own_names:
        rows = [(a.lower().replace(".", "-"), s, e) for a, s, e in (x.strip().split("\t") for x in open(os.path.join(history.folder(), "us", "instruments", "sp500.txt")) if x.strip())]
    else:
        rows = [(r["symbol"], r["from"], r["gone"]) for r in csv.DictReader(open(MEMBERS))]
    at, out = {s.lower(): j for j, s in enumerate(syms)}, np.zeros((len(days), len(syms)), bool)
    for x, s, e in rows:
        if x in at:
            out[(days >= s) & (days <= e), at[x]] = True
    return out


def market(k):
    z = np.load(config.data_dir("lab") / f"fresh_{k}.npz")
    lab_of, syms = history.labels() if k == "US" else hong_kong(), [str(x) for x in z["names"]]
    industry, industries = history.coded([lab_of.get(s, ("", "", ""))[2] for s in syms])
    sector, sectors = history.coded([lab_of.get(s, ("", "", ""))[1] for s in syms])
    o, h, l, c, dv = (z[x].astype("f8") for x in ("o", "h", "l", "c", "dv"))
    dv = np.where(np.isfinite(c), dv, np.nan)
    return Market(z["days"], [s.upper() for s in syms], o, h, l, c, dv / c, c, dv, z["spy"], z["spy_avg"], sector=sector, sectors=sectors, industry=industry, industries=industries,
                  member=np.isfinite(c), raw_known=False)


# ---- the tests ----------------------------------------------------------------------------------------------------
RULES = {"the Rider": lab.TODAY, "short term": W.SHORT}
HK, PERIODS = ("2004-01-01", "2026-11-30"), (("1999 and 2000", "US", "1999-01-01", "2000-12-29", 1000), *((*e, W.NOW) for e in W.ERAS))


def fall(r):
    """The deepest fall from a peak, month by month."""
    c = np.r_[1, np.cumprod(1 + r)]
    return float((1 - c / np.maximum.accumulate(c)).max())


def look(m, member, a, b):
    """Both rules on one list: rule -> middle and all 4 results. Money from $20,000."""
    m.member = member
    out = {k: dict(money=[], fair=[], fall=[]) for k in (*RULES, "the fund", "random picker")}
    for late in lab.LATE:
        p = lab.prepare(m, late, a, b)
        base = lab.pool(p)
        for k, r in [*zip(RULES, lab.run(p, list(RULES.values()))), ("the fund", p["fund"]), ("random picker", base)]:
            out[k]["money"].append(round(20000 * float(np.prod(1 + r))))
            out[k]["fair"].append(round(float(np.prod(1 + r) / np.prod(1 + base)), 3))
            out[k]["fall"].append(round(fall(r), 3))
    return out


def main():
    mid = lambda x: float(np.median(x))
    out = dict(hong_kong={}, lists={}, passes={}, tried=len(RULES) * 3)
    line = lambda k, x: print(f"   {k:<34} {x['money']}  middle ${mid(x['money']):,.0f}  fair {mid(x['fair']):.2f}  deepest fall {mid(x['fall']):.0%}")
    m = market("HK")
    place = W.places(m)
    print("PAST-DATA TEST. 1 and 3. HONG KONG, January 2004 to November 2026, from 20,000 Hong Kong dollars, 4 start days")
    for n in (200, 75, 300):
        x = out["hong_kong"][str(n)] = look(m, place <= n, *HK)
        for k in x:
            line(f"{n} stocks, {k}", x[k])
    for k in RULES:
        out["passes"][f"{k} works in Hong Kong"] = sum(f < 1 for f in out["hong_kong"]["200"][k]["fair"]) < 3
    print("\n2. MEMBERS OF THE S&P 500, OR TODAY'S LIST?")
    mk = {k: W.market(k) for k in ("old", "new")} | {"US": market("US")}
    rank, inside = {k: W.places(x) for k, x in mk.items()}, {k: member_days(x.syms, x.days, k == "old") & x.live for k, x in mk.items()}
    for n, k, a, b, size in PERIODS:
        x = out["lists"][n] = dict(today=look(mk[k], rank[k] <= size, a, b), members=look(mk[k], inside[k], a, b))
        print(f" {n}")
        for w, label in (("today", "today's list"), ("members", "members only")):
            for r in (*RULES, "random picker"):
                line(f"{label}, {r}", x[w][r])
        line("the fund", x["today"]["the fund"])
    for r in RULES:
        cell = lambda n, w, f: mid(out["lists"][n][w][r][f])
        names = [p[0] for p in PERIODS]
        more = [cell(n, "members", "money") > cell(n, "today", "money") for n in names]
        calm = [cell(n, "members", "fall") < cell(n, "today", "fall") for n in names]
        ahead = [sum(x > y for x, y in zip(out["lists"][n]["members"][r]["money"], out["lists"][n]["members"]["the fund"]["money"])) for n in names[2:]]
        out["passes"][f"members only for {r}"] = bool(more[0] and sum(more[1:]) >= 2 and min(ahead) >= 3 and sum(calm) >= 3)
        print(f" {r}: more money {more}, smaller fall {calm}, start days ahead of the fund in the two later periods {ahead}")
    print("\nPassed:", out["passes"])
    config.data_dir("lab_fresh.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    build() if "build" in sys.argv else members_file() if "members" in sys.argv else main()
