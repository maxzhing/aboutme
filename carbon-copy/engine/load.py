"""Database -> Market. Stored prices stay as they were on the day; adjusted ones are worked out here each time."""
import hashlib
import json

import numpy as np
import pandas as pd

from . import config
from .book import Book
from .fundamentals import FEATURES, RULES, is_report, real_split
from .history import coded
from .market import Market

ROWS = 800                       # trading days a decision can look back on


def _table(df, col, days, syms):
    return df.pivot(index="day", columns="sym", values=col).reindex(index=days, columns=syms).to_numpy(float)


def new_owner(c, gap, jump):
    """The day each stock's own history begins, 0 for nearly all of them. A ticker that is silent for `gap` trading days, or opens at
    `jump` times its last price, went to another company: SpaceX got the ticker of a small fund. Nothing older may count.
    Only days with prices for most stocks can be silent, so a source that was down doesn't look like that."""
    live, start = np.isfinite(c), np.zeros(c.shape[1], int)
    heard = np.cumsum(live.mean(1) > .5)
    for i in range(c.shape[1]):
        k = np.where(live[:, i])[0]
        x, y = k[:-1], k[1:]
        new = np.where((heard[y - 1] - heard[x] >= gap) | (c[y, i] >= jump * c[x, i]))[0]
        if len(new):
            start[i] = y[new[-1]]
    return start


