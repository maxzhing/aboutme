"""Famous companies on their way to the stock market: answers written by hand, no real data and no network."""
import json
import re
import tomllib
from datetime import date, datetime, timedelta

import numpy as np
import pytest

from engine import cal, cli, config, ipos, lab_new
from engine.sources import Down, Finnhub, HackerNews, SourceError
from engine.sources.sec import SECSearch
from engine.store import Store
from tests.test_sources import make

NOW = datetime(2026, 12, 24, 6, 20, tzinfo=cal.ET)
CHAT = dict(key="chat", name="Chat", what="An app", sec="Chat Holdings", secret="2026-06-08", note="It hopes for 2027.", day="2026-12-11", source="A newspaper", url="https://example.com/chat")
SHOP = dict(key="shop", name="Shop", what="A shop", sec="Shop")
OLD = dict(key="old", name="Old", what="Rockets", sec="Old Rockets", sym="OLD", opened="2026-11-19", offer=80.0, source="A newspaper", url="https://example.com/old")


class SEC:
    def __init__(self, ways=None, down=()):
        self.ways, self.down, self.asked = ways or {}, down, []

    def ready(self):
        return None

    def find(self, name, since, until):
        self.asked.append(name)
        if name in self.down:
            raise SourceError("500")
        return next((w["cik"] for n, w in self.ways.items() if n == name), None)

    def way(self, cik, until):
        w = next((w for w in self.ways.values() if w["cik"] == cik), None)
        if not w:
            raise SourceError("500")
        return w


class Calendar:
    def __init__(self, rows=(), gone=False):
        self.rows, self.gone = rows, gone

    def ready(self):
        return None

    def openings(self, since, until):
        if self.gone:
            raise Down("the free plan doesn't have it")
        yield from self.rows


class News:
    def ready(self):
        return None

    def headline(self, name, word, since, points):
        return dict(title=f"{name} plans its {word}", url="https://example.com/n", site="example.com", day="2026-12-11") if name == "Chat" else None


def way(cik, day="2026-12-01", **kw):
    return dict(cik=cik, name="Chat Holdings, Inc.", sym=None, exchange=None, papers=dict(day=day, url="https://www.sec.gov/a"), newer=None, secret="2026-06-08", gone=None, final=None) | kw


def date_row(name, day, price="21.00-24.00", usd=9e8, sym="CHAT", priced=False):
    return dict(name=name, day=day, sym=sym, exchange="NASDAQ", price=price, usd=usd, priced=priced)


@pytest.fixture
def store(home):
    s = Store()
    s.set("ipos_watch", [SHOP, CHAT, OLD])
    return s


def see(s, cfg, now=NOW, sec=None, dates=None, **kw):
    ipos.look(s, cfg, now, lambda x: None, dict(sec=sec or SEC(), finnhub=dates or Calendar(), hackernews=News()), **kw)
    b = ipos.build(s, cfg, now)
    return b, {r["key"]: r for r in b["soon"] + b["open"]}


def prices(s, sym, rows):
    s.put("prices", [dict(sym=sym, day=d, o=o, h=max(o, c), l=min(o, c), c=c, v=1e6, vw=c, src="test") for d, o, c in rows])
    s.commit()


def test_the_real_list_is_in_order():
    with open(config.ROOT / "ipos.toml", "rb") as f:
        rows = tomllib.load(f)["company"]
    today = str(date.today() + timedelta(1))
    assert len({w["key"] for w in rows}) == len(rows) and {"openai", "stripe", "databricks"} <= {w["key"] for w in rows}
    for w in rows:
        assert w["name"] and w["what"] and w["sec"], w
        assert not set(w) - {"key", "name", "what", "sec", "search", "secret", "by", "note", "day", "source", "url", "sym", "opened", "offer"}, w
        assert ("sym" in w) == ("opened" in w), w
        for k in ("secret", "opened"):
            assert k not in w or str(date.fromisoformat(w[k])) <= today, w
        if {"note", "offer", "by"} & set(w):                             # nothing that a person read stands there without its source
            assert w["source"] and w["url"].startswith("https://"), w
        if "note" in w:
            assert re.fullmatch(r"\d{4}-\d\d(-\d\d)?", w["day"]) and w["day"] <= today, w


