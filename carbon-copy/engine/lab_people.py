"""The lab, tenth round: copying people who may know more. `python -m engine.lab_people build`, then `python -m engine.lab_people`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

Nine rounds searched prices and company reports, and one idea passed. This round brings facts that no test here has ever looked at. (Only "reports" was a small part of the
analysts' votes in tests on S&P 500 members since 2010, never by itself.) They come from official US filings, in ZipLime's open copies on Hugging Face (Apache-2.0 and CC0),
each with the moment it became public. Only what was public by the end of a decision's day counts.

  bosses     How many different people from inside a company (or owning over 10% of it) bought its stock on the open market in the last 90 days. SEC form 4, since 2006.
             The live AI has this clue already. It counts once in Owners, and never had an exam, because there was no old data.
  reports    How the stock did against the fund in the 3 days around its last earnings report, for 63 trading days. Form 8-K. Live already too, in Growth and surprises.
  investors  How many of 28 famous investors have it among their 10 biggest stocks. Form 13F, public about 45 days after each quarter, since August 2013.
             Somebody wrote that list of 28 in 2026, knowing who got famous. That flatters this one.
  congress   How many different members of Congress reported in the last 90 days that they bought it. Public about 4 weeks after the trade, since 2014.

Stocks: the 1,750 most traded of each day, which is what the analysts pick from, and S&P 500 members only. Two kinds of shares of one company count once. Prices from the
sixth round. Periods: April 2006 to 2012, 2013 to November 2020, 2021 to December 2026. For investors and congress the second one starts in April 2014, and there is no first.
Nothing is searched. There is one fixed way to read each fact, so it's 8 recipes and 8 exams, 16 tries.

QUESTION 1: COPY THEM. Each month, the 10 stocks that the most people bought or own, at least 3 people each. For reports: the 10 that jumped the most. A tie goes to the more
  traded stock. Each gets a tenth of the money, and empty places stay in the fund. 4 start days, 0.10% for every trade. It passes if
    a. in every period its middle result over 4 start days is ahead of the fund AND of a random picker from the same list, and
    b. in every period it's ahead of the fund on at least 3 of 4 start days, and
    c. over all periods together the t of its monthly lead over the random picker is at least 2.5. With 8 tries, luck alone gets there about once in 20 rounds.
  What passes is built into the app as a line of its own that runs without money. It can only get money after 126 live trading days, if it's ahead by then.

QUESTION 2: IS IT A GOOD CLUE? The average rank score between the clue and each stock's next 3 months, as in the fifth round. 0 is a coin flip. It passes if the score is above 0
  in every period on both lists, and its t over all periods on the long list is at least 2.5.
    If bosses or reports pass, that clue counts triple in its analyst, as the spec does with its best-tested clues.
    If investors or congress pass, the clue joins Owners and counts once.
    If bosses or reports score below 0 over all periods on both lists, that clue stops voting.

THE CATCH: companies that died are missing from both price files (before 2020 from the older one, before 2024 from the newer one). Insiders like to buy after a fall, and some
of those companies never got up again. That would flatter bosses. So next to the results stands how many S&P 500 members with 3 buyers have no price here, compared with the
other members. If that share is more than twice as big in a period, bosses can't pass question 1 or 2, whatever the numbers say.

A pass is still only a past-data test. The live record is the real exam."""
import csv
import json
import os
import sys
import time

import numpy as np
from scipy.stats import rankdata

from . import config, history, lab
from . import lab_fresh as F
from . import lab_wide as W

HF = "https://huggingface.co/datasets/ZipLime/"
PEOPLE, PLACES, BACK, FRESH, AHEAD, STALE = 3, 10, 90, 63, 63, 200      # people it takes, stocks to hold, days, trading days, trading days, days until an investor's last report is too old
ERAS = (("2006 to 2012", "old", "2006-04-01", "2012-12-31"), *W.ERAS[1:])
LATER = "2014-04-01"
FACTS = ("bosses", "reports", "investors", "congress")
BAR, TWICE = 2.5, 2
END = np.datetime64("9999-12-31")
DAY = np.timedelta64(1, "D")


# ---- the facts ----------------------------------------------------------------------------------------------------
def tidy(s):
    return s.upper().replace(".", "-").replace("/", "-")


