"""Old SEC filings for the past-data tests: what every S&P 500 member had filed, on the day it was filed.

Old prices were later changed for stock splits, so share counts and earnings per share are put into the same units first.
That changes no decision: price times shares comes out the same as it was that day."""
import csv
import gzip
import hashlib
import io
import json
import re
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import httpx
import numpy as np

from . import config, fundamentals
from .book import Book
from .fundamentals import CONCEPT, FEATURES, RULES, Company
from .sources import SourceError
from .sources.sec import FORMS, facts_from, public_time

RAW = "https://raw.githubusercontent.com/"
LISTS = {"2021.json": RAW + "jadchaar/sec-cik-mapper/e58c70f6d75f83bd0f2c347b7162a1b6b3d87df5/mappings/stocks/ticker_to_cik.json",      # as it was in December 2021, so it still has companies that are gone now
         "now.json": RAW + "jadchaar/sec-cik-mapper/main/mappings/stocks/ticker_to_cik.json",
         "sp500.csv": RAW + "datasets/s-and-p-500-companies/main/data/constituents.csv"}
START = "2009-06-01"
# Companies that got a new SEC number when they reorganized. Their older filings are under the old one.
OLD = dict(DIS=[1001039], GOOG=[1288776], GOOGL=[1288776], CI=[701221], MDT=[64670], ETN=[31277], AVGO=[1649338, 1441634], WBA=[104207], ICE=[1174746], BKR=[808362], APA=[6769], XRX=[108772], BLK=[1364742],
           VTRS=[1623613, 69499], MYL=[1623613, 69499], LIN=[884905], XOM=[34088], STX=[1137789], AON=[315293])


def folder():
    return config.data_dir("cache", "past")


def numbers():
    """symbol -> the SEC numbers it may stand for, the most likely first."""
    out = {}
    for name, url in LISTS.items():
        f = folder() / name
        if not f.exists():
            r = httpx.get(url, timeout=60, follow_redirects=True)
            r.raise_for_status()
            f.write_bytes(r.content)
        text = f.read_text()
        pairs = [(r["Symbol"], r["CIK"]) for r in csv.DictReader(io.StringIO(text))] if name.endswith("csv") else json.loads(text).items()
        for s, c in pairs:
            line = out.setdefault(s.upper().replace(".", "-"), [])
            if int(c) not in line:
                line.append(int(c))
    return out


def _page(x):
    return [[x["form"][i], x["items"][i], public_time(x["acceptanceDateTime"][i], x["filingDate"][i])] for i, f in enumerate(x["form"]) if f in FORMS or f.removesuffix("/A") in FORMS]