def test_a_company_goes_from_step_to_step(cfg, store):
    b, r = see(store, cfg)
    assert [x["key"] for x in b["soon"]] == ["chat", "shop"] and r["chat"]["stage"] == "secret" and r["shop"]["stage"] == "none" and b["dates"] == []
    assert r["chat"]["headline"]["title"] == "Chat plans its IPO" and r["shop"]["headline"] is None and r["shop"]["asked"] == "2026-12-24"
    ways = {"Chat Holdings": way(7)}
    b, r = see(store, cfg, NOW + timedelta(1), SEC(ways))
    assert r["chat"]["stage"] == "papers" and r["chat"]["papers"]["day"] == "2026-12-01"
    rows = [date_row("Chat Holdings, Inc.", "2026-12-30", usd=1e8), date_row("Chatter Corp", "2026-12-29"), date_row("Some Acquisition Corp. II", "2026-12-29"), date_row("Tiny Corp", "2026-12-29", usd=1e7), date_row("Past Corp", "2026-12-21")]
    b, r = see(store, cfg, NOW + timedelta(2), SEC(ways), Calendar(rows))
    assert r["chat"]["stage"] == "dated" and r["chat"]["date"]["day"] == "2026-12-30"
    assert [d["name"] for d in b["dates"]] == ["Chatter Corp", "Chat Holdings, Inc."]               # no shells, no small ones, nothing that is over
    ways["Chat Holdings"] = way(7, sym="CHAT", final="2026-12-30")                                  # it trades, and nobody typed anything into ipos.toml
    rows = [date_row("Chat Holdings, Inc.", "2026-12-30", "25.00", priced=True)]
    prices(store, "CHAT", [("2026-12-29", 3, 3), ("2026-12-30", 40, 38.5), ("2026-12-31", 36, 35)])  # the day before belongs to another company
    b, r = see(store, cfg, datetime(2027, 1, 1, 6, 20, tzinfo=cal.ET), SEC(ways), Calendar(rows))
    c = r["chat"]
    assert [x["key"] for x in b["open"]] == ["chat"] and [x["key"] for x in b["soon"]] == ["shop"]
    assert (c["opened"], c["first"], c["close"], c["low"], c["last"], c["days"], c["wait"]) == ("2026-12-30", 40, 38.5, 35, 35, 2, 29)
    assert c["offer"] == 25 and c["offer_from"] == dict(source="Finnhub's calendar", url=None)      # and not the newspaper of its note
    see(store, cfg, datetime(2027, 1, 20, 6, 20, tzinfo=cal.ET), SEC(ways))
    assert ipos.build(store, cfg, NOW)["open"][0]["offer"] == 25                                    # the calendar has forgotten it by now


def test_one_that_opened_and_a_split(cfg, store):
    prices(store, "OLD", [("2026-11-18", 5, 5), ("2026-11-19", 110, 100), ("2026-11-20", 90, 80), ("2026-12-23", 60, 60)])
    store.put("actions", [dict(sym="OLD", day="2026-12-01", kind="split", value=2.0)])
    store.commit()
    _, r = see(store, cfg, sec=SEC({"Old Rockets": way(9, "2026-10-26", final="2026-11-19")}))
    o = r["old"]
    assert (o["offer"], o["first"], o["close"], o["low"], o["low_day"], o["last"], o["wait"]) == (40, 55, 50, 40, "2026-11-20", 60, 24)       # all in the shares of today
    assert o["offer_from"]["source"] == "A newspaper" and o["pick_from"] == str(cal.add_days(date(2026, 11, 19), cfg["universe"]["min_history"]))


