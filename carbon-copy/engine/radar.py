"""Measures every theme once a month and gives it a stage."""
import json
from datetime import timedelta

import numpy as np

from . import text, themes
from .sources import SourceError
from .sources.sec import SECSearch


def growths(count, end):
    """This year's number against last year's, for any count(start, end)."""
    a, b = end - timedelta(365), end - timedelta(730)
    return themes.growth(count(a, end), count(b, a))


def prices(v, parts):
    """What the theme's own stocks did: 6-month return beyond the market, price-to-sales against history, sales growth, and the 200-day line."""
    i = [v.at[s] for s, p in parts.items() if s in v.at and p >= .25]
    out, below = {}, False
    if i:
        r = v.move(126)[i] - v.spy_move(126)
        if np.isfinite(r).any():
            out["stock_return"] = float(np.nanmean(r))
        if v.t >= 199:
            below = bool(np.nanmean(v.f[-1, i] / v.f[-200:][:, i].mean(0)) < 1)
        if v.book is not None:
            g = v.book.fact(v.syms, "sales_growth")[i]
            if np.isfinite(g).any():
                out["sales"] = float(np.nanmedian(g))
            from .analysts.value import market_value
            with np.errstate(all="ignore"):
                ps = (market_value(v) / v.book.fact(v.syms, "sales_ttm") / v.book.old_price_to_sales(v))[i] - 1
            if np.isfinite(ps).any():
                out["price_to_sales"] = float(np.nanmedian(ps))
            syms = [v.syms[k] for k in i]
            if v.book.has("filings"):
                out["offerings"] = float(np.log1p(sum(v.book.offering(s, 180) for s in syms)))
            if v.book.has("insiders"):
                out["insider_selling"] = float(np.log1p(sum(v.book.officer_sellers(s, 180) for s in syms)))
    return out, below


def measure(g, v):
    """Ask every radar source about every theme, compare the themes, and save a stage with its evidence."""
    list_, end, raw, below = themes.load(), g.now.date(), {}, {}
    search = SECSearch(g.cfg)
    for t in list_:
        x, below[t["name"]] = prices(v, themes.exposures([t])[t["name"]])
        raw[t["name"]] = x
    def talk(count, t, most=2):
        """How often a theme comes up, less the times it only comes up next to a phrase that means something else."""
        def total(a, b):
            return sum(max(0, count(p, a, b) - sum(count(p, a, b, also=x) for x in t["exclude"])) for p in t["phrases"][:most])
        return total
    funds = lambda p, a, b, also="": search.count(p, a, b, also=also, forms="N-1A,485APOS")["filings"]
    filings = lambda p, a, b, also="": search.count(p, a, b, also=also)["filings"]
    jobs = [("arxiv", "papers", lambda s, t: talk(s.count, t)), ("hackernews", "developers", lambda s, t: talk(s.count, t)), ("bluesky", "crowd", lambda s, t: talk(s.count, t, 1)),
            ("usaspending", "contracts", lambda s, t: lambda a, b: s.dollars(t["phrases"], a, b) / 1e6), ("sec", "filings", lambda s, t: talk(filings, t, 1)), ("sec", "funds", lambda s, t: talk(funds, t, 1)),
            ("gdelt", "news", lambda s, t: lambda a, b: s.volume(t["phrases"][0], a, b) * 1000)]
    for source, key, make in jobs:
        def work(s, key=key, make=make):
            n = 0
            for t in list_:
                raw[t["name"]][key] = growths(make(s, t), end)
                n += 1
            return n
        g.safe(source, work)

    def wiki(s):
        for t in list_:
            line = s.views(t["wikipedia"], (end - timedelta(760)).replace(day=1), end)
            n = [x for _, x in line][-24:]
            if len(n) == 24:
                raw[t["name"]]["wikipedia"] = themes.growth(sum(n[12:]), sum(n[:12]))
        return len(list_)
    g.safe("wikipedia", wiki)
    save(g.store, raw, below, end)
    suggest(g, end)


def save(store, raw, below, end):
    z = themes.compare(raw)
    for name in raw:
        groups = themes.group_scores(z[name])
        before = [json.loads(r[0])["groups"].get("hype") for r in store.rows("SELECT evidence FROM themes WHERE name=? AND month<? ORDER BY month DESC LIMIT 7", (name, str(end)))]
        stage = themes.stage(groups, [before[2] if len(before) > 2 else None, before[5] if len(before) > 5 else None], below.get(name, False))
        store.put("themes", [dict(name=name, month=str(end), stage=stage, evidence=json.dumps(dict(groups=groups, z=z[name], raw=raw[name], text=themes.evidence(raw[name], z[name]))))], replace=True)
    store.commit()


def suggest(g, end):
    """New 2 and 3 word phrases that spread through filings. They are only shown, and a person adds them."""
    def work(s):
        def sample(a, b):
            out = {}
            for r in g.store.dicts("SELECT cik, url FROM filings WHERE form='10-Q' AND public_at>=? AND public_at<? GROUP BY cik ORDER BY public_at DESC LIMIT 60", (str(a), str(b))):
                out[r["cik"]] = text.phrases_of(s.text(r["url"])[:200000])
            return out
        now, old = sample(end - timedelta(95), end), sample(end - timedelta(460), end - timedelta(365))
        if len(now) >= 20 and len(old) >= 20:
            known = {p for t in themes.load() for p in t["phrases"]}
            g.store.set("suggested_themes", [dict(phrase=p, companies=n, before=b) for p, n, b in text.new_phrases(old, now) if p not in known][:12])
        return len(now)
    try:
        g.safe("sec", work)
    except SourceError:
        pass
