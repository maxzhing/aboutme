"""Massive (formerly Polygon): prices for every US stock, one call per day. Free plan: 5 calls a minute, 2 years back."""
from .. import cal, config
from .base import NotYet, Row, Source, cache_name

API = "https://api.massive.com"


class Massive(Source):
    name, label, key = "massive", "Massive", "MASSIVE_API_KEY"
    used_for = "Prices for every US stock"

    def headers(self):
        return {"Authorization": f"Bearer {config.secret(self.key)}"}

    def refused(self, r):
        if r.status_code == 403:
            return NotYet("Massive hasn't unlocked that day yet, or the free plan doesn't include it")
        return super().refused(r)

    def day(self, d):
        """All stocks on one day. Kept on disk for good, because it also holds companies that will fail later."""
        d = str(d)
        x = self.get(f"{API}/v2/aggs/grouped/locale/us/market/stocks/{d}", {"adjusted": "false"}, cache=f"day-{d}")
        rows = []
        for r in x.get("results") or []:
            if all(r.get(k) for k in ("T", "o", "h", "l", "c", "v")):
                rows.append(Row("price", r["T"], dict(o=r["o"], h=r["h"], l=r["l"], c=r["c"], v=r["v"], vw=r.get("vw"), src="massive"), d, d))
        if not rows:
            path = config.data_dir("cache", self.name) / f"day-{d}.gz"
            path.unlink(missing_ok=True)                  # an empty day is an early answer and not a real one
            raise NotYet(f"Massive has no prices for {d} yet")
        return rows

    def fetch(self, since, until=None, have=()):
        for d in reversed(cal.range_days(since, until or cal.last_unlocked(cal.now()))):
            if str(d) not in have:
                yield from self.day(d)

    def pages(self, path, params, cache=None):
        url, n = f"{API}{path}", 0
        while url:
            x = self.get(url, params if n == 0 else None, cache=f"{cache}-{n}" if cache else None)
            yield from x.get("results") or []
            url, n = x.get("next_url"), n + 1

    def companies(self, week):
        """Common stocks only. This is what leaves out funds, warrants, units and SPAC shells. Refreshed weekly."""
        for active in ("true", "false"):
            for r in self.pages("/v3/reference/tickers", {"market": "stocks", "type": "CS", "active": active, "limit": 1000}, f"tickers-{active}-{week}"):
                yield Row("company", r["ticker"], dict(name=r.get("name"), type="CS", cik=int(r["cik"]) if r.get("cik") else None,
                                                       gone=(r.get("delisted_utc") or "")[:10] or None), week, week)

    def actions(self, since, until):
        for r in self.pages("/v3/reference/splits", {"execution_date.gte": str(since), "execution_date.lte": str(until), "limit": 1000}):
            if r.get("split_from") and r.get("split_to"):
                yield Row("action", r["ticker"], dict(kind="split", value=r["split_to"] / r["split_from"], src="massive"), r["execution_date"], r["execution_date"])
        paid = {}
        for r in self.pages("/v3/reference/dividends", {"ex_dividend_date.gte": str(since), "ex_dividend_date.lte": str(until), "limit": 1000}):
            if r.get("cash_amount") and r.get("currency", "USD") == "USD":
                paid.setdefault((r["ticker"], r["ex_dividend_date"]), set()).add(r["cash_amount"])
        for (sym, day), usd in paid.items():                       # a normal and a special dividend can fall on the same day
            yield Row("action", sym, dict(kind="dividend", value=sum(usd), src="massive"), day, day)


__all__ = ["Massive", "cache_name"]