def fetch(sec, cik):
    """One company's numbers and list of filings, kept on disk."""
    f = folder() / f"{cik}.json.gz"
    if f.exists():
        return json.loads(gzip.decompress(f.read_bytes()))
    x = sec.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]
    lines = _page(x["recent"])
    for p in x.get("files") or []:
        if p["filingTo"] >= START:
            lines += _page(sec.get(f"https://data.sec.gov/submissions/{p['name']}"))
    try:
        facts = [[r.value["concept"], r.value["start"], r.value["end"], r.value["value"], r.public_at] for r in facts_from(cik, sec.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"))]
    except SourceError:                                       # filed, but never with numbers a computer can read
        facts = []
    out = dict(facts=facts, filings=[r for r in lines if r[2] >= START])
    f.write_bytes(gzip.compress(json.dumps(out).encode(), 5))
    return out


def only_reports(facts, filings):
    """Leaves out profits from proxy statements, like the live program does. The files on disk don't say which form a number came from. But when the profit of a finished
    year changes on a day without a quarterly or yearly report, it came from one."""
    days = {np.datetime64(at[:10]) + np.timedelta64(k, "D") for form, _, at in filings if re.match(r"10-[KQ]", form) for k in range(4)}      # a report sent in the evening is dated the next working day
    seen, out = {}, []
    for r in sorted(facts, key=lambda r: r[4]):
        k = tuple(r[:3])
        if CONCEPT.get(r[0]) == "income" and r[3] != seen.get(k, r[3]) and np.datetime64(r[4]) not in days:
            continue
        seen[k] = r[3]
        out.append(r)
    return out


def splits(rows, until):
    """Stock splits, from the company's own filings: a share count or earnings per share for the same quarter that comes back
    multiplied in a later filing. The split belongs to the first filing where the share count on the cover jumped with it."""
    seen, found = {}, []
    for c, start, end, v, filed in sorted(rows, key=lambda r: r[4]):
        kind = CONCEPT.get(c)
        if filed > until or kind not in ("eps", "shares_used") or not v:
            continue
        old = seen.get((c, start, end))
        if old and old[0] * v > 0 and (kind == "shares_used" or abs(old[0]) >= .4):
            r = v / old[0] if kind == "shares_used" else old[0] / v
            near = min(NICE, key=lambda n: abs(np.log(r / n)))
            if abs(np.log(r / near)) < (.02 if kind == "shares_used" else .03) and filed > old[1]:
                found.append((old[1], filed, near, kind))
        seen[c, start, end] = (v, filed)
    covers_ = []
    for tag in ("EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding"):
        line = {}
        for r in sorted((r for r in rows if r[0] == tag and r[3] > 0), key=lambda r: r[2]):
            line[r[4]] = r[3]                                 # the newest count in each filing
        covers_.append(sorted(line.items()))
    out = []
    for near in sorted({x[2] for x in found}):
        hits = sorted((a, b, k) for a, b, n, k in found if n == near)
        while hits:
            a, b, _ = hits[0]
            for x, y, _ in hits:                                 # every restated quarter narrows down when it happened
                if x < b and y > a:
                    a, b = max(a, x), min(b, y)
            same = [h for h in hits if h[0] < b and h[1] > a]
            hits = [h for h in hits if h not in same]
            day, sure = b, any(h[2] == "shares_used" for h in same)
            for (_, s0), (d1, s1) in (q for line in covers_ for q in zip(line, line[1:])):
                if a < d1 <= b and abs(np.log(s1 / s0 / near)) < .15:
                    day, sure = d1, True
                    break
            if len(same) >= 2 and sure:                       # one odd number is a typing mistake, and earnings alone also change when the accounting does
                out.append((day, float(near), a))
    real = []
    for day, r, a in out:                                     # two splits can also show up as one big one, in a filing that goes back past both
        inside = [q for d, q, _ in out if a < d <= day and q != r]
        if not (len(inside) >= 2 and abs(np.prod(inside) / r - 1) < .01):
            real.append((day, r))
    return sorted(real)


NICE = [n / d for n, d in ((2, 1), (3, 1), (4, 1), (5, 1), (6, 1), (7, 1), (8, 1), (10, 1), (15, 1), (20, 1), (25, 1), (30, 1), (40, 1), (50, 1), (3, 2), (5, 4), (4, 3), (5, 2),
                           (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 8), (1, 10), (1, 15), (1, 20), (1, 25), (1, 30), (2, 3))]


def in_todays_units(rows, cuts):
    """Every share count and earnings per share as if all later splits had already happened, like the prices."""
    out = []
    for c, start, end, v, filed in rows:
        k = np.prod([r for d, r in cuts if d > filed]) if cuts else 1.0
        kind = CONCEPT.get(c)
        out.append(dict(concept=c, start=start, end=end, filed=filed, value=v / k if kind == "eps" else v * k if kind in ("shares", "shares_used") else v))
    return out


def covers(filings, first, last):
    """Did this company file reports through its time in the index? A symbol that was given to another company fails here."""
    days = sorted(np.datetime64(at[:10]) for form, _, at in filings if re.match(r"10-[KQ]", form))
    a, b = max(np.datetime64(first), np.datetime64("2010-01-01")), np.datetime64(last)
    if not days or b <= a:
        return False
    marks = np.arange(a + np.timedelta64(130, "D"), b + np.timedelta64(1, "D"), np.timedelta64(30, "D"))
    if not len(marks):
        marks = np.array([b])
    line = np.array(days)
    k = np.searchsorted(line, marks, "right") - 1
    return float(np.mean([i >= 0 and marks[j] - line[i] < np.timedelta64(200, "D") for j, i in enumerate(k)])) >= .8


def chain(parts):
    """A company's filings under its newest number, and before those, under its older ones. The old unit may still file for itself, and that doesn't count."""
    facts, filings = [], []
    for y in parts:
        first = min([r[2][:10] for r in filings if re.match(r"10-[KQ]", r[0])], default="9999")
        facts += [r for r in y["facts"] if r[4] < first]
        filings += [r for r in y["filings"] if r[2][:10] < first]
    return dict(facts=facts, filings=sorted(filings, key=lambda r: r[2]))


def one(args):
    sym, cik, first, last, until = args
    parts = [json.loads(gzip.decompress(f.read_bytes())) for c in dict.fromkeys([cik, *OLD.get(sym, [])]) if (f := folder() / f"{c}.json.gz").exists()]
    x = chain(parts)
    x["facts"] = only_reports(x["facts"], x["filings"])
    if not x["facts"] or not covers(x["filings"], first, last):
        return sym, cik, None
    cuts = splits(x["facts"], until)
    filed, table = Company(in_todays_units([r for r in x["facts"] if r[4] <= until], cuts)).table()
    return sym, cik, (filed, table, cuts, [r for r in x["filings"] if r[2][:10] <= until])


def download(sec, markets, say=print):
    """Everything the tests need, once. About 10 minutes. The SEC allows 10 calls a second, and this stays under it."""
    want = sorted({c for m in markets for _, c, *_ in wanted(m)})
    left = [c for c in want if not (folder() / f"{c}.json.gz").exists()]

    def get(c):
        try:
            fetch(sec, c)
        except SourceError as e:
            return c, str(e)
    bad = []
    with ThreadPoolExecutor(3) as pool:
        for k, r in enumerate(pool.map(get, left), 1):
            bad += [r] if r else []
            if k % 100 == 0:
                say(f"  company history: {k} of {len(left)}")
    return bad


def wanted(m):
    """(symbol, SEC number, first and last day in the index) for every member since 2010."""
    maps, days, out = numbers(), np.array([str(d) for d in m.days]), []
    for i, s in enumerate(m.syms):
        d = days[m.member[:, i] & (days >= "2010-01-01")]
        for c in maps.get(s, []) + OLD.get(s, []) if len(d) else []:
            out.append((s, c, d[0], d[-1], days[-1]))
    return out


def here(markets):
    """Is nearly everything on disk already? A few companies never answer."""
    want = {c for m in markets for _, c, *_ in wanted(m)}
    return sum((folder() / f"{c}.json.gz").exists() for c in want) >= .97 * len(want)


def book(m):
    """A Book of everything filed, and which members it couldn't cover."""
    jobs = [j for j in wanted(m) if (folder() / f"{j[1]}.json.gz").exists()]
    f = folder() / f"book-{m.days[-1]}-{RULES}-{hashlib.sha256(json.dumps([jobs, fundamentals.ONCE]).encode()).hexdigest()[:10]}.npz"      # another list of members needs another book
    b, got = Book(), {}
    if f.exists():
        z = np.load(f, allow_pickle=False)
        head, table = json.loads(str(z["head"])), z["table"]
        for s, a, e, filed, lines in head:
            got[s] = (filed, table[a:e], lines)
    else:
        with ProcessPoolExecutor(4) as pool:
            for s, c, r in pool.map(one, jobs, chunksize=8):
                if r and s not in got:
                    got[s] = (r[0], r[1], r[3])
        head, parts, at = [], [], 0
        for s, (filed, t, lines) in got.items():
            head.append([s, at, at + len(t), filed, lines])
            parts.append(t)
            at += len(t)
        np.savez_compressed(f, head=json.dumps(head), table=np.concatenate(parts))
    for s, (filed, t, lines) in got.items():
        b.fund[s] = ([str(d) for d in filed], t)
        for form, items, day in lines:
            b.add("filings", s, day, form, items or "", None)
    b.covers("filings", "2010-01-01")
    days = np.array([str(d) for d in m.days])
    missing = [s for i, s in enumerate(m.syms) if s not in got and (m.member[:, i] & (days >= "2010-01-01")).any()]
    return b, missing


__all__ = ["FEATURES", "book", "download", "wanted"]
