"""The smaller free sources. Each class is one adapter."""
import csv
import io
import re
import tempfile
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote, urlsplit
from xml.etree import ElementTree

from .. import cal, config
from .base import Down, NotYet, Row, Source, SourceError, cache_name


def _utc(ts):
    return datetime.fromtimestamp(ts, timezone.utc).astimezone(cal.ET).strftime("%Y-%m-%dT%H:%M:%S")


def _et(iso):
    return datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(cal.ET).strftime("%Y-%m-%dT%H:%M:%S")


class Finnhub(Source):
    name, label, key = "finnhub", "Finnhub", "FINNHUB_API_KEY"
    used_for = "Company news, earnings dates and prices during the day"
    api = "https://finnhub.io/api/v1"

    def headers(self):
        return {"X-Finnhub-Token": config.secret(self.key) or ""}

    def news(self, sym, since, until):
        for r in self.get(f"{self.api}/company-news", {"symbol": sym, "from": str(since), "to": str(until)}):
            if r.get("headline") and r.get("datetime"):
                yield dict(id=f"fh-{r['id']}-{sym}", sym=sym, public_at=_utc(r["datetime"]), source=r.get("source") or "Finnhub", title=r["headline"], body=r.get("summary") or "")

    def quote(self, sym):
        """The last trade, the minute it happened, and the close `before` it. None if there is no price."""
        x = self.get(f"{self.api}/quote", {"symbol": sym})
        if not x.get("c") or not x.get("pc") or not x.get("t"):
            return None
        return dict(price=x["c"], before=x["pc"], at=datetime.fromtimestamp(x["t"], timezone.utc).astimezone(cal.ET))

    def openings(self, since, until):
        """Companies with a date for their first day on the stock market."""
        for r in self.get(f"{self.api}/calendar/ipo", {"from": str(since), "to": str(until)}).get("ipoCalendar") or []:
            if r.get("status") in ("expected", "priced") and r.get("name") and r.get("date"):
                yield dict(name=r["name"], day=r["date"], sym=r.get("symbol") or None, exchange=r.get("exchange") or None, price=str(r.get("price") or "") or None, usd=float(r.get("totalSharesValue") or 0), priced=r["status"] == "priced")

    def fetch(self, since, until=None):
        """The earnings calendar, past and next 30 days."""
        today = cal.now().date()
        x = self.get(f"{self.api}/calendar/earnings", {"from": str(since), "to": str(until or today + timedelta(30))})
        for r in x.get("earningsCalendar") or []:
            yield Row("earnings", r["symbol"], dict(eps=r.get("epsActual"), estimate=r.get("epsEstimate")), r["date"], str(today) if r["date"] > str(today) else r["date"])