def market(store, cfg, until, keep=(), rows=ROWS, with_book=True):
    """Everything up to `until`. `keep` names stocks that must be there even if they no longer count, like held ones."""
    until = str(until)
    days = [r[0] for r in store.rows("SELECT DISTINCT day FROM prices WHERE day<=? ORDER BY day DESC LIMIT ?", (until, rows))][::-1]
    if not days:
        return None
    recent = days[-63:][0]
    least = cfg["universe"]["min_dollar_volume"] * .5
    known = {r["sym"]: r for r in store.dicts("SELECT * FROM companies")}
    big = store.rows("SELECT sym, MAX(src='massive') FROM prices WHERE day>=? AND day<=? GROUP BY sym HAVING AVG(c*v)>=?", (recent, until, least))
    listed = any(k["type"] == "CS" for k in known.values())
    syms = {s for s, massive in big if s != "SPY" and (not massive or not listed or (known.get(s) or {}).get("type") == "CS")}
    syms = sorted((syms | set(keep)) - {"SPY"})
    if not syms:
        return None
    df = pd.read_sql_query("SELECT p.sym, p.day, p.o, p.h, p.l, p.c, p.v, p.vw, p.src FROM json_each(?) w CROSS JOIN prices p ON p.sym=w.value WHERE p.day>=? AND p.day<=?",
                           store.db, params=(json.dumps(syms + ["SPY"]), days[0], until))          # stock by stock, because the whole table takes minutes
    main = df[df.src != "backup"]
    first = main.groupby("sym").day.min()
    back = df[df.src == "backup"]
    acts = store.dicts("SELECT * FROM actions WHERE day>? AND day<=? AND kind IN ('split','dividend') ORDER BY day", (days[0], until))
    raw = {k: _table(main, k, days, syms + ["SPY"]) for k in ("o", "h", "l", "c", "v", "vw")}
    at, di = {s: i for i, s in enumerate(syms + ["SPY"])}, {d: i for i, d in enumerate(days)}
    f = np.ones((len(days), len(syms) + 1))
    from .market import ffill
    held = ffill(raw["c"])
    for a in acts:
        i = at.get(a["sym"])
        t = next((di[d] for d in days[np.searchsorted(days, a["day"]):] if d in di), None)
        if i is None or not t:
            continue
        x = 1 / a["value"] if a["kind"] == "split" else max(.05, 1 - a["value"] / held[t - 1, i]) if held[t - 1, i] > 0 else 1.0
        f[:t, i] *= x
    adj = {k: raw[k] * f for k in ("o", "h", "l", "c", "vw")}
    seen, seen_avg = raw["c"].copy(), raw["vw"].copy()              # the prices people really paid
    dv = raw["c"] * raw["v"]
    u, n = cfg["universe"], len(syms)

    def forget():
        """Another company's prices leave the tables that decide. The prices people paid stay, because the money code needs every one."""
        born = new_owner(adj["c"][:, :n], u["new_owner_gap"], u["new_owner_jump"])
        for i in np.where(born)[0]:
            for x in (*adj.values(), dv):
                x[:born[i], i] = np.nan
        return born
    born = forget()
    if len(back):                                                  # older or missing history from the backup, joined where the two meet
        b = {k: _table(back, k, days, syms + ["SPY"]) for k in ("o", "h", "l", "c", "v", "vw")}
        for s, i in at.items():
            t0, own = di.get(first.get(s), None), i == n or not born[i]
            if not own:
                t0 = born[i]
            if t0 is None:
                sel, x = np.ones(len(days), bool), 1.0
            else:
                near = [t for t in range(t0, min(t0 + 10, len(days))) if np.isfinite(b["c"][t, i]) and np.isfinite(adj["c"][t, i])]
                if not near:
                    continue
                sel, x = np.arange(len(days)) < t0, adj["c"][near[0], i] / b["c"][near[0], i]
            for k in adj:
                adj[k][sel, i] = b[k][sel, i] * x
            if own:
                seen[sel, i], seen_avg[sel, i] = b["c"][sel, i], b["vw"][sel, i]
            dv[sel, i] = (b["c"] * b["v"])[sel, i]
        forget()
    j = at["SPY"]
    spy, spa = adj["c"][:, j].copy(), adj["vw"][:, j].copy()
    tr = dict(store.rows("SELECT day, value FROM series WHERE name='SPY_TR' AND day>=? AND day<=?", (days[0], until)))
    ok = np.isfinite(spy)
    if tr and not ok.all():
        z = np.array([tr.get(d, np.nan) for d in days])
        x = (spy[ok][0] / z[ok][0]) if ok.any() and np.isfinite(z[ok][0]) else 1.0
        fillable = ~ok & np.isfinite(z)
        mid = np.sqrt(z * np.r_[z[:1], z[:-1]])
        spy[fillable], spa[fillable] = z[fillable] * x, mid[fillable] * x
        seen[fillable, j], seen_avg[fillable, j] = spy[fillable], spa[fillable]
    good = np.isfinite(spy)
    if not good.any():
        return None
    e = int(np.where(good)[0][-1]) + 1                              # without a price for the fund a day can't be used
    lo = int(np.where(~good[:e])[0][-1]) + 1 if (~good[:e]).any() else 0
    cut = slice(lo, e)
    c = adj["c"][cut, :n]
    spa = np.where(np.isfinite(spa), spa, spy)
    with np.errstate(all="ignore"):
        v = dv[cut, :n] / c
    info = [known.get(s) or {} for s in syms]
    sector, sectors = coded([x.get("sector") or "" for x in info])
    industry, industries = coded([x.get("industry") or "" for x in info])
    vw = np.where(np.isfinite(adj["vw"]), adj["vw"], (adj["o"] + adj["h"] + adj["l"] + adj["c"]) / 4)[cut, :n]

    def series(name):
        got = store.rows("SELECT day, value FROM series WHERE name=? AND day<=? ORDER BY day", (name, until))
        if not got:
            return None
        s = pd.Series(dict(got)).reindex(sorted(set(days) | {d for d, _ in got})).ffill(limit=5).reindex(days[cut]).to_numpy(float)
        return s if np.isfinite(s[-1]) else None
    m = Market(days[cut], syms, adj["o"][cut, :n], adj["h"][cut, :n], adj["l"][cut, :n], c, v, seen[cut, :n], dv[cut, :n], spy[cut], spa[cut], avg=vw,
               names=[x.get("name") or s for s, x in zip(syms, info)], sector=sector, sectors=sectors, industry=industry, industries=industries,
               vix=series("VIX"), hy=series("HY"))
    m.cik = {s: x.get("cik") for s, x in zip(syms, info)}
    index = store.get("sp500")
    if index and index["day"] <= until:
        m.sp500 = np.isin(syms, index["syms"]) & ~np.isin(syms, cfg["short"]["not_sp500"])
    m.px_syms, m.px_close, m.px_avg = syms + ["SPY"], seen[cut], seen_avg[cut]
    if with_book:
        m.book = book(store, m, cfg)
        m.themes = theme_parts(store)
    return m