def owners(names, first, last, spans):
    """Which SEC number each price column belongs to, and from when to when: {number: [(column, from, to)]}. A company that got a new number when it reorganized is followed back.
    spans: (number, ticker, from, to, times seen) of every ticker that was ever written on a filing."""
    by_ticker, life = {}, {}
    for c, s, a, b, n in spans:
        by_ticker.setdefault(tidy(s), []).append((c, a, b, n))
        if c not in life or a < life[c][0]:
            life[c] = (a, tidy(s))
    out = {}
    for j, s in enumerate(names):
        near = [x for x in by_ticker.get(tidy(s), []) if x[1] <= last[j] + 30 * DAY and x[2] >= last[j] - 400 * DAY]
        if not near:
            continue
        c = max(near, key=lambda x: (x[1] <= last[j] <= x[2], x[3]))[0]
        end = END
        for _ in range(4):
            start, old_name = life[c]
            out.setdefault(c, []).append((j, start, end))
            if start <= max(first[j], np.datetime64("2006-03-01")) + 60 * DAY:
                break
            before = [x for x in by_ticker[old_name] if x[0] != c and x[1] < start and start - 200 * DAY <= x[2] <= start + 120 * DAY]
            if not before:
                break
            c, end = max(before, key=lambda x: x[2])[0], start
    return out


def spread(own, ciks, days, *more):
    """Rows of (SEC number, day, …) turned into rows of (price column, day, …)."""
    col, keep = [], []
    for i, (c, d) in enumerate(zip(ciks, days)):
        for j, a, b in own.get(c, ()):
            if a <= d < b:
                col.append(j)
                keep.append(i)
    keep = np.array(keep, int)
    return (np.array(col, "i4"), days[keep], *(x[keep] for x in more))


def number_on(spans):
    """ticker, day -> the SEC number that used it then."""
    by_ticker = {}
    for c, s, a, b, n in spans:
        by_ticker.setdefault(tidy(s), []).append((a - 180 * DAY, b + 180 * DAY, n, c))

    def find(s, d):
        hits = [(n, c) for a, b, n, c in by_ticker.get(tidy(s), ()) if a <= d <= b]
        return max(hits)[1] if hits else -1
    return find


def raw():
    return config.data_dir("lab", "people")


def fetch():
    """The files of ZipLime that this round needs, one after the other."""
    import urllib.request
    want = {"announcements.parquet": "earnings-calendar/resolve/main/data/announcements/part-00000.parquet", "identifiers.parquet": "security-master/resolve/main/data/identifiers/part-00000.parquet",
            "congress-house.parquet": "congress-trading/resolve/main/data/trades/trades-house.parquet", "congress-senate.parquet": "congress-trading/resolve/main/data/trades/trades-senate.parquet"}
    want |= {f"investors-{y}.parquet": f"institutional-portfolio-13f/resolve/main/data/managers/knowledge_year={y}/part-0000.parquet" for y in range(2013, 2027)}
    want |= {f"bosses-{y}-{p:03}.parquet": f"insider-trading/resolve/main/data/pit/knowledge_year={y}/part-{p:03}.parquet" for y in range(2006, 2027) for p in range(17)}
    for name, url in want.items():
        f = raw() / name
        if not f.exists():
            try:
                urllib.request.urlretrieve(HF + url, f)
            except urllib.error.HTTPError as e:
                if e.code != 404:
                    raise
            time.sleep(.4)