def test_what_cant_be_looked_up_stays_as_it_was(cfg, store):
    b, r = see(store, cfg, sec=SEC(down=["Shop", "Chat Holdings", "Old Rockets"]), dates=Calendar(gone=True))
    assert b["missed"] == ["finnhub", "sec"] and b["dates"] is None and r["shop"]["asked"] is None                       # "couldn't look" isn't "nothing there"
    see(store, cfg, NOW + timedelta(1), SEC({"Chat Holdings": way(7)}), Calendar([date_row("Big Corp", "2027-01-08")]))
    b, r = see(store, cfg, NOW + timedelta(2), SEC(down=["Shop", "Chat Holdings"]), Calendar(gone=True))
    assert r["chat"]["stage"] == "papers" and b["dates"][0]["name"] == "Big Corp" and b["dates_day"] == "2026-12-25" and b["day"] == "2026-12-26" and "finnhub" in b["missed"]


def test_once_a_morning_and_visits_only_help_out(cfg, store):
    q = SEC()
    see(store, cfg, sec=q)
    n = len(q.asked)
    see(store, cfg, NOW + timedelta(hours=9), sec=q)
    see(store, cfg, NOW + timedelta(3), sec=q, days=4)
    assert n == 3 and len(q.asked) == n
    see(store, cfg, NOW + timedelta(4), sec=q, days=4)
    assert len(q.asked) == 2 * n


def test_it_never_stops_a_run_and_never_decides(cfg, store, monkeypatch):
    monkeypatch.setattr(ipos, "look", lambda *a, **k: 1 / 0)
    said = []
    cli.watch(store, cfg, NOW, said.append)
    assert "ZeroDivisionError" in said[0]
    for f in ("rider", "short", "analysts", "score", "picks", "skeptic", "core", "market", "run", "learn", "brakes", "daytime", "answers"):
        p = config.ROOT / "engine" / f"{f}.py"
        assert not p.exists() or "ipos" not in p.read_text(), f


