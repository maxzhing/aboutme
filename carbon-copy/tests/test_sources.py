"""Every source against a small answer written by hand in the shape of the real one. No real data and no network."""
import gzip
import io
import json
import zipfile
from datetime import date, datetime

import httpx
import numpy as np
import pytest

from engine import cal, load
from engine.gather import Gather, summarize
from engine.sources import FINRA, FRED, GDELT, SEC, ArXiv, Bluesky, Congress, Down, Finnhub, HackerNews, Investors, Massive, NotYet, SourceError, USAspending, Wikipedia, X, save
from engine.sources.sec import SECSearch
from engine.store import Store

NOW = datetime(2026, 12, 5, 8, 0, tzinfo=cal.ET)


class Web:
    """Pretends to be the internet and writes down every call."""

    def __init__(self, answers):
        self.answers, self.calls = answers, []

    def __call__(self, q):
        self.calls.append(q)
        for part, a in self.answers.items():
            if part in str(q.url):
                a = a(q) if callable(a) else a
                if isinstance(a, int):
                    return httpx.Response(a)
                return httpx.Response(200, content=a) if isinstance(a, bytes) else httpx.Response(200, json=a)
        return httpx.Response(404)


def make(cls, cfg, answers, **kw):
    web = Web(answers)
    s = cls(cfg, client=httpx.Client(transport=httpx.MockTransport(web)), sleep=lambda x: None, **kw)
    return s, web


def test_massive_reads_a_day_once_and_keeps_it(cfg, home, monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "k-123")
    day = {"results": [{"T": "EXMP", "o": 10, "h": 11, "l": 9, "c": 10.5, "v": 1000, "vw": 10.2}, {"T": "HALF", "o": 1, "h": 1, "l": 1, "c": None, "v": 5}]}
    s, web = make(Massive, cfg, {"2026-12-03": day, "2026-12-04": 403, "2026-12-02": {"results": []}})
    rows = s.day("2026-12-03")
    assert [(r.key, r.value["c"], r.value["vw"]) for r in rows] == [("EXMP", 10.5, 10.2)]
    s.day("2026-12-03")
    assert len(web.calls) == 1 and web.calls[0].headers["authorization"] == "Bearer k-123" and "k-123" not in str(web.calls[0].url)
    for d in ("2026-12-04", "2026-12-02"):                    # not unlocked yet, and an empty early answer
        with pytest.raises(NotYet):
            s.day(d)
    assert not list((home / "data/cache/massive").glob("*2026-12-02*"))


def test_a_source_that_fails_never_shows_its_key(cfg, home, monkeypatch):
    monkeypatch.setenv("FRED_API_KEY", "fred-secret")
    s, _ = make(FRED, cfg, {"observations": 400})
    with pytest.raises(SourceError) as e:
        list(s.fetch(date(2026, 11, 1)))
    assert "fred-secret" not in str(e.value)


def test_a_dead_source_is_given_up_quickly(cfg, home):
    s, web = make(FINRA, cfg, {"shrt": 503})
    with pytest.raises(Down):
        list(s.fetch(date(2026, 9, 1), date(2026, 12, 5)))
    with pytest.raises(Down):
        s.get("https://cdn.finra.org/shrt")
    n = len(web.calls)
    with pytest.raises(Down):
        s.get("https://cdn.finra.org/shrt")
    assert len(web.calls) == n


def test_short_counts_become_public_after_they_are_published(cfg, home):
    s, _ = make(FINRA, cfg, {"shrt20261113": b"symbolCode|currentShortPositionQuantity\nEXMP|1500\n"})
    rows = list(s.fetch(date(2026, 11, 1), date(2026, 12, 5)))
    assert [(r.key, r.value["shares"], r.about_date) for r in rows] == [("EXMP", 1500.0, "2026-11-13")] and rows[0].public_at >= "2026-11-24"


def test_news_times_are_new_york_times(cfg, home, monkeypatch):
    monkeypatch.setenv("FINNHUB_API_KEY", "k")
    s, _ = make(Finnhub, cfg, {"company-news": [{"id": 1, "headline": "Example wins", "datetime": 1764943200, "source": "Reuters", "summary": "x"}]})
    assert list(s.news("EXMP", "2025-12-01", "2025-12-06"))[0]["public_at"] == "2025-12-05T09:00:00"
    s, _ = make(GDELT, cfg, {"gdelt": {"articles": [{"url": "https://a.com/1", "title": "T", "seendate": "20260704T120000Z", "domain": "a.com"}]}})
    assert list(s.news("EXMP", "Example", "2026-07-01"))[0]["public_at"] == "2026-07-04T08:00:00"