def build():
    import duckdb
    fetch()
    q, at = duckdb.connect(), str(raw())
    q.execute("SET TimeZone='America/New_York'")

    def table(sql):
        t = q.execute(sql).fetchnumpy()
        return [np.ma.filled(x) if isinstance(x, np.ma.MaskedArray) else x for x in t.values()]
    day = lambda x: x.astype("datetime64[D]")
    spans = [(int(c), s, np.datetime64(a), np.datetime64(b), n) for c, s, a, b, n in q.execute(f"SELECT cik, value, valid_from, valid_to, observations FROM '{at}/identifiers.parquet' WHERE kind = 'ticker'").fetchall()]
    find = number_on(spans)
    c, d, who = table(f"SELECT DISTINCT issuer_cik::BIGINT, knowledge_date::DATE, coalesce(insider_cik, insider_name) FROM '{at}/bosses-*.parquet' WHERE transaction_code = 'P' AND NOT is_derivative AND operation = 'UPSERT' AND economic_type = 'open_market_purchase' AND issuer_cik IS NOT NULL")
    bosses = (c, day(d), np.unique(who.astype(str), return_inverse=True)[1].astype("i4"))
    c, d = table(f"SELECT DISTINCT cik::BIGINT, announced_date_et::DATE FROM '{at}/announcements.parquet' WHERE announced_date_et IS NOT NULL")
    reports = (c, day(d))
    man, d, s = table(f"""SELECT manager, day, sym FROM (SELECT manager, knowledge_date::DATE AS day, any_value(ticker_at_filing) AS sym, row_number() OVER (PARTITION BY manager, day ORDER BY min(rank)) AS place
        FROM '{at}/investors-*.parquet' WHERE status NOT IN ('EXITED', 'SNAPSHOT') AND NOT is_etf AND ticker_at_filing IS NOT NULL GROUP BY manager, day, cusip) WHERE place <= {PLACES}""")
    d = day(d)
    investors = (np.array([find(a, b) for a, b in zip(s, d)]), d, np.unique(man.astype(str), return_inverse=True)[1].astype("i4"))
    s, d, who = table(" UNION ".join(f"SELECT ticker, filing_date::DATE, member_name FROM '{at}/congress-{h}.parquet' WHERE source_form = 'ptr' AND transaction_type = 'purchase' AND asset_category = 'stock' AND ticker IS NOT NULL AND filing_date >= transaction_date AND superseded_by IS NULL" for h in ("house", "senate")))
    d = day(d)
    congress = (np.array([find(a, b) for a, b in zip(s, d)]), d, np.unique(who.astype(str), return_inverse=True)[1].astype("i4"))
    print(f"{len(bosses[0]):,} purchases by insiders, {len(reports[0]):,} reports, {len(investors[0]):,} top-10 places of investors ({(investors[0] < 0).mean():.0%} without a number), {len(congress[0]):,} purchases in Congress ({(congress[0] < 0).mean():.0%} without a number)")
    for k in ("old", "new", "index_old", "index_new"):
        if k.startswith("index"):                                          # every S&P 500 member, also those without prices
            rows = [x.strip().split("\t") for x in open(os.path.join(history.folder(), "us", "instruments", "sp500.txt")) if x.strip()] if k == "index_old" else list(csv.reader(open(F.MEMBERS)))[1:]
            names = [r[0] for r in rows]
            first, last = np.array([r[1][:10] for r in rows], "datetime64[D]"), np.minimum(np.array([r[2][:10] for r in rows], "datetime64[D]"), np.datetime64("2026-12-23"))
        else:
            z = np.load(config.data_dir("lab") / f"wide_{k}.npz")
            names, days, on = [str(x) for x in z["names"]], z["days"].astype("datetime64[D]"), np.isfinite(z["c"])
            first, last = days[on.argmax(0)], days[len(days) - 1 - on[::-1].argmax(0)]
        own = owners(names, first, last, spans)
        number = np.full(len(names), -1, "i8")
        for c, v in own.items():
            for j, _, end in v:
                if end == END:
                    number[j] = c
        out = dict(names=np.array(names), number=number, first=first, last=last)
        for n, x in zip(FACTS, (bosses, reports, investors, congress)):
            for part, v in zip(("col", "day", "who"), spread(own, *x)):
                out[f"{n}_{part}"] = v
        np.savez_compressed(raw().parent / f"people_{k}.npz", **out)
        print(f"{k}: {(number >= 0).sum():,} of {len(names):,} have an SEC number. " + ", ".join(f"{n} {len(out[n + '_col']):,}" for n in FACTS))


