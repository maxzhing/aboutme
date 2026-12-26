"""The lab, thirty-second round: which companies should long term's analysts choose from? `python -m engine.lab_list build`, then `python -m engine.lab_list`

THE PLAN, written down and committed before any result (December 26, 2026).

Why. Half of long term's money goes into up to 8 stocks that the analysts choose once a week. The live AI lets them choose from about 1,750 stocks. Every past-data test with company reports had only
S&P 500 companies, because only their reports were on disk. So nobody knows how the analysts do on the list that they really use, and the app didn't say so.

NEW DATA. ZipLime's open copies on Hugging Face (Apache-2.0) of every number that US companies filed for computers to read, each with the day it was filed, and of every announcement (form 8-K) since 2004.
The prices, and the 1,750 most traded stocks of each day, come from round six. Stocks under $5.50 stay out, like in the live AI. Insiders, famous investors and Congress come from round ten. Late reports,
signed buyouts and new shares come from the SEC's list of all papers. The reports of the S&P 500 companies come from the same new source here, so both versions stand on the same ground.

THE TWO VERSIONS. The whole long-term program of today: the starter kit's votes, the monthly learning, the costs, the skeptic, and the Rider on its long list. Only one thing is different:
  long     The analysts may buy any of the 1,750 stocks. That's today's version.
  index    They give the same scores, but may only buy companies that were in the S&P 500 on that day. What leaves the S&P 500 is sold at the next weekly decision.

THE TIME. April 2, 2012 to December 30, 2016, then January 3, 2017 to November 10, 2020, then January 4, 2021 to November 20, 2026. Small companies only had to file numbers for computers since the middle of 2011,
so before the yearly reports of early 2012 the analysts would have been half blind on the long list.
Each version runs 4 times: it decides on the last trading day of the week, like the live AI, or one, two or three trading days earlier. Below, every number is the middle of the 4.

THE PASS RULE. Only the analysts' half of the money counts. They switch to the S&P 500 list if ALL of this is true:
  1. over the three periods in a row, their half grows more in a year than it does with the long list,
  2. it ends higher in at least 2 of the 3 periods,
  3. the 20 best ideas of each week do better against the fund over the next 3 months than the 20 best ideas from the long list, on average over all weeks,
  4. over the three periods in a row, their half never falls further behind the fund than it does with the long list.
If one of them is false, everything stays as it is. One try.

WHY IT'S HARD FOR THE CHANGE, on purpose. Failed companies are missing from old prices, and more of them are missing from the long list. That flatters today's version.

WHAT GETS WRITTEN DOWN, whatever comes out: what long term made as it really runs, with the long list, next to the fund. So far the app only knew the numbers with S&P 500 companies.

A pass is still only a past-data test. The live record is the real exam.

THE RESULT (December 26, 2026, 12 runs, one try): FAILED. Everything stays as it is.
                                                          the long list    S&P 500 companies    the fund
  1. their half, a year, April 2012 to November 2026          14.2%             15.0%             13.1%     true
  2. $1 in their half, period by period                 1.70 1.77 2.24    2.62 1.67 1.78    1.75 1.68 2.01     false, ahead in the first period only
  3. their 20 best ideas against the fund in 3 months        -0.03%            -0.08%                       false
  4. the furthest behind the fund                             33.2%             34.6%                       false
All of long term as it really runs, with the long list: 14.7% a year, the fund 13.1%, a typical random picker of the same list less than both. But 13.4% to 15.9%, only because it decides one, two or three
days earlier in the week, so the lead can easily be luck. It was ahead of the fund in 7 to 11 of 15 years. Since 2021 it was BEHIND: 10.8% a year against 12.7%, and since 2023 16.5% against 17.9%.
The older test with S&P 500 companies only had said $47,402 for 2021 to 2026. The real list makes $33,873 to $41,120, and the fund $40,262. The same program with S&P 500 companies only makes $46,470 from this
round's new data, so the data isn't the reason. The list is.
Also seen: the analysts' order isn't a coin flip on the long list. Their daily score is 0.024, 0.026 and 0.058 in the three periods (0.003, 0.035 and 0.023 with S&P 500 companies only). Their 20 best ideas did 0.9%
better in 3 months than the average stock of the long list. But that average stock was 0.9% behind the fund, so nothing was left."""
import csv
import json
import os
import sys
import time
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import date