def theme_parts(store):
    from . import themes
    read = store.get("theme_parts") or {}                 # what the 10-Ks say, for companies that are still in themes.toml
    return {name: {s: read.get(name, {}).get(s, p) for s, p in parts.items()} for name, parts in themes.exposures(themes.load()).items()}


def _fund_table(store, cik, splits):
    """Features on each filing day. Slow to work out, so kept in a file until the company files something new."""
    from .fundamentals import Company
    n, last = store.rows("SELECT COUNT(*), MAX(filed) FROM facts WHERE cik=?", (cik,))[0]
    if not n:
        return None
    key = hashlib.sha256(json.dumps([cik, n, last, splits, FEATURES, RULES]).encode()).hexdigest()[:20]
    path = config.data_dir("cache", "fund") / f"{cik}-{key}.npz"
    if path.exists():
        z = np.load(path)
        return [str(d) for d in z["filed"]], z["table"]
    c = Company([r for r in store.dicts("SELECT concept, start, end, value, filed, form FROM facts WHERE cik=?", (cik,)) if is_report(r["form"])], splits)
    filed, table = c.table()
    for old in path.parent.glob(f"{cik}-*.npz"):
        old.unlink()
    np.savez(path, filed=np.array(filed), table=table)
    return filed, table


def book(store, m, cfg):
    b = Book()
    by_cik = {c: s for s, c in m.cik.items() if c}
    splits = {}
    for a in store.dicts("SELECT sym, day, value FROM actions WHERE kind='split' AND src!='backup'"):
        if real_split(a["value"]):
            splits.setdefault(a["sym"], []).append((a["day"], a["value"]))
    for s, cik in m.cik.items():
        b.splits[s] = sorted(splits.get(s, []))
        if cik:
            f = _fund_table(store, cik, b.splits[s])
            if f:
                b.fund[s] = f
    for r in store.dicts("SELECT cik, form, items, public_at, text, read FROM filings"):
        if r["cik"] in by_cik:
            b.add("filings", by_cik[r["cik"]], r["public_at"], r["form"], r["items"] or "", (r["text"] or "") if r["read"] else None)
    for r in store.dicts("SELECT * FROM insiders"):
        if r["cik"] in by_cik:
            b.add("insiders", by_cik[r["cik"]], r["public_at"], r["person"], r["code"], r["officer"], r["plan"], r["usd"])
    b.form4, b.form4_all = store.get("form4_read", {}), store.get("insiders_until", "9999")
    for r in store.dicts("SELECT * FROM people"):
        b.add(r["kind"], r["sym"], r["public_at"], r["person"])
        if r["kind"] == "investors":
            b.reports[r["person"]].add(r["public_at"])
    b.congress_until = store.get("congress_until", "0000")
    allowed = cfg["sources"]["finra_on"]                        # counts saved before the terms were read aren't used either
    for r in store.dicts("SELECT sym, public_at, shares FROM shorts") if allowed else ():
        b.add("shorts", r["sym"], r["public_at"], r["shares"])
    for r in store.dicts("SELECT * FROM stories ORDER BY public_at"):
        b.add("stories", r["sym"], r["public_at"], r["impulse"], r["event"], r["title"], r["source"])
        if r["event"] in ("guidance up", "guidance down") and r["about"] >= 1:
            b.add("guidance", r["sym"], r["public_at"], 1 if r["event"] == "guidance up" else -1)
    for r in store.dicts("SELECT * FROM crowd"):
        b.add("crowd", r["sym"], r["day"] + "T00:00:00", r["posts"], r["mood"])          # read by that morning's run, so that run may use it
    for r in store.dicts("SELECT * FROM links"):
        b.add("links", r["sym"], r["public_at"], r["customer"], r["share"])
    for r in store.dicts("SELECT sym, day, public_at FROM earnings"):
        b.add("calendar", r["sym"], r["public_at"], r["day"])
    for s, line in (store.get("news_read") or {}).items():
        for d in line:
            b.add("news_read", s, d + "T00:00:00")
    for r in store.dicts("SELECT name, month, stage FROM themes ORDER BY month"):
        b.stage_line[r["name"]].append((r["month"], r["stage"]))
    for kind, day in (store.get("covers") or {}).items():
        if kind != "shorts" or allowed:
            b.covers(kind, day)
    return b
