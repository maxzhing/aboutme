"""Famous companies on their way to the stock market. It only watches: nothing that decides, grades or scores ever reads this.

ipos.toml says whom to watch, and what a person read in the news with its day and link. The rest is looked up once a morning: the papers at the SEC, the calendar
of openings, a headline, and our own prices once a stock trades. What can't be looked up stays as it was, with the day of the last answer, and the page says so."""
import re
import tomllib
from datetime import timedelta

from . import cal, config
from .sources import Down, Finnhub, HackerNews, SourceError
from .sources.sec import SECSearch

SHELL = re.compile(r"\b(acquisitions?|spac|blank check|capital corp|merger)\b", re.I)          # an empty company that looks for another one to buy
ODD = (SourceError, KeyError, ValueError, TypeError, IndexError, AttributeError)


def watch(s):
    """The list of companies. The demo brings its own, all made up."""
    mine = s.get("ipos_watch")
    if mine:
        return mine
    with open(config.ROOT / "ipos.toml", "rb") as f:
        return tomllib.load(f)["company"]


def look(s, cfg, now, say=print, make=None, days=1):
    """Once every so many days. It never stops a run: whatever goes wrong is written down in `missed`."""
    x, c, today = s.get("ipos") or {}, cfg["ipos"], now.date()
    if x.get("day") and x["day"] > str(today - timedelta(days)):
        return x
    src = make or dict(sec=SECSearch(cfg), finnhub=Finnhub(cfg), hackernews=HackerNews(cfg))
    x = dict(papers=x.get("papers") or {}, asked=x.get("asked") or {}, news=x.get("news") or {}, offers=x.get("offers") or {}, dates=x.get("dates"), dates_day=x.get("dates_day"))
    missed, list_ = [], watch(s)

    def papers(q, w):
        cik = (x["papers"].get(w["key"]) or {}).get("cik") or q.find(w["sec"], today - timedelta(c["search_days"]), today)
        x["papers"][w["key"]] = q.way(cik, w.get("opened") or today) if cik else None
        x["asked"][w["key"]] = str(today)

    def news(q, w):
        x["news"][w["key"]] = q.headline(w.get("search", w["name"]), "IPO", today - timedelta(c["headline_days"]), c["headline_points"])

    def dates(q):
        x["dates"], x["dates_day"] = list(q.openings(today - timedelta(7), today + timedelta(c["ahead_days"]))), str(today)
        x["offers"] |= {w["key"]: float(d["price"]) for w in list_ for d in x["dates"] if d["priced"] and _same(d["name"], w) and re.fullmatch(r"\d+(\.\d+)?", d["price"] or "")}      # the calendar forgets it after some days

    def ask(name, work, rows=None):
        q = src[name]
        if q.ready():
            missed.append(name)
            return
        for w in rows if rows is not None else [None]:
            try:
                work(q, w) if w else work(q)
            except Down:
                missed.append(name)
                return
            except ODD:                                                  # one odd answer doesn't stop the others
                missed.append(name)
    ask("sec", papers, list_)
    ask("finnhub", dates)
    ask("hackernews", news, [w for w in list_ if not w.get("opened")])
    x.update(day=str(today), at=now.strftime("%Y-%m-%dT%H:%M:%S"), missed=sorted(set(missed)))
    s.set("ipos", x)
    s.commit()
    say(f"Looked at {len(list_)} companies on their way to the stock market. " + (f"No answer from: {', '.join(x['missed'])}." if missed else "Every source answered."))
    return x


def _same(name, w):
    return bool(re.match(rf"{re.escape(w['sec'])}\b", name, re.I))         # by its legal name, because there's more than one Kraken


def trading(s, cfg, w, way, offer=None):
    """What the stock did since its first day, in our own prices. None if it doesn't trade yet."""
    sym, start = w.get("sym") or (way or {}).get("sym"), w.get("opened") or (way or {}).get("final")
    if not sym or not start:
        return None
    rows = s.rows("SELECT day, o, c FROM prices WHERE sym=? AND day>=? AND c IS NOT NULL AND src!='backup' ORDER BY day", (sym, start))
    if not rows:
        return None
    splits = s.rows("SELECT day, value FROM actions WHERE sym=? AND kind='split' AND day>?", (sym, rows[0][0]))

    def now(price, day):                                                 # an old price, counted in the shares of today
        for d, x in splits:
            price = price / x if price and d > day else price
        return round(price, 2) if price else None
    low = min(rows, key=lambda r: now(r[2], r[0]))
    first = rows[0][0]
    paid = now(w.get("offer") or offer, first)
    return dict(sym=sym, opened=first, first=now(rows[0][1], first), close=now(rows[0][2], first), low=now(low[2], low[0]), low_day=low[0], last=now(rows[-1][2], rows[-1][0]), last_day=rows[-1][0],
                days=len(rows), offer=paid, offer_from=paid and (dict(source=w["source"], url=w["url"]) if w.get("offer") else dict(source="Finnhub's calendar", url=None)), pick_from=str(cal.add_days(cal.as_date(first), cfg["universe"]["min_history"])))


def build(s, cfg, now):
    """What the app shows. Closest to its first day comes first."""
    x, c, today = s.get("ipos") or {}, cfg["ipos"], str(now.date())
    list_, dates = watch(s), x.get("dates")
    ahead = [d for d in dates or [] if d["day"] >= today and not SHELL.search(d["name"])]
    soon, opened = [], []
    for w in list_:
        way = (x.get("papers") or {}).get(w["key"])
        t = trading(s, cfg, w, way, (x.get("offers") or {}).get(w["key"]))
        if t:
            wait = (cal.as_date(t["opened"]) - cal.as_date(way["papers"]["day"])).days if way else None
            opened.append(dict(key=w["key"], name=w["name"], what=w["what"], papers=way and way["papers"], secret=way and way.get("secret"), wait=wait) | t)
            continue
        if w.get("opened"):                                              # it's open, but we don't have its prices
            continue
        day = next((d for d in sorted(ahead, key=lambda d: d["day"]) if _same(d["name"], w)), None)
        gone = way and way.get("gone") and way["gone"] >= max(way["papers"]["day"], (way.get("newer") or way["papers"])["day"])
        stage = "dated" if day else "papers" if way and not gone else "secret" if w.get("secret") and not gone else "none"
        soon.append({k: w.get(k) for k in ("key", "name", "what", "note", "day", "source", "url")} | dict(stage=stage, date=day, papers=way and dict(way["papers"], name=way["name"]), newer=way and way.get("newer"), gone=way["gone"] if gone else None, secret=w.get("secret"), by=w.get("by"),
                               headline=(x.get("news") or {}).get(w["key"]), asked=(x.get("asked") or {}).get(w["key"])))
    order = dict(dated=0, papers=1, secret=2, none=3)
    soon.sort(key=lambda r: (order[r["stage"]], r["date"]["day"] if r["date"] else ""))
    opened.sort(key=lambda r: r["opened"], reverse=True)
    big = [d for d in ahead if d["usd"] >= c["min_usd"] or any(_same(d["name"], w) for w in list_)]
    return dict(day=x.get("day"), missed=x.get("missed") or [], soon=soon, open=opened, dates=None if dates is None else sorted(big, key=lambda d: d["day"])[:12], dates_day=x.get("dates_day"), ahead=c["ahead_days"], new=c["new_days"])