class GDELT(Source):
    name, label = "gdelt", "GDELT"
    used_for = "Extra news coverage and volume"
    api = "https://api.gdeltproject.org/api/v2/doc/doc"

    def news(self, sym, name, since):
        x = self.get(self.api, {"query": f'"{name}" sourcelang:english sourcecountry:US', "mode": "artlist", "format": "json", "maxrecords": 50, "sort": "datedesc",
                                "startdatetime": str(since).replace("-", "") + "000000"})
        for r in x.get("articles") or []:
            d = datetime.strptime(r["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).astimezone(cal.ET)
            yield dict(id=f"gd-{cache_name(r['url'], sym)}", sym=sym, public_at=d.strftime("%Y-%m-%dT%H:%M:%S"), source=r.get("domain") or "GDELT", title=r["title"], body="")

    def volume(self, phrase, start, end):
        """Share of all news that mentions a phrase, averaged over a period."""
        x = self.get(self.api, {"query": f'"{phrase}"', "mode": "timelinevol", "format": "json", "startdatetime": str(start).replace("-", "") + "000000",
                                "enddatetime": str(end).replace("-", "") + "000000"})
        pts = [p["value"] for t in x.get("timeline") or [] for p in t["data"]]
        return sum(pts) / len(pts) if pts else 0.0

    def fetch(self, since):
        return iter(())


class FRED(Source):
    name, label, key = "fred", "FRED", "FRED_API_KEY"
    used_for = "Interest rates, bond spread and VIX"
    want = {"BAMLH0A0HYM2": "HY", "VIXCLS": "VIX", "DGS10": "TEN_YEAR"}

    def ready(self):
        return super().ready() if self.cfg["sources"]["fred_on"] else "Off, because its terms don't allow programs like this one"

    def fetch(self, since):
        for code, name in self.want.items():
            x = self.get("https://api.stlouisfed.org/fred/series/observations", {"series_id": code, "observation_start": str(since), "file_type": "json", "api_key": config.secret(self.key)})
            for r in x["observations"]:
                if r["value"] != ".":
                    yield Row("series", name, dict(value=float(r["value"])), r["date"], str(cal.next_day(r["date"])))      # FRED posts a day's value the next morning


class FINRA(Source):
    name, label = "finra", "FINRA short interest"
    used_for = "Shares sold short, twice a month"

    def ready(self):
        return super().ready() if self.cfg["sources"]["finra_on"] else "Off, because its terms don't allow programs like this one"

    def dates(self, since, until):
        """Settlement days: the 15th and the last day of each month, or the trading day before."""
        d, out = cal.as_date(since).replace(day=1), []
        while d <= cal.as_date(until):
            nxt = (d + timedelta(32)).replace(day=1)
            for x in (d.replace(day=15), nxt - timedelta(1)):
                out.append(x if cal.is_open(x) else cal.prev_day(x))
            d = nxt
        return out

    def fetch(self, since, until=None):
        until = until or cal.now().date()
        for d in self.dates(since, until):
            out_on = cal.add_days(d, 9)                         # published on the 7th business day after settlement, counted here with a margin
            if d < cal.as_date(since) or out_on > cal.as_date(until):
                continue
            try:                                                # a missing file is skipped. No answer at all is passed on, so the app shows it
                raw = self.get(f"https://cdn.finra.org/equity/otcmarket/biweekly/shrt{d:%Y%m%d}.csv", cache=f"short-{d}", raw=True).decode("utf-8", "replace")
            except Down:
                raise
            except SourceError:
                continue
            for r in csv.DictReader(io.StringIO(raw), delimiter="|"):
                sym, n = r.get("symbolCode"), r.get("currentShortPositionQuantity")
                if sym and n:
                    yield Row("short", sym, dict(shares=float(n)), str(d), str(out_on))


class Table(Source):
    """An open table on Hugging Face. ZipLime collects official filings there and adds the new ones every night."""
    hub = "https://huggingface.co/"

    def rows(self, path, sql):
        """The answer to one SQL question about one file. {f} stands for the file."""
        import duckdb
        with tempfile.NamedTemporaryFile(suffix=".parquet") as f:
            f.write(self.get(f"{self.hub}datasets/ZipLime/{path}", raw=True))
            f.flush()
            try:
                return duckdb.connect().execute(sql.format(f=f"'{f.name}'")).fetchall()
            except duckdb.Error as e:
                raise SourceError(f"{self.label} sent a table that can't be read ({type(e).__name__})")


class Congress(Table):
    name, label = "congress", "Trades of Congress members"
    used_for = "What they bought, about 4 weeks after they did"
    bought = "source_form = 'ptr' AND transaction_type = 'purchase' AND asset_category = 'stock' AND ticker IS NOT NULL AND filing_date >= transaction_date AND superseded_by IS NULL"

    def fetch(self, since):
        for house in ("house", "senate"):
            for sym, who, day in self.rows(f"congress-trading/resolve/main/data/trades/trades-{house}.parquet",
                                           f"SELECT DISTINCT ticker, coalesce(bioguide_id, member_name), filing_date::VARCHAR FROM {{f}} WHERE {self.bought} AND filing_date >= '{since}' ORDER BY ALL"):
                yield Row("person", sym, dict(kind=self.name, person=who, place=None), day, day)


class Investors(Table):
    name, label = "investors", "Famous investors' reports"
    used_for = "The 10 biggest stocks of 28 of them, public about 45 days after each quarter"
    places = 10
    books = "institutional-portfolio-13f"

    def fetch(self, since):
        for year in range(cal.as_date(since).year, cal.now().year + 1):
            try:
                files = self.get(f"{self.hub}api/datasets/ZipLime/{self.books}/tree/main/data/managers/knowledge_year={year}")
            except Down:
                raise
            except SourceError:                                 # nobody has filed in the new year yet
                continue
            for f in files:
                if f["path"].endswith(".parquet"):
                    for sym, who, moment, place in self.rows(f"{self.books}/resolve/main/{f['path']}", f"""
                            SELECT unnest(names), manager, moment, place FROM (SELECT manager, epoch(knowledge_date) AS moment, list(DISTINCT ticker) AS names, row_number() OVER (PARTITION BY manager, moment ORDER BY min(rank)) AS place
                            FROM {{f}} WHERE status NOT IN ('EXITED', 'SNAPSHOT') AND NOT is_etf AND ticker IS NOT NULL GROUP BY manager, moment, cusip) WHERE place <= {self.places} ORDER BY ALL"""):
                        at = _utc(moment)
                        if at >= str(since):
                            yield Row("person", sym, dict(kind=self.name, person=who, place=place), at[:10], at)


class Bluesky(Source):
    name, label = "bluesky", "Bluesky"
    used_for = "Posts about a stock"

    def posts(self, sym):
        x = self.get("https://api.bsky.app/xrpc/app.bsky.feed.searchPosts", {"q": f"${sym}", "sort": "latest", "limit": 100, "lang": "en"})
        for p in x.get("posts") or []:
            yield dict(id=p["uri"], author=p["author"]["did"], text=p["record"].get("text", ""), at=_et(p["indexedAt"]))

    def count(self, phrase, start, end, also=""):
        """How many posts used a phrase, from 3 days out of every 30, because the search stops counting at 10,000."""
        day, n = cal.as_date(start), 0
        while day + timedelta(3) <= cal.as_date(end):
            x = self.get("https://api.bsky.app/xrpc/app.bsky.feed.searchPosts", {"q": f'"{phrase}"' + (f' "{also}"' if also else ""), "since": f"{day}T00:00:00Z", "until": f"{day + timedelta(3)}T00:00:00Z", "limit": 1})
            if int(x["hitsTotal"]) >= 10000:
                raise SourceError(f"Bluesky has too many posts about {phrase} to count")
            n += int(x["hitsTotal"])
            day += timedelta(30)
        return n

    def fetch(self, since):
        return iter(())


class Stocktwits(Source):
    name, label = "stocktwits", "Stocktwits"
    used_for = "Posts with bull or bear labels"

    def ready(self):
        return None if self.cfg["sources"]["stocktwits_on"] else "Off, because it often blocks scripts"

    def posts(self, sym):
        x = self.get(f"https://api.stocktwits.com/api/2/streams/symbol/{quote(sym)}.json")
        for m in x.get("messages") or []:
            label = ((m.get("entities") or {}).get("sentiment") or {}).get("basic")
            yield dict(id=f"st-{m['id']}", author=str(m["user"]["id"]), text=m["body"], at=_et(m["created_at"]), label={"Bullish": 1, "Bearish": -1}.get(label))

    def fetch(self, since):
        return iter(())


class Wikipedia(Source):
    name, label = "wikipedia", "Wikipedia page views"
    used_for = "Boom radar: how many people look a theme up"

    def views(self, title, start, end):
        a, b = str(start).replace("-", ""), str(end).replace("-", "")
        x = self.get(f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/{quote(title.replace(' ', '_'), safe='')}/monthly/{a}00/{b}00")
        return [(i["timestamp"][:6], i["views"]) for i in x["items"]]

    def fetch(self, since):
        return iter(())


class HackerNews(Source):
    name, label = "hackernews", "Hacker News"
    used_for = "Boom radar: developer talk"

    def count(self, phrase, start, end, also=""):
        a, b = (int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp()) for d in map(cal.as_date, (start, end)))
        return self.get("https://hn.algolia.com/api/v1/search_by_date", {"query": f'"{phrase}"' + (f' "{also}"' if also else ""), "tags": "story", "hitsPerPage": 0, "numericFilters": f"created_at_i>{a},created_at_i<{b}"})["nbHits"]

    def headline(self, name, word, since, points):
        """The newest title with both words in it that enough people voted for."""
        a = int(datetime(since.year, since.month, since.day, tzinfo=timezone.utc).timestamp())
        x = self.get("https://hn.algolia.com/api/v1/search_by_date", {"query": f'"{name}" {word}', "restrictSearchableAttributes": "title", "tags": "story", "hitsPerPage": 20, "numericFilters": f"points>={points},created_at_i>{a}"})
        for h in x["hits"]:
            u = urlsplit(h.get("url") or "")
            if u.scheme == "https" and u.hostname and all(re.search(rf"\b{re.escape(w)}\b", h["title"], re.I) for w in (name, word)):
                return dict(title=h["title"][:160], url=h["url"], site=u.hostname.removeprefix("www."), day=_et(h["created_at"])[:10])
        return None

    def fetch(self, since):
        return iter(())


class ArXiv(Source):
    name, label = "arxiv", "arXiv"
    used_for = "Boom radar: research papers"

    def count(self, phrase, start, end, also=""):
        a, b = str(start).replace("-", ""), str(end).replace("-", "")
        raw = self.get("https://export.arxiv.org/api/query", {"search_query": f'abs:"{phrase}"' + (f' AND abs:"{also}"' if also else "") + f' AND submittedDate:[{a}0000 TO {b}0000]', "max_results": 1}, raw=True)
        n = ElementTree.fromstring(raw).findtext("{http://a9.com/-/spec/opensearch/1.1/}totalResults")
        return int(n or 0)

    def fetch(self, since):
        return iter(())


class USAspending(Source):
    name, label = "usaspending", "USAspending"
    used_for = "Boom radar: government contracts"

    def dollars(self, phrases, start, end):
        x = self.get("https://api.usaspending.gov/api/v2/search/spending_over_time/", method="POST", body={
            "group": "fiscal_year", "filters": {"keywords": list(phrases), "award_type_codes": ["A", "B", "C", "D"], "time_period": [{"start_date": str(start), "end_date": str(end)}]}})
        return sum(r.get("aggregated_amount") or 0 for r in x["results"])

    def fetch(self, since):
        return iter(())


class X(Source):
    """Tweets. Paid, so it is off until x_monthly_usd is above 0, and every post read is counted before it is paid for."""
    name, label, key = "x", "X (tweets)", "X_BEARER_TOKEN"
    used_for = "Posts from people who matter, and crowd chatter"

    def __init__(self, cfg, store=None, **kw):
        super().__init__(cfg, **kw)
        self.store = store

    def headers(self):
        return {"Authorization": f"Bearer {config.secret(self.key)}"}

    def ready(self):
        return "Off. It costs money, and x_monthly_usd is 0" if self.cfg["paid"]["x_monthly_usd"] <= 0 else super().ready()

    def left(self, month=None):
        """Posts that can still be read this month."""
        month = month or cal.now().strftime("%Y-%m")
        cap = int(self.cfg["paid"]["x_monthly_usd"] / self.cfg["paid"]["x_post_usd"] + 1e-9)
        used = self.store.rows("SELECT COALESCE(SUM(posts),0) FROM spending WHERE month=? AND what='x'", (month,))[0][0]
        return max(0, cap - used)

    def posts(self, query, want, month=None):
        """At most `want` posts, and never one over the cap. The money is written down first and corrected after."""
        month = month or cal.now().strftime("%Y-%m")
        n = min(want, self.left(month), 100)
        if self.ready() or n < 10:                         # X never sends fewer than 10, so under 10 left means stop
            return []
        cur = self.store.db.execute("INSERT INTO spending(month, at, what, posts, usd) VALUES(?,?,'x',?,?)", (month, cal.now().isoformat(), n, n * self.cfg["paid"]["x_post_usd"]))
        self.store.commit()
        x = self.get("https://api.x.com/2/tweets/search/recent", {"query": query, "max_results": n, "tweet.fields": "created_at,author_id"}, tries=1)
        data = (x.get("data") or [])[:n]
        self.store.db.execute("UPDATE spending SET posts=?, usd=? WHERE id=?", (len(data), len(data) * self.cfg["paid"]["x_post_usd"], cur.lastrowid))
        self.store.commit()
        return [dict(id=f"x-{p['id']}", author=p["author_id"], text=p["text"], at=_et(p["created_at"])) for p in data]

    def fetch(self, since):
        return iter(())


__all__ = ["ArXiv", "Bluesky", "FINRA", "FRED", "Finnhub", "GDELT", "HackerNews", "NotYet", "Stocktwits", "USAspending", "Wikipedia", "X", "date"]