import numpy as np

from . import answers, backtest, cal, config, history, lab_people as L, lab_wide as W, pastfacts
from .book import Book
from .fundamentals import CONCEPT, Company, is_report, real_split
from .market import Market
from .sources.sec import FORMS, public_time

HF = "https://huggingface.co/datasets/ZipLime/"
ERAS = (("Apr 2012 to 2016", "old", "2012-04-02", "2016-12-30"), ("2017 to Nov 2020", "old", "2017-01-03", "2020-11-10"), ("2021 to Nov 2026", "new", "2021-01-04", "2026-11-20"))
SIZE, LATE, BEST, AHEAD, PICKERS = 1750, (0, 1, 2, 3), 20, 63, 300
SINCE = {"old": "2011-12-01", "new": "2020-12-01"}                       # whose reports are needed: everything that was on a list from here on
PAPERS = "2010-06-01"                                                    # the first day of the other papers and of the insiders' trades
BEFORE, BUCKETS, NEAR = 800, 16, 75                                      # trading days before a period that the analysts look back at; parts that the reports are read in; trading days around a report in which its split happened
VERSIONS = ("long", "index")


# ---- the data -----------------------------------------------------------------------------------------------------
def raw():
    return config.data_dir("lab", "facts")


def db(gigabytes=2):
    """DuckDB would take most of the computer's memory if nobody stops it"""
    import duckdb
    q = duckdb.connect()
    q.execute(f"SET memory_limit = '{gigabytes}GB'"), q.execute("SET threads = 2"), q.execute(f"SET temp_directory = '{raw()}/tmp'"), q.execute("SET enable_progress_bar = false")
    return q


pack = lambda x: np.frombuffer(json.dumps(x).encode(), "u1")
unpack = lambda x: json.loads(x.tobytes())