# ---- reading them -------------------------------------------------------------------------------------------------
def people(z, name, d, n, back=BACK):
    """How many different people did it in the last days up to day d, for every stock."""
    q = (z[f"{name}_day"] <= d) & (z[f"{name}_day"] > d - back * DAY)
    pairs = np.unique(z[f"{name}_col"][q].astype("i8") * 10 ** 9 + z[f"{name}_who"][q])
    return np.bincount(pairs // 10 ** 9, minlength=n).astype(float)


def fans(z, d, n):
    """How many investors had each stock among their 10 biggest in the newest report they had filed by day d."""
    day, who, col = z["investors_day"], z["investors_who"], z["investors_col"]
    out, q = np.zeros(n), (day <= d) & (day > d - STALE * DAY)
    for w in np.unique(who[q]):
        mine = q & (who == w)
        out[np.unique(col[mine & (day == day[mine].max())])] += 1
    return out


def reaction(m, z, t):
    """The same sum as the live clue in analysts/growth.py: against the fund, from 2 days before the last report to the day after. nan if it's over 63 trading days old."""
    n, days = len(m.syms), m.days.astype("datetime64[D]")
    q = z["reports_day"] <= days[t]
    last = np.full(n, np.datetime64("1900-01-01"), "datetime64[D]")
    np.maximum.at(last, z["reports_col"][q], z["reports_day"][q])
    k = np.searchsorted(days, last)
    ok = (k <= t) & (t - k <= FRESH) & (k >= 2)
    e, k, i = np.minimum(k + 1, t), np.maximum(k, 2), np.arange(n)
    with np.errstate(all="ignore"):
        return np.where(ok, m.f[e, i] / m.f[k - 2, i] - m.spy[e] / m.spy[k - 2], np.nan)


def clues(m, z, ts):
    """{fact: decisions x stocks}. nan where the company's SEC number isn't known."""
    days, n = m.days.astype("datetime64[D]"), len(m.syms)
    hide = np.where(z["number"] >= 0, 0, np.nan)
    return dict(bosses=np.stack([people(z, "bosses", days[t], n) for t in ts]) + hide, reports=np.stack([reaction(m, z, t) for t in ts]) + hide,
                investors=np.stack([fans(z, days[t], n) for t in ts]) + hide, congress=np.stack([people(z, "congress", days[t], n) for t in ts]) + hide)


def once(number, size):
    """Each month's stocks, but only the most traded one of every company."""
    out = size.copy()
    for row in out:
        line = np.argsort(-row, kind="stable")
        line = line[(row[line] > 0) & (number[line] >= 0)]
        first = line[np.unique(number[line], return_index=True)[1]]
        row[np.setdiff1d(line, first)] = 0
    return out


# ---- the tests ----------------------------------------------------------------------------------------------------
def copy(sig, size, ret, fund, places=PLACES):
    """Monthly results after costs: the best `places` stocks in equal parts, and what's left in the fund. Costs and drifting as in lab.one."""
    M, N = ret.shape
    out, held, w, fw = np.zeros(M), np.zeros(M, int), np.zeros(N), 0.
    for g in range(M):
        q = np.where(np.isfinite(sig[g]) & (size[g] > 0))[0]
        best = q[np.lexsort((-size[g, q], -sig[g, q]))][:places]
        new = np.zeros(N)
        new[best] = 1 / places
        nf, held[g] = 1 - len(best) / places, len(best)
        cost = lab.SIDE * (np.abs(new - w).sum() + abs(nf - fw))
        w, fw = new * (1 + ret[g]), nf * (1 + fund[g])
        r = w.sum() + fw
        out[g] = r - 1 - cost
        w, fw = w / r, fw / r
    return out, held


def rank_score(x, y):
    q = np.isfinite(x) & np.isfinite(y)
    if q.sum() < 100 or np.ptp(x[q]) == 0:
        return np.nan
    return float(np.corrcoef(rankdata(x[q]), rankdata(y[q]))[0, 1])


def average(scores):
    """The average score and its t. 4 start days and 3 months ahead overlap 12 times."""
    x = np.array([s for s in scores if np.isfinite(s)])
    return float(x.mean()), float(x.mean() / x.std(ddof=1) * np.sqrt(len(x) / 12))


def missing(zi, m, a, b):
    """Of the S&P 500 members with 3 buyers, and of the others: which part has no price in our file on that day?"""
    at, days = {s.lower(): j for j, s in enumerate(m.syms)}, m.days.astype("datetime64[D]")
    col = np.array([at.get(str(s).lower().replace(".", "-"), -1) for s in zi["names"]])
    n = np.zeros((2, 2))
    for d in np.arange(a[:7], b[:7], dtype="datetime64[M]").astype("datetime64[D]"):
        t = int(np.searchsorted(days, d))
        on = (zi["first"] <= d) & (zi["last"] >= d) & (zi["number"] >= 0)
        gone, many = (col < 0) | ~np.isfinite(m.f[t, col]), people(zi, "bosses", d, len(col)) >= PEOPLE
        n += [[(on & many & gone).sum(), (on & many).sum()], [(on & ~many & gone).sum(), (on & ~many).sum()]]
    return dict(with_3_buyers=round(n[0, 0] / max(1, n[0, 1]), 3), others=round(n[1, 0] / max(1, n[1, 1]), 3), pairs=int(n[0, 1]))


def verdict(money, fund, base, t):
    """Question 1's rule. money, fund, base: {period: 4 results}."""
    mid = lambda x: float(np.median(x))
    return bool(all(mid(money[e]) > max(mid(fund[e]), mid(base[e])) and sum(a > b for a, b in zip(money[e], fund[e])) >= 3 for e in money) and t >= BAR)


def exam(mk, z, lists, eras=ERAS):
    """Both questions for every fact on one list. mk: prices, z: the facts, lists: who is on the list, each by price file."""
    new = lambda: {f: {} for f in FACTS}
    money, fund, base, held, score, lead, month = new(), new(), new(), new(), new(), new(), {f: [[] for _ in lab.LATE] for f in FACTS}
    for era, k, a, b in eras:
        m = mk[k]
        m.member = lists[k]
        mid, days = np.where(np.isfinite(m.avg), m.avg, m.f), np.array([str(d) for d in m.days])
        for q, late in enumerate(lab.LATE):
            p = lab.prepare(m, late, a, b)
            ts = np.searchsorted(days, p["days"][:len(p["ret"])])
            size, X = once(z[k]["number"], p["size"]), clues(m, z[k], ts)
            on = size > 0
            with np.errstate(all="ignore"):
                after = np.stack([mid[t + 1 + AHEAD] / mid[t + 1] - 1 if t + 1 + AHEAD < len(days) else np.full(len(m.syms), np.nan) for t in ts])
                spy = np.array([m.spy_avg[t + 1 + AHEAD] / m.spy_avg[t + 1] - 1 if t + 1 + AHEAD < len(days) else np.nan for t in ts])
            for f in FACTS:
                late_start = f in ("investors", "congress")
                if late_start and b < LATER:
                    continue
                g = np.array(p["days"][:len(ts)]) >= (LATER if late_start else a)
                x, y, s = np.where(on, X[f], np.nan)[g], np.where(on, after, np.nan)[g], spy[g, None]
                r, h = copy(np.where(x > 0 if f == "reports" else x >= PEOPLE, x, np.nan), size[g], p["ret"][g], p["fund"][g])
                pool = np.where(on, p["ret"], 0).sum(1)[g] / on.sum(1)[g]
                for d, v in ((money, r), (fund, p["fund"][g]), (base, pool)):
                    d[f].setdefault(era, []).append(round(float(20000 * np.prod(1 + v))))
                held[f].setdefault(era, []).append(float(h.mean()))
                month[f][q].append(np.log1p(r) - np.log1p(pool))
                score[f].setdefault(era, []).extend(rank_score(i, j) for i, j in zip(x, y))
                with np.errstate(all="ignore"):
                    many, ok = x > np.nanquantile(x, .9, 1)[:, None] if f == "reports" else x >= PEOPLE, np.isfinite(y)
                lead[f].setdefault(era, []).append(((many & ok & (y > s)).sum(), (many & ok).sum(), (ok & (y > s)).sum(), ok.sum()))
    out = {}
    for f in FACTS:
        right = {e: np.sum(v, 0) for e, v in lead[f].items()}
        out[f] = dict(money=money[f], fund=fund[f], random=base[f], held={e: round(float(np.mean(v)), 1) for e, v in held[f].items()}, t=round(float(np.mean([lab.t_of(np.concatenate(x)) for x in month[f]])), 2),
                      score={e: [round(v, 4) for v in average(x)] for e, x in score[f].items()}, all=[round(v, 4) for v in average([s for e in score[f].values() for s in e])],
                      ahead_of_fund={e: [round(float(v[0] / max(1, v[1])), 3), round(float(v[2] / v[3]), 3)] for e, v in right.items()})
        out[f]["copy_passes"] = verdict(money[f], fund[f], base[f], out[f]["t"])
    return out


def judge(lists, gaps):
    """What the plan does with these results. lists: exam() of the long list and of the S&P 500 members, gaps: missing() by period."""
    long, members = lists.values()
    fair = all(g["with_3_buyers"] <= TWICE * g["others"] or g["with_3_buyers"] == 0 for g in gaps.values())
    out = {}
    for f in FACTS:
        may = fair or f != "bosses"
        for name, x in lists.items():
            out[f"copy {f}, {name}"] = may and x[f]["copy_passes"]
        out[f"{f} is a good clue"] = may and bool(all(v[0] > 0 for x in (long, members) for v in x[f]["score"].values()) and long[f]["all"][1] >= BAR)
        if f in ("bosses", "reports"):
            out[f"{f} stops voting"] = bool(long[f]["all"][0] < 0 and members[f]["all"][0] < 0)
    return out


def main():
    t0 = time.time()
    mk, z = {k: W.market(k) for k in ("old", "new")}, {k: dict(np.load(raw().parent / f"people_{k}.npz")) for k in ("old", "new", "index_old", "index_new")}
    gaps = {e: missing(z[f"index_{k}"], mk[k], a, b) for e, k, a, b in ERAS}
    print("PAST-DATA TEST. S&P 500 members without a price here:", gaps, f"  ({time.time() - t0:.0f} s)", flush=True)
    lists = {"the 1,750 most traded": {k: W.places(m) <= W.NOW for k, m in mk.items()}, "S&P 500 members": {k: F.member_days(m.syms, m.days, k == "old") & m.live for k, m in mk.items()}}
    out = dict(tried=2 * 2 * len(FACTS), missing=gaps, lists={})
    for name, on in lists.items():
        out["lists"][name] = exam(mk, z, on)
        print(f"\n{name}  ({time.time() - t0:.0f} s)")
        for f, x in out["lists"][name].items():
            print(f"  {f}: t of the monthly lead over a random picker {x['t']:.2f}. Score for the next 3 months {x['all'][0]:.4f} (t {x['all'][1]:.2f})")
            for e in x["money"]:
                print(f"     {e:<17} copied {x['money'][e]}  fund {x['fund'][e]}  random {x['random'][e]}  stocks held {x['held'][e]}  score {x['score'][e]}  ahead of the fund after 3 months {x['ahead_of_fund'][e]} (these, all)")
    out["passes"] = judge(out["lists"], gaps)
    print("\nPassed:", out["passes"], f"  ({time.time() - t0:.0f} s)")
    config.data_dir("lab_people.json").write_text(json.dumps(out, indent=1))


# ---- looked at afterwards, only to know. Nothing was decided with it ------------------------------------------------
def _replay(args):
    from . import backtest, pastfacts
    from .analysts import owners
    name, which, a, b, both = args
    m, cfg = history.load(which), config.load()
    m.book = pastfacts.book(m)[0]
    whole = owners.signals
    if both:
        z, at = np.load(raw().parent / f"people_{which}.npz"), {s.lower().replace(".", "-"): s for s in m.syms}
        names = [at.get(str(x)) for x in z["names"]]
        for f in ("congress", "investors"):
            for c, d, w in zip(z[f"{f}_col"], z[f"{f}_day"], z[f"{f}_who"]):
                if names[c]:
                    m.book.add(f, names[c], str(d), str(w))
                if f == "investors":
                    m.book.reports[str(w)].add(str(d))
            m.book.covers(f, LATER)
    else:                                                     # the program as it was: without the two clues, which isn't the same as not knowing them
        owners.signals = lambda v, ok: {k: x for k, x in whole(v, ok).items() if k not in ("congress", "investors")}
    try:
        r = backtest.Replay(m, cfg, config.kit()["votes"], backtest.WITH_FILINGS).run(a, b).result("long")
    finally:
        owners.signals = whole
    return name, both, {k: r[k] for k in ("ai", "fund", "random", "drop", "fund_drop", "ic", "ic_t", "sides") if k in r} | dict(by=r["by"])


def program():
    """The whole long-term program on S&P 500 members, with and without the two new clues."""
    from concurrent.futures import ProcessPoolExecutor

    from . import backtest
    out = {}
    with ProcessPoolExecutor(4) as pool:
        for name, both, r in pool.map(_replay, [(*e[:4], both) for e in backtest.FILED_ERAS if e[3] >= LATER for both in (False, True)]):
            out.setdefault(name, {})["with both clues" if both else "without them"] = r
            print(f"PAST-DATA TEST {name:<18} {'with both clues' if both else 'without them':<16} {r}", flush=True)
    config.data_dir("lab_people_program.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    build() if "build" in sys.argv else program() if "program" in sys.argv else main()