def test_the_sec_list_of_papers(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    rows = [("S-1", "2024-09-30"), ("RW", "2025-10-03"), ("DRS", "2025-12-22"), ("S-1", "2026-04-17"), ("S-1/A", "2026-05-04"), ("S-1/A", "2026-05-11"), ("424B4", "2026-05-14"), ("S-1", "2026-11-02"), ("424B4", "2026-11-09")]
    def answer(n):
        r = rows[:n][::-1]
        return dict(name="Chip Systems Inc.", tickers=["CHIP"], exchanges=["Nasdaq"], filings=dict(recent=dict(form=[f for f, _ in r], filingDate=[d for _, d in r], accessionNumber=[f"0001-26-{rows.index(x)}" for x in r], primaryDocument=[f"{rows.index(x)}.htm" for x in r])))
    def at(n, until="2026-12-24"):
        return make(SECSearch, cfg, {"CIK0000000042.json": answer(n)})[0].way(42, until)
    assert at(2)["gone"] == "2025-10-03" and at(3)["papers"]["day"] == "2024-09-30"                 # it took the first try back
    x = at(6)
    assert (x["papers"]["day"], x["newer"]["day"], x["secret"], x["gone"], x["final"]) == ("2026-04-17", "2026-05-11", "2025-12-22", None, None)
    assert x["newer"]["url"] == "https://www.sec.gov/Archives/edgar/data/42/0001265/5.htm"
    assert at(9) == at(7) and at(9)["final"] == "2026-05-14" and at(9)["papers"]["day"] == "2026-04-17"        # selling more shares later isn't a new opening
    b = [dict(key="Payward Watch LLC  (CIK 0000000001)"), dict(key="Revolution Bank  (RVB)  (CIK 0000000002)"), dict(key="Revolut Group Holdings Ltd  (CIK 0000000003)")]
    s, web = make(SECSearch, cfg, {"search-index": dict(aggregations=dict(entity_filter=dict(buckets=b)))})
    assert s.find("Revolut", "2025-01-01", "2026-12-24") == 3 and s.find("Discord", "2025-01-01", "2026-12-24") is None
    assert web.calls[0].url.params["entityName"] == "Revolut" and web.calls[0].url.params["forms"] == "S-1,S-1/A,F-1,F-1/A"


def test_the_calendar_and_the_headlines(cfg, home, monkeypatch):
    monkeypatch.setenv("FINNHUB_API_KEY", "k")
    rows = [dict(date="2026-12-30", exchange="NASDAQ Global", name="Chat Holdings, Inc.", numberOfShares=4e7, price="21.00-24.00", status="expected", symbol="CHAT", totalSharesValue=9e8),
            dict(date="2026-12-22", exchange="", name="Done Corp", price="20.00", status="priced", symbol="DONE", totalSharesValue=None), dict(date="2026-12-22", name="Gone Corp", price="", status="withdrawn", symbol="")]
    got = list(make(Finnhub, cfg, {"calendar/ipo": dict(ipoCalendar=rows)})[0].openings("2026-12-17", "2027-02-22"))
    assert got == [dict(name="Chat Holdings, Inc.", day="2026-12-30", sym="CHAT", exchange="NASDAQ Global", price="21.00-24.00", usd=9e8, priced=False), dict(name="Done Corp", day="2026-12-22", sym="DONE", exchange=None, price="20.00", usd=0.0, priced=True)]
    assert list(make(Finnhub, cfg, {"calendar/ipo": dict(ipoCalendar=None)})[0].openings("2026-12-17", "2027-02-22")) == []
    hit = lambda title, url="https://www.example.com/a", at="2026-12-11T21:04:05Z": dict(title=title, url=url, created_at=at)
    for hits, want in (([hit("Chatter IPO"), hit("Chat is great"), hit("Chat IPO", None), hit("Chat IPO", "http://example.com"), hit("A look at the Chat IPO")], "A look at the Chat IPO"), ([], None)):
        s, web = make(HackerNews, cfg, {"search_by_date": dict(hits=hits)})
        got = s.headline("Chat", "IPO", date(2026, 9, 25), 10)
        assert (got and got["title"]) == want and (not got or (got["site"], got["day"]) == ("example.com", "2026-12-11"))
        assert "points>=10" in web.calls[0].url.params["numericFilters"]


def test_the_page_only_says_about_waiting_what_passed_the_rule(store):
    x = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["new_stocks"]
    says = {n: lab_new.verdict(n, {y: dict(n=v["n"], cheaper=v["cheaper"] / v["n"], middle=v["middle"]) for y, v in x["waits"][k].items() if y != "others"}) for n, k in (("the first day", "0"), ("1 month", "1"), ("3 months", "3"), ("6 months", "6"))}
    assert says == {"the first day": "no clear answer", "1 month": "no clear answer", "3 months": "it paid to wait", "6 months": "it paid to wait"}
    days = np.array([str(d) for d in cal.range_days(date(2026, 11, 2), date(2026, 11, 13))])            # a split, a dividend, an older owner, and a company that is gone
    prices(store, "NEW", [(days[0], 3, 3), (days[3], 100, 80), (days[4], 80, 84), (days[5], 42, 42), (days[6], 40, 41)])
    store.put("actions", [dict(sym="NEW", day=days[5], kind="split", value=2.0), dict(sym="NEW", day=days[6], kind="dividend", value=1.0)])
    store.db.execute("UPDATE prices SET src='massive'")
    o, c = lab_new.growth(store, "NEW", days, days[3])
    assert np.isnan(c[:3]).all() and np.allclose(c[3:] / c[3], [1, 1.05, 1.05, 42 / 40, 42 / 40, 42 / 40, 42 / 40], atol=1e-3) and np.isclose(c[3] / o[3], .8)