def test_economy_numbers_count_from_the_next_morning(cfg, home, monkeypatch):
    monkeypatch.setenv("FRED_API_KEY", "k")
    s, _ = make(FRED, cfg, {"observations": {"observations": [{"date": "2026-12-04", "value": "3.1"}, {"date": "2026-12-03", "value": "."}]}})
    rows = list(s.fetch(date(2026, 12, 1)))
    assert len(rows) == 3 and all(r.public_at == "2026-12-07" for r in rows)


def test_radar_sources(cfg, home):
    a, b = date(2025, 12, 5), date(2026, 12, 5)
    assert make(HackerNews, cfg, {"algolia": {"nbHits": 12}})[0].count("quantum", a, b) == 12
    feed = b'<feed xmlns="http://www.w3.org/2005/Atom" xmlns:o="http://a9.com/-/spec/opensearch/1.1/"><o:totalResults>7</o:totalResults></feed>'
    assert make(ArXiv, cfg, {"arxiv": feed})[0].count("quantum", a, b) == 7
    assert make(USAspending, cfg, {"usaspending": {"results": [{"aggregated_amount": 5.0}, {"aggregated_amount": None}]}})[0].dollars(["x"], a, b) == 5
    assert make(Wikipedia, cfg, {"wikimedia": {"items": [{"timestamp": "2026110100", "views": 9}]}})[0].views("Quantum computing", a, b) == [("202611", 9)]
    assert make(GDELT, cfg, {"gdelt": {"timeline": [{"data": [{"value": 1}, {"value": 3}]}]}})[0].volume("x", a, b) == 2


SUBS = {"sic": "3571", "name": "Example Inc", "exchanges": ["NYSE"], "filings": {"recent": {
    "form": ["8-K", "4", "10-Q", "SC 13G"], "accessionNumber": ["0001-26-1", "0001-26-2", "0001-26-3", "0001-26-4"], "primaryDocument": ["a.htm", "xsl/f4.xml", "q.htm", "g.htm"], "items": ["2.02", "", "", ""],
    "filingDate": ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05"], "acceptanceDateTime": ["2026-11-02T21:31:07.000Z", "2026-11-03T18:00:00.000Z", "2026-11-04T11:05:00.000Z", "2026-11-05T09:00:00.000Z"]}}}
FACTS = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"USD": [{"start": "2026-07-01", "end": "2026-09-30", "val": 5, "filed": "2026-11-04", "form": "10-Q"}, {"start": "2026-07-01", "end": "2026-09-30", "val": 4, "filed": "2026-12-01", "form": "10-Q/A"}]}},
                             "SomethingElse": {"units": {"USD": [{"end": "2026-09-30", "val": 1, "filed": "2026-11-04"}]}}}}}
FORM4 = b"""<ownershipDocument><aff10b5One>0</aff10b5One><reportingOwner><reportingOwnerId><rptOwnerCik>77</rptOwnerCik></reportingOwnerId><reportingOwnerRelationship><isOfficer>1</isOfficer></reportingOwnerRelationship></reportingOwner>
<nonDerivativeTable><nonDerivativeTransaction><transactionCoding><transactionCode>P</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>100</value></transactionShares><transactionPricePerShare><value>20</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction>
<nonDerivativeTransaction><transactionCoding><transactionCode>A</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>999</value></transactionShares><transactionPricePerShare><value>0</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction></nonDerivativeTable></ownershipDocument>"""


def test_sec(cfg, home, monkeypatch):
    monkeypatch.delenv("CONTACT_EMAIL", raising=False)
    assert "email" in SEC(cfg).ready()
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    s, web = make(SEC, cfg, {"submissions": SUBS, "companyfacts": FACTS, "f4.xml": FORM4})
    info, rows, forms4 = s.company(5)
    assert info["sector"] and [(r.value["form"], r.public_at) for r in rows][:2] == [("8-K", "2026-11-02T16:31:07"), ("10-Q", "2026-11-04T06:05:00")]                 # New York time, from UTC
    assert "someone@example.com" in web.calls[0].headers["user-agent"]
    f = list(s.facts(5))
    assert [(r.value["value"], r.public_at) for r in f] == [(5.0, "2026-11-04"), (4.0, "2026-12-01")]          # the correction counts from its own day
    r = list(s.form4(5, *forms4[0]))
    assert len(r) == 1 and r[0].value["usd"] == 2000 and r[0].value["officer"] == 1 and "/xsl/" not in str(web.calls[-1].url)