def fetch():
    """The company numbers quarter by quarter, only the ones that the engine reads, and the numbers of the paragraphs of all announcements. About 1.7 GB pass through, 150 MB stay."""
    import urllib.error
    import urllib.request
    q, tags, part = db(), ",".join(f"'{t}'" for t in CONCEPT), raw() / "part.tmp"

    def get(url):
        for wait in (5, 20, 60, 120, 300):
            try:
                urllib.request.urlretrieve(HF + url, part)
                return True
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return False
                time.sleep(wait)                                          # too many questions in 5 minutes
        raise RuntimeError(f"{url} never answered")
    for y in range(2009, 2027):
        for k in range(1, 5):
            f = raw() / f"{y}q{k}.parquet"
            if not f.exists() and get(f"company-fundamentals/resolve/main/data/facts/knowledge_quarter={y}q{k}/part-00000.parquet"):
                q.execute(f"COPY (SELECT cik::BIGINT cik, tag, period_end, quarters, value, form, filed_date FROM '{part}' WHERE tag IN ({tags}) AND value IS NOT NULL AND unit IN ('USD', 'shares', 'USD/shares') "
                          f"AND period_kind <> 'implausible_duration') TO '{f}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    for k in range(36):
        f = raw() / f"items{k:02}.parquet"
        if not f.exists() and get(f"sec-8k-events/resolve/main/data/items/part-{k:05}.parquet"):
            q.execute(f"COPY (SELECT cik::BIGINT cik, form, string_agg(item_code, ',') items, min(accepted_at) accepted_at, min(filing_date) filing_date FROM '{part}' GROUP BY cik, form, accession_no) "
                      f"TO '{f}' (FORMAT PARQUET, COMPRESSION ZSTD)")
    part.unlink(missing_ok=True)


def begin(end, quarters):
    """The first day of a period that ends with the month of `end`"""
    m = end.year * 12 + end.month - 3 * quarters
    return date(m // 12, m % 12 + 1, 1).isoformat()


def price_splits(names):
    """{ticker: [(day, new shares for each old one)]} from the price file since 2018, and the same for its odd ones, which are spin-offs"""
    good, odd = defaultdict(list), defaultdict(list)
    for s, d, f in db().execute(f"SELECT lower(symbol), report_date, split_factor FROM '{config.data_dir('lab')}/stock_split_events.parquet' ORDER BY 2").fetchall():
        a, b = (float(x) for x in f.split(":"))
        if a > 0 and b > 0 and a != b and s in names:
            (good if real_split(a / b) else odd)[s].append((d, a / b))
    return good, odd


def paid(which, names, days, c, cuts):
    """What people really paid, changed only for later splits. Round six kept prices with every later dividend taken out. With those, a company that pays a lot looks cheaper than it was.
    `cuts` are the splits that the share counts were changed for. If the price file forgot one of them, it's put right here, or else the company would look twice as big as it was."""
    x = np.full(c.shape, np.nan)
    if which == "old":
        for j, n in enumerate(names):
            close, factor = (np.fromfile(os.path.join(history.folder(), "us", "features", n, f + ".day.bin"), "<f4") for f in ("close", "factor"))
            a = int(close[0])
            b = min(len(days), a + len(close) - 1)
            x[a:b, j] = close[1:1 + b - a] / factor[1:1 + b - a]
    else:
        q, at, day = db(), {n: j for j, n in enumerate(names)}, {d: i for i, d in enumerate(days.tolist())}
        q.execute("CREATE TABLE n (s VARCHAR)"), q.executemany("INSERT INTO n VALUES (?)", [(n,) for n in names])
        for s, d, p in q.execute(f"SELECT lower(symbol), report_date, close::DOUBLE FROM '{config.data_dir('lab')}/stock_prices.parquet' JOIN n ON s = lower(symbol) WHERE report_date >= '{days[0]}'").fetchall():
            if d in day:
                x[day[d], at[s]] = p
        for s, line in price_splits(at)[1].items():                       # this file treats a spin-off like a split
            for d, r in line:
                x[days < d, at[s]] *= r
    part = x / c
    three = np.stack([part, np.vstack([part[:1], part[:-1]]), np.vstack([part[:1], part[:1], part[:-2]])])       # one wrong price in the file doesn't count
    with np.errstate(all="ignore"):
        part = np.where(np.isfinite(c), np.nanmedian(three, 0), np.nan)
    for j, n in enumerate(names):
        for d, r in cuts.get(n.upper(), ()):
            forgotten(part[:, j], days, d, r)
    return part * c


def forgotten(part, days, d, r):
    """`part` is one stock's paid price next to its price without later dividends. A step of the size of a split (at least three quarters of it) means that the file forgot that split."""
    i = int(np.searchsorted(days, d))
    g = np.arange(max(0, i - NEAR), min(len(days), i + NEAR // 5))
    g = g[np.isfinite(part[g])]
    if len(g) > 1:
        off = np.abs(np.log(part[g[1:]] / part[g[:-1]] * r))
        k = int(off.argmin())
        if off[k] < abs(np.log(r)) / 4:
            part[:g[k + 1]] /= r


def seen(names, days, x):
    """The price that stood on the screen on each day: what people paid, before the splits that came later"""
    x, at = x.copy(), {n: j for j, n in enumerate(names)}
    for s, line in price_splits(at)[0].items():
        for d, r in line:
            if d <= days[-1]:
                x[days < d, at[s]] *= r
    return x


def companies(which):
    """The prices of round six with the two lists on each day, only the stocks that were ever on one of them, and which SEC number each of them had when"""
    m = W.market(which)
    long, index = W.places(m) <= SIZE, history.member_days([s.lower() for s in m.syms], m.days, which == "old") & m.live
    keep = np.where((long | index)[m.days >= SINCE[which]].any(0))[0]
    on = m.live[:, keep]
    days = m.days.astype("datetime64[D]")
    first, last = days[on.argmax(0)], days[len(days) - 1 - on[::-1].argmax(0)]
    spans = [(int(c), s, np.datetime64(a), np.datetime64(b), n) for c, s, a, b, n in
             db().execute(f"SELECT cik, value, valid_from, valid_to, observations FROM '{L.raw()}/identifiers.parquet' WHERE kind = 'ticker'").fetchall()]
    own = L.owners([m.syms[j] for j in keep], first, last, spans)
    return m, keep, long[:, keep], index[:, keep], {c: [(j, str(a), str(b)) for j, a, b in v] for c, v in own.items()}


def _read(args):
    """The tables of all numbers that one part of the companies had filed on each day, and the splits that their share counts were changed for"""
    which, bucket, own, names, until, cuts = args
    own = {c: v for c, v in own.items() if c % BUCKETS == bucket}
    q = db(1)
    q.execute("CREATE TABLE n (c BIGINT)"), q.executemany("INSERT INTO n VALUES (?)", [(c,) for c in own] or [(-1,)])
    lines = defaultdict(list)
    for c, tag, end, k, v, form, filed in q.execute(f"SELECT cik, tag, period_end, quarters, value, form, filed_date FROM '{raw()}/20*.parquet' JOIN n ON c = cik WHERE quarters BETWEEN 0 AND 4 AND filed_date <= '{until}'").fetchall():
        if is_report(form):
            lines[c].append([tag, begin(end, k) if k else "", end.isoformat(), v, filed.isoformat()])
    out = {}
    for c, rows in lines.items():
        for j, a, b in own[c]:
            mine = [r for r in rows if a <= r[4] < b]
            if mine:
                cut = cuts.get(names[j], []) if which == "new" else pastfacts.splits(mine, until)
                out.setdefault(names[j], []).append((*Company(pastfacts.in_todays_units(mine, cut)).table(), cut))
    return out


def build(which):
    """Reads everything that these companies had filed, once. It takes a while."""
    _, keep, _, _, own = m = companies(which)
    names, until = [m[0].syms[j] for j in keep], str(m[0].days[-1])
    del m, _
    cuts = {s.upper(): v for s, v in price_splits({n.lower() for n in names})[0].items()}
    got = defaultdict(list)
    with ProcessPoolExecutor(3) as pool:
        for part in pool.map(_read, [(which, b, own, names, until, cuts) for b in range(BUCKETS)]):
            for s, v in part.items():
                got[s] += v
    head, tables, at = [], [], 0
    for s, parts in got.items():                                        # the older SEC number of the same company comes first
        parts.sort(key=lambda x: str(x[0][0]))
        filed = [str(d) for x in parts for d in x[0]]
        head.append([s, at, at + len(filed), filed, sorted({(d, r) for x in parts for d, r in x[2]})])
        tables += [x[1] for x in parts]
        at += len(filed)
    q, papers = db(), []
    q.execute("CREATE TABLE n (c BIGINT)"), q.executemany("INSERT INTO n VALUES (?)", [(c,) for c in own])
    forms = ",".join(f"'{x}{a}'" for x in FORMS if x != "8-K" for a in ("", "/A"))
    for c, form, day in q.execute(f"SELECT DISTINCT n.c, form_type, filed_date FROM '{config.data_dir('lab')}/filings/*.parquet' JOIN n ON n.c = TRY_CAST(cik AS BIGINT) WHERE form_type IN ({forms}) AND filed_date >= '{PAPERS}'").fetchall():
        papers += [(names[j], str(day), form, "") for j, a, b in own[c] if a <= str(day) < b]
    for c, form, items, at_, day in q.execute(f"SELECT n.c, form, items, strftime(accepted_at AT TIME ZONE 'UTC', '%Y-%m-%dT%H:%M:%SZ'), filing_date::VARCHAR FROM '{raw()}/items*.parquet' JOIN n ON n.c = cik WHERE filing_date >= '{PAPERS}'").fetchall():
        papers += [(names[j], public_time(at_, day), form, items) for j, a, b in own[c] if a <= day < b]
    np.savez_compressed(raw() / f"book_{which}.npz", head=pack(head), table=np.concatenate(tables), papers=pack(papers))
    print(which, len(head), "of", len(names), "companies have numbers,", len(papers), "papers", flush=True)


def read(which, names):
    """A Book of everything that these companies had filed, and the splits that their share counts were changed for"""
    z, b, here = np.load(raw() / f"book_{which}.npz"), Book(), set(names)
    cuts, table = {}, z["table"]
    for s, a, e, filed, cut in unpack(z["head"]):
        if s in here:
            b.fund[s], cuts[s] = (filed, table[a:e]), cut
    for s, day, form, items in unpack(z["papers"]):
        if s in here:
            b.add("filings", s, day, form, items, None)
    b.covers("filings", PAPERS)
    p = np.load(config.data_dir("lab") / f"people_{which}.npz")
    who = [str(x).upper() for x in p["names"]]
    for kind, n in (("insiders", "bosses"), ("congress", "congress"), ("investors", "investors")):
        for c, d, w in zip(p[f"{n}_col"], p[f"{n}_day"], p[f"{n}_who"]):
            if who[c] in here and str(d) >= PAPERS:
                b.add(kind, who[c], str(d), *((str(w), "P") if kind == "insiders" else (str(w),)))
            if kind == "investors":
                b.reports[str(w)].add(str(d))
        b.covers(kind, PAPERS if kind == "insiders" else L.LATER)
    return b, cuts


def market(which, first, last):
    """The market of one period, with everything that the analysts read, and who was in the S&P 500 on each day"""
    m, keep, long, index, _ = companies(which)
    a, b = max(0, m.index(first) - BEFORE), min(len(m.days), m.index(last) + AHEAD + 2)
    on = (long | index)[a:b].any(0)
    keep, long, index = keep[on], long[a:b][:, on], index[a:b][:, on]
    cut = lambda x: x[a:b][:, keep]
    vix = {r["DATE"]: float(r["CLOSE"]) for r in csv.DictReader(open(os.path.join(history.folder(), "vix.csv")))}
    names = [m.syms[j].lower() for j in keep]
    book, cuts = read(which, [n.upper() for n in names])
    usd = paid(which, names, m.days, m.c[:, keep], cuts)
    dear = np.nan_to_num(seen(names, m.days, usd))[a:b] > config.load()["universe"]["min_price"]
    usd = usd[a:b]
    x = Market(m.days[a:b], [m.syms[j] for j in keep], cut(m.o), cut(m.h), cut(m.l), cut(m.c), cut(m.dv) / usd, usd, cut(m.dv), m.spy[a:b], m.spy_avg[a:b], sector=m.sector[keep], sectors=m.sectors,
               industry=m.industry[keep], industries=m.industries, member=(long | index) & dear, vix=np.array([vix.get(str(d), np.nan) for d in m.days[a:b]]), book=book, raw_known=False)
    return x, index


# ---- the program, once with each list ------------------------------------------------------------------------------
class Weeks(backtest.Replay):
    """The same program. It can decide on an earlier day of the week, and the analysts can be kept to the companies in `may`. `known` holds the scores of each day, which are the same for both lists."""

    def __init__(self, *a, late=0, may=None, known=None, **k):
        super().__init__(*a, **k)
        self.late, self.may, self.known = late, may, {} if known is None else known

    def run(self, first, last):
        days, a, b = self.m.days, self.m.index(first), self.m.index(last)
        started = False
        for t in range(a, b + 1):
            if started:
                self.day(t)
            e = t + self.late                                             # is it that many trading days before the last one of a week?
            nxt = cal.next_day(days[min(e, len(days) - 1)])
            if nxt.isocalendar()[1] != cal.as_date(days[min(e, len(days) - 1)]).isocalendar()[1] or t == a:
                self.decide(t, monthly=cal.last_saturday(nxt).day <= 7 or not started)
                started = True
        return self

    def scores(self, t, v, ok):
        if t not in self.known:
            self.known[t] = super().scores(t, v, ok)
        return self.known[t]

    def choice(self, t, sc):
        return sc if self.may is None else replace(sc, ok=sc.ok & self.may[t])


def ahead(m, r):
    """The 20 best ideas of each decision and all stocks on the same list: how far ahead of the fund after 3 months, on average"""
    best, every = [], []
    for t, sc in r.preds:
        y = answers.forward(m, t, AHEAD)
        if y is not None:
            s = r.choice(t, sc)
            x = np.where(s.ok & np.isfinite(y), s.score, np.nan)
            top = np.argsort(np.where(np.isfinite(x), -x, np.inf), kind="stable")[:BEST]
            best.append(float(y[top].mean()))
            every.append(float(y[np.isfinite(x)].mean()))
    return best, every


def run(args):
    (name, which, first, last), late = args
    m, index = market(which, first, last)
    cfg, known, out = config.load(), {}, {}
    for v in VERSIONS:
        r = Weeks(m, cfg, config.kit()["votes"], backtest.WITH_FILINGS, pickers=PICKERS, late=late, may=index if v == "index" else None, known=known).run(first, last)
        x, line = r.result("long"), r.rows["long"]
        best, every = ahead(m, r)
        out[v] = dict(half=[q["sides"]["analysts"] / 100 for q in line], fund=[q["fund"] / 100 for q in line], all=[q["ai"] / 100 for q in line], best=best, every=every,
                      **{k: x[k] for k in ("random", "drop", "fund_drop", "behind", "ic", "ic_t", "trades_a_month", "by")}, money=x["ai"], fund_money=x["fund"])
    return name, late, out


# ---- the verdict --------------------------------------------------------------------------------------------------
def chain(parts):
    """Several periods one after the other, as one line that starts at 1"""
    out = [1.]
    for p in parts:
        out += [out[-1] * x for x in p]
    return np.array(out)


def behind(half, fund):
    """How far it fell behind the fund at the worst moment, from its best point"""
    x = half / fund
    return float((1 - x / np.maximum.accumulate(x)).max())


def judge(got):
    """got: {period: {late: {version: result}}}. Everything is the middle of the 4 runs."""
    mid, names, lates = lambda x: float(np.median(x)), list(got), list(next(iter(got.values())))
    out = {}
    for v in VERSIONS:
        half = [chain([got[n][k][v]["half"] for n in names]) for k in lates]
        fund = [chain([got[n][k][v]["fund"] for n in names]) for k in lates]
        whole = [chain([got[n][k][v]["all"] for n in names]) for k in lates]
        years = (len(half[0]) - 1) / 252
        out[v] = dict(a_year=mid([h[-1] ** (1 / years) - 1 for h in half]), fund_a_year=mid([f[-1] ** (1 / years) - 1 for f in fund]), whole_a_year=mid([w[-1] ** (1 / years) - 1 for w in whole]),
                      ends={n: mid([got[n][k][v]["half"][-1] for k in lates]) for n in names}, best=mid([np.mean([x for n in names for x in got[n][k][v]["best"]]) for k in lates]),
                      every=mid([np.mean([x for n in names for x in got[n][k][v]["every"]]) for k in lates]), behind=mid([behind(h, f) for h, f in zip(half, fund)]))
    a, b = out["long"], out["index"]
    rule = {"grows more a year": b["a_year"] > a["a_year"], "ahead in 2 of 3 periods": sum(b["ends"][n] > a["ends"][n] for n in names) >= 2, "better best ideas": b["best"] > a["best"],
            "never further behind the fund": b["behind"] <= a["behind"] + 1e-9}
    return out | dict(rule=rule, passed=all(rule.values()))


def main():
    t0, got = time.time(), {}
    print("PAST-DATA TEST", flush=True)
    with ProcessPoolExecutor(3) as pool:
        for name, late, r in pool.map(run, [(e, k) for e in ERAS for k in LATE]):
            got.setdefault(name, {})[late] = r
            print(f"{name:<18} {late} days early   " + "   ".join(f"{v}: the analysts' half x{r[v]['half'][-1]:.2f}, all of long term ${r[v]['money']:,}" for v in VERSIONS) + f"   fund ${r['long']['fund_money']:,}, random ${r['long']['random']:,}", flush=True)
    out = judge(got)
    for v in VERSIONS:
        print(v, {k: x for k, x in out[v].items()})
    print(out["rule"], "PASSED" if out["passed"] else "FAILED", f"({time.time() - t0:.0f} s)")
    (config.data_dir("lab") / "list.json").write_text(json.dumps(dict(verdict=out, runs=got), default=float))


if __name__ == "__main__":
    fetch() if "fetch" in sys.argv else [build(w) for w in ("old", "new")] if "build" in sys.argv else main()