def test_the_sec_search_and_the_words_of_a_filing(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    found = dict(hits=dict(total=dict(value=96), hits=[]), aggregations=dict(entity_filter=dict(buckets=[dict(key="A  (CIK 0000000001)"), dict(key="B  (CIK 0000000002)")])))
    s, web = make(SECSearch, cfg, {"https://efts.sec.gov/LATEST/search-index?": found})                 # the older address, LatestSearch, answers 403 since late 2026
    assert s.count("liquid cooling", "2026-11-01", "2026-12-01") == dict(filings=96, companies=2) and web.calls[0].url.params["q"] == '"liquid cooling"'
    page = b"<html><style>p{}</style><div style='display:none'><ix:header><ix:hidden>0</ix:hidden><xbrldi:explicitMember>us-gaap:ResearchMember</xbrldi:explicitMember></ix:header></div><p>We sell <b>liquid</b>&#160;cooling.</p></html>"
    assert make(SEC, cfg, {"q.htm": page})[0].text("https://www.sec.gov/q.htm").split() == ["We", "sell", "liquid", "cooling."]


def test_the_quarterly_insider_file(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("SUBMISSION.tsv", "ACCESSION_NUMBER\tFILING_DATE\tISSUERCIK\tAFF10B5ONE\nA1\t31-MAR-2026\t5\t0\n")
        z.writestr("REPORTINGOWNER.tsv", "ACCESSION_NUMBER\tRPTOWNERCIK\tRPTOWNER_RELATIONSHIP\nA1\t77\tOfficer\n")
        z.writestr("NONDERIV_TRANS.tsv", "ACCESSION_NUMBER\tTRANS_CODE\tTRANS_SHARES\tTRANS_PRICEPERSHARE\nA1\tS\t10\t5\nA1\tM\t10\t5\n")
    r = list(make(SEC, cfg, {"form345": f.getvalue()})[0].insider_quarter(2026, 1))
    assert len(r) == 1 and r[0].value["usd"] == 50 and r[0].public_at == "2026-03-31"


# ---- spending ------------------------------------------------------------------------------------------------
def tweets(n=100):
    def answer(q):
        want = min(n, int(dict(q.url.params)["max_results"]))
        return {"data": [{"id": str(k), "author_id": "1", "text": "hello", "created_at": "2026-12-05T12:00:00Z"} for k in range(want)]}
    return answer


def test_x_spends_nothing_at_zero(cfg, home, monkeypatch):
    monkeypatch.setenv("X_BEARER_TOKEN", "t")
    assert cfg["paid"]["x_monthly_usd"] == 0
    s, web = make(X, cfg, {"x.com": tweets()}, store=Store())
    assert s.posts("$EXMP", 100) == [] and s.ready() and not web.calls


def test_x_stops_exactly_at_the_cap(cfg, home, monkeypatch):
    monkeypatch.setenv("X_BEARER_TOKEN", "t")
    cfg["paid"]["x_monthly_usd"] = 2
    st = Store()
    s, web = make(X, cfg, {"x.com": tweets()}, store=st)
    got = sum(len(s.posts("$EXMP", 70, "2026-12")) for _ in range(50))
    assert got == 400 and s.left("2026-12") == 0 and abs(st.rows("SELECT SUM(usd) FROM spending")[0][0] - 2) < 1e-9
    n = len(web.calls)
    assert s.posts("$EXMP", 70, "2026-12") == [] and len(web.calls) == n
    assert len(s.posts("$EXMP", 70, "2027-01")) == 70                     # a new month starts again


def test_a_failed_paid_call_still_counts(cfg, home, monkeypatch):
    monkeypatch.setenv("X_BEARER_TOKEN", "t")
    cfg["paid"]["x_monthly_usd"] = 1
    s, web = make(X, cfg, {"x.com": 500}, store=Store())
    with pytest.raises(SourceError):
        s.posts("$EXMP", 100, "2026-12")
    assert len(web.calls) == 1 and s.left("2026-12") == 100               # one try only, and the money is taken as spent


def table(tmp_path, columns, rows):
    """A small parquet file, the format that ZipLime uses."""
    import duckdb
    q = duckdb.connect()
    q.execute(f"CREATE TABLE t({columns})")
    q.executemany(f"INSERT INTO t VALUES ({', '.join('?' * len(rows[0]))})", rows)
    q.execute(f"COPY t TO '{tmp_path / 't.parquet'}' (FORMAT parquet)")
    return (tmp_path / "t.parquet").read_bytes()


def test_congress_only_brings_new_purchases_of_stocks(cfg, home, tmp_path):
    good = ("ptr", "purchase", "stock", "EXMP", "2026-11-20", "2026-10-20", None, "Ann Example", "E000001")
    line = lambda **k: tuple({**dict(zip(names, good)), **k}[n] for n in names)
    names = ["source_form", "transaction_type", "asset_category", "ticker", "filing_date", "transaction_date", "superseded_by", "member_name", "bioguide_id"]
    house = table(tmp_path, ", ".join(f"{n} {'DATE' if n.endswith('date') else 'VARCHAR'}" for n in names),
                  [good, line(member_name="Ann B Example"), line(ticker="BRK.B", bioguide_id=None), line(transaction_type="sale_full"), line(asset_category="option"), line(source_form="annual_b"), line(superseded_by="x"),
                   line(ticker=None), line(filing_date="2026-01-02", transaction_date="2026-01-01"), line(filing_date="2026-10-01")])
    s, web = make(Congress, cfg, {"trades-house": house, "trades-senate": house})
    rows = list(s.fetch("2026-06-01"))
    assert {(r.key, r.value["person"], r.public_at) for r in rows} == {("EXMP", "E000001", "2026-11-20"), ("BRK.B", "Ann Example", "2026-11-20")} and len(web.calls) == 2      # two spellings of one name count once
    st = Store()
    assert save(st, rows) == 2 and save(st, rows) == 0 and st.rows("SELECT kind, place FROM people LIMIT 1") == [("congress", None)]
    from engine import lab_people
    import inspect
    assert Congress.bought.replace(" AND asset", " AND asset") in inspect.getsource(lab_people.build).replace("filing_date IS NOT NULL AND ", "")                                      # what the exam tested


def test_investors_bring_their_10_biggest_stocks(cfg, home, tmp_path):
    cols = "manager VARCHAR, knowledge_date TIMESTAMPTZ, ticker VARCHAR, cusip VARCHAR, rank INTEGER, status VARCHAR, is_etf BOOLEAN"
    day = "2026-11-16 21:00:04+00"                                                                                                       # 4 PM in New York
    rows = [("berkshire", day, f"S{i}", f"c{i}", i + 2, "UNCHANGED", False) for i in range(12)] + [("berkshire", day, "BRKB", "b", 1, "NEW", False), ("berkshire", day, "BRK.B", "b", 1, "NEW", False),
            ("berkshire", day, "SPY", "s", 1, "ADDED", True), ("berkshire", day, "SPY", "x", None, "SNAPSHOT", False), ("berkshire", day, "GONE", "g", None, "EXITED", False), ("scion", "2026-02-10 21:00:00+00", "OLD", "o", 1, "NEW", False)]
    file = table(tmp_path, cols, rows)
    s, web = make(Investors, cfg, {"tree/main": [{"path": "data/managers/knowledge_year=2026/part-0000.parquet"}, {"path": "data/managers/knowledge_year=2026/notes.txt"}], "part-0000.parquet": file})
    got = list(s.fetch("2026-05-20"))
    assert {r.key for r in got} == {"BRKB", "BRK.B"} | {f"S{i}" for i in range(9)} and {r.public_at for r in got} == {"2026-11-16T16:00:04"} and {r.value["place"] for r in got} == set(range(1, 11))
    s, _ = make(Investors, cfg, {"tree/main": [{"path": "a.parquet"}], "a.parquet": b"not a table"})
    with pytest.raises(SourceError, match="can't be read"):
        list(s.fetch("2026-05-20"))
    s, _ = make(Investors, cfg, {})                                                                                                        # nobody has filed yet this year
    assert list(s.fetch("2026-05-20")) == []


def test_a_morning_reads_both_and_a_quiet_list_counts_as_missing(cfg, home, tmp_path):
    names = ["source_form", "transaction_type", "asset_category", "ticker", "filing_date", "transaction_date", "superseded_by", "member_name", "bioguide_id"]
    house = table(tmp_path, ", ".join(f"{n} {'DATE' if n.endswith('date') else 'VARCHAR'}" for n in names),
                  [("ptr", "purchase", "stock", "EXMP", d, "2026-08-01", None, w, w) for d, w in (("2026-09-03", "a"), ("2026-12-02", "b"), ("2026-12-04", "c"), ("2026-12-05", "d"))])
    book = table(tmp_path, "manager VARCHAR, knowledge_date TIMESTAMPTZ, ticker VARCHAR, cusip VARCHAR, rank INTEGER, status VARCHAR, is_etf BOOLEAN",
                 [("one", "2026-08-14 20:00:00+00", "EXMP", "e", 1, "NEW", False), ("one", "2026-11-16 21:00:00+00", "OTHR", "o", 1, "NEW", False), ("two", "2026-11-16 21:00:00+00", "EXMP", "e", 3, "NEW", False)])
    st = Store()
    st.put("companies", [dict(sym="EXMP", cik=None), dict(sym="OTHR", cik=None)])
    g = Gather(st, cfg, NOW, say=lambda *a: None)
    g.src["congress"] = make(Congress, cfg, {"trades-": house})[0]
    g.src["investors"] = make(Investors, cfg, {"tree/main": [{"path": "p.parquet"}], "p.parquet": book})[0]
    g.company_math(["EXMP", "OTHR"])
    assert {r["source"]: r["status"] for r in st.dicts("SELECT * FROM health") if r["source"] in ("congress", "investors")} == dict(congress="ok", investors="ok")
    m = type("M", (), dict(cik={"EXMP": None, "OTHR": None}, syms=["EXMP", "OTHR"]))()
    see = lambda when: load.book(st, m, cfg).as_of(when)
    b = see("2026-12-05T06:15:00")
    assert b.congress_buyers(["EXMP", "OTHR"]).tolist() == [2, 0]                                    # one from over 90 days ago and one from the same day don't count
    assert b.famous_holders(["EXMP", "OTHR"]).tolist() == [1, 1]                                     # investor one has sold it since
    assert np.isnan(see("2026-12-30T06:15:00").congress_buyers(["EXMP"])).all() and see("2026-12-30T06:15:00").famous_holders(["EXMP"]).tolist() == [1]
    assert np.isnan(see("2027-07-01T06:15:00").famous_holders(["EXMP"])).all()                       # every report is too old
    st.set("covers", {})
    assert np.isnan(see("2026-12-05T06:15:00").congress_buyers(["EXMP"])).all() and np.isnan(see("2026-12-05T06:15:00").famous_holders(["EXMP"])).all()


# ---- one broken source never stops a run ------------------------------------------------------------------------
def test_every_source_down_is_written_down_and_nothing_stops(cfg, home, monkeypatch):
    for k in ("MASSIVE_API_KEY", "FINNHUB_API_KEY", "FRED_API_KEY", "CONTACT_EMAIL"):
        monkeypatch.setenv(k, "a@b.c")
    cfg["sources"]["finra_on"] = cfg["sources"]["fred_on"] = True
    st, g = Store(), None
    g = Gather(st, cfg, NOW, say=lambda *a: None)
    for n in g.src:
        g.src[n] = make(type(g.src[n]), cfg, {"/": 503}, **(dict(store=st) if n == "x" else {}))[0]
    monkeypatch.setattr(g, "labels", lambda: None)
    g.prices(date(2026, 12, 4))
    g.company_math(["EXMP"])
    state = {r["source"]: r["status"] for r in st.dicts("SELECT * FROM health")}
    assert state["massive"] == state["finra"] == state["fred"] == state["finnhub"] == state["congress"] == state["investors"] == "down"


def test_sources_whose_terms_forbid_it_are_never_asked_or_used(cfg, home, monkeypatch):
    """finra.org doesn't allow programs that predict trades, and FRED doesn't allow its data in AI software."""
    monkeypatch.setenv("FRED_API_KEY", "a-key")                                # not even with a key
    st = Store()
    g = Gather(st, cfg, NOW, say=lambda *a: None)
    webs = {}
    for n in g.src:
        g.src[n], webs[n] = make(type(g.src[n]), cfg, {"/": 503}, **(dict(store=st) if n == "x" else {}))
    g.company_math(["EXMP"])
    state = {r["source"]: (r["status"], r["note"]) for r in st.dicts("SELECT * FROM health")}
    for n in ("finra", "fred"):
        assert not webs[n].calls and state[n][0] == "off" and "terms" in state[n][1]
    st.put("shorts", [dict(sym="EXMP", day="2026-11-13", shares=5e6, public_at="2026-11-25")])          # a count that was saved before the terms were read
    st.set("covers", {"shorts": "2026-10-01"})
    m = type("M", (), dict(cik={"EXMP": 7}, syms=["EXMP"]))()
    b = load.book(st, m, cfg).as_of("2026-12-05T06:15:00")
    assert not b.has("shorts") and np.isnan(b.short_interest(["EXMP"])).all()


def test_a_company_with_a_new_sec_number_keeps_its_history(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    cfg["old_sec_numbers"] = {"EXMP": 5}
    st = Store()
    st.put("companies", [dict(sym="EXMP", cik=None), dict(sym="MOVD", cik=None)])
    g, names = Gather(st, cfg, NOW, say=lambda *a: None), {"0": {"ticker": "EXMP", "cik_str": 6, "title": "E"}, "1": {"ticker": "MOVD", "cik_str": 7, "title": "M"}}
    empty = {"facts": {}}
    g.src["sec"] = make(SEC, cfg, {"company_tickers": lambda q: names, "CIK0000000005.json": FACTS, "companyfacts/CIK0000000007": FACTS, "companyfacts": empty, "submissions": SUBS, "f4.xml": FORM4})[0]
    count = lambda c: st.rows("SELECT COUNT(*) FROM facts WHERE cik=?", (c,))[0][0]
    g.company_math(["EXMP", "MOVD"])
    assert count(6) == 2 and count(7) == 2                                                                # the listed move
    names["1"]["cik_str"] = 8
    st.set("ciks_month", "2026-11")
    g.company_math(["EXMP", "MOVD"])
    assert count(8) == 2 and st.rows("SELECT cik FROM companies WHERE sym='MOVD'") == [(8,)]              # a move that happens later


def test_one_company_without_a_filing_list_does_not_stop_the_rest(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    st, syms = Store(), ["AAA", "BBB", "CCC"]
    st.put("companies", [dict(sym=x, cik=i) for i, x in enumerate(syms, 1)])
    g = Gather(st, cfg, NOW, say=lambda *a: None)
    names = {str(i): dict(ticker=x, cik_str=i, title=x) for i, x in enumerate(syms, 1)}
    g.src["sec"] = make(SEC, cfg, {"company_tickers": lambda q: names, "companyfacts": {"facts": {}}, "submissions/CIK0000000002": 404, "submissions": SUBS})[0]
    g.company_math(syms)
    assert set(st.get("filings_checked")) == {"AAA", "CCC"}


def test_saved_facts_are_never_overwritten(cfg, home):
    from engine.sources import Row
    st = Store()
    p = lambda c: [Row("price", "EXMP", dict(o=1, h=1, l=1, c=c, v=1, vw=1, src="massive"), "2026-12-04", "2026-12-04")]
    assert save(st, p(1.0)) == 1 and save(st, p(9.0)) == 0 and st.rows("SELECT c FROM prices") == [(1.0,)]


def test_the_crowd_drops_copies_and_loud_accounts():
    class Calm:
        def tone(self, x):
            return [0.0] * len(x)
    posts = [dict(author="a", text="buy $EXMP now https://x.y", at="2026-12-05T08:00:00")] * 5 + [dict(author="b", text=f"thought {k}", at="2026-12-05T08:00:00") for k in range(9)]
    r = summarize(posts, "2026-12-05", Calm())
    assert r["posts"] == 4 and r["authors"] == 2 and r["copies"] > .6


def test_cache_is_only_a_cache(cfg, home, monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "k")
    f = home / "data/cache/massive"
    f.mkdir(parents=True)
    (f / "day-2026-12-03.gz").write_bytes(gzip.compress(json.dumps({"results": [{"T": "A", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}]}).encode()))
    s, web = make(Massive, cfg, {})
    assert len(s.day("2026-12-03")) == 1 and not web.calls
