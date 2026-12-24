"""The AI is only as good as the numbers it reads. Every test here is a mistake that was found in the real numbers on December 24, 2026."""
from datetime import date, timedelta

import numpy as np
import pytest

from engine import account, cal, demo, load
from engine.book import Book
from engine.fundamentals import FEATURES, Company, quarters
from engine.gather import Gather, Patience
from engine.pastfacts import only_reports
from engine.sources import SEC, Massive
from engine.sources.sec import facts_from, insider_rows, report_numbers
from engine.store import Store
from tests.test_sources import NOW, make


def quiet(*a):
    pass


# ---- a yearly profit from a proxy statement --------------------------------------------------------------------
def filed(v, on, form):
    return dict(start="2025-01-01", end="2025-12-31", val=v, filed=on, form=form)


def test_the_pay_table_of_a_proxy_statement_never_replaces_the_yearly_report(cfg, home):
    """RealReal lost $41.8 million in 2025. Its proxy statement said that it earned $41.8 billion."""
    lines = [filed(-41.8e6, "2026-02-26", "10-K"), filed(41.8e9, "2026-04-15", "PRE 14A"), filed(41.8e9, "2026-04-27", "DEF 14A"), filed(-41.9e6, "2026-05-07", "10-K/A")]
    x = {"facts": {"us-gaap": {"NetIncomeLoss": {"units": {"USD": lines}}}}}
    assert [r.value["value"] for r in facts_from(5, x)] == [-41.8e6, -41.9e6]
    s, m = Store(), type("M", (), dict(cik={"REAL": 5}, syms=["REAL"]))()
    s.put("companies", [dict(sym="REAL", cik=5)])
    s.put("facts", [dict(cik=5, concept="NetIncomeLoss", start=r["start"], end=r["end"], value=r["val"], filed=r["filed"], form=r["form"]) for r in lines])        # saved before this was known
    s.put("facts", [dict(cik=5, concept=c, start=a, end=e, value=v, filed="2026-02-26", form="10-K") for c, a, e, v in
                    [("StockholdersEquity", "", "2025-12-31", 1e8), *(("NetIncomeLoss", *q, -10e6) for q in (("2025-01-01", "2025-03-31"), ("2025-04-01", "2025-06-30"), ("2025-07-01", "2025-09-30")))]])
    assert load.book(s, m, cfg).as_of("2026-05-01").fact(["REAL"], "earnings_ttm").tolist() == [-41.8e6]


def test_old_files_without_form_names_leave_the_same_numbers_out():
    p = lambda v, on: ["NetIncomeLoss", "2025-01-01", "2025-12-31", v, on]
    reports = [["10-K", "", "2026-02-25T18:40:00"], ["8-K", "8.01", "2026-04-15T08:00:00"], ["10-K/A", "", "2026-06-05T17:50:00"]]
    facts = [p(100, "2026-02-26"), p(100_000, "2026-04-15"), ["Revenues", "2025-01-01", "2025-12-31", 900, "2026-04-15"], p(100, "2026-04-20"), p(98, "2026-06-08")]
    assert [r[3] for r in only_reports(facts, reports)] == [100, 900, 100, 98]              # sent on Friday evening, dated Monday


# ---- numbers that stopped, and a year that was filed as a quarter ----------------------------------------------------
def history(concept, values, end=2026, form="10-Q"):
    """Quarters that end in September of the last year, the newest last."""
    out, q = [], [("07-01", "09-30"), ("04-01", "06-30"), ("01-01", "03-31"), ("10-01", "12-31")]
    for k, v in enumerate(reversed(values)):
        a, b = q[k % 4]
        y = end - (k + 1) // 4
        out.append(dict(concept=concept, start=f"{y}-{a}", end=f"{y}-{b}", value=v, filed=str(date(y, int(b[:2]), 28) + timedelta(35)), form=form))
    return out


def test_a_number_that_a_company_no_longer_names_is_not_todays_number():
    """Amkor's last named purchase of its own shares was in 2013, and Booking's last named profit in 2015. Both still counted as this year's."""
    now = history("Revenues", [100.] * 9) + history("NetCashProvidedByUsedInOperatingActivities", [30.] * 9) + [dict(concept="Assets", start="", end="2026-09-30", value=1000., filed="2026-11-02", form="10-Q")]
    then = lambda c, v: history(c, [v] * 9, end=2015)
    old = sum((then(c, v) for c, v in (("NetIncomeLoss", 20.), ("PaymentsForRepurchaseOfCommonStock", 50.), ("GrossProfit", 60.), ("OperatingIncomeLoss", 25.), ("PaymentsToAcquirePropertyPlantAndEquipment", 5.))), [])
    f = Company(now + old).features("2026-12-24")
    assert f["buybacks_ttm"] == 0 and all(np.isnan(f[k]) for k in ("earnings_ttm", "gross_to_assets", "margin_change", "debt_to_income", "fcf_ttm", "fcf_margin")) and f["sales_ttm"] == 400
    f = Company(now + old + history("CostOfRevenue", [70.] * 9)).features("2026-12-24")
    assert f["gross_to_assets"] == pytest.approx(.12)                                       # the costs are named, so sales minus costs it is
    f = Company(now).features("2026-12-24")
    assert f["fcf_ttm"] == 120                                                              # a company that never named any investments has none
    f = Company(now + history("NetIncomeLoss", [20.] * 8, end=2026)[1:]).features("2026-12-24")
    assert f["earnings_ttm"] == 80                                                          # only the newest quarter is missing
    f = Company(then("Revenues", 10.) + [now[-1]]).features("2026-12-24")
    assert np.isnan(f["sales_ttm"]) and np.isnan(f["sales_growth"])


def test_a_year_that_was_filed_as_its_last_quarter():
    """Tractor Supply named the profit of the whole year 2025 as the profit of its last three months."""
    day = lambda s: date.fromisoformat(s).toordinal()
    q = [("2024-12-29", "2025-03-29", 179.), ("2024-12-29", "2025-06-28", 609.), ("2025-03-30", "2025-06-28", 430.), ("2024-12-29", "2025-09-27", 868.), ("2025-06-29", "2025-09-27", 259.),
         ("2024-12-29", "2025-12-27", 1096.), ("2025-09-28", "2025-12-27", 1096.)]
    assert list(quarters({(day(a), day(b)): v for a, b, v in q}).values()) == [179, 430, 259, 228]
    only_last = {(day("2025-01-01"), day("2025-09-30")): 0., (day("2025-01-01"), day("2025-12-31")): 7., (day("2025-10-01"), day("2025-12-31")): 7.}       # nothing before the last quarter
    assert quarters(only_last)[day("2025-12-31")] == 7


# ---- reports that the SEC's own list of numbers leaves out ------------------------------------------------------------
REPORT = b"""<?xml version="1.0"?><xbrl xmlns="http://www.xbrl.org/2003/instance" xmlns:dei="http://xbrl.sec.gov/dei/2026" xmlns:us-gaap="http://fasb.org/us-gaap/2026" xmlns:nee="http://nee.com/2026"
  xmlns:iso4217="http://www.xbrl.org/2003/iso4217" xmlns:xbrldi="http://xbrl.org/2006/xbrldi" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <context id="q"><entity><identifier scheme="http://www.sec.gov/CIK">0000000005</identifier></entity><period><startDate>2026-07-01</startDate><endDate>2026-09-30</endDate></period></context>
  <context id="now"><entity><identifier scheme="http://www.sec.gov/CIK">0000000005</identifier></entity><period><instant>2026-09-30</instant></period></context>
  <context id="part"><entity><identifier scheme="http://www.sec.gov/CIK">0000000005</identifier><segment><xbrldi:explicitMember dimension="dei:LegalEntityAxis">nee:DaughterMember</xbrldi:explicitMember></segment></entity>
    <period><startDate>2026-07-01</startDate><endDate>2026-09-30</endDate></period></context>
  <context id="other"><entity><identifier scheme="http://www.sec.gov/CIK">0000000006</identifier></entity><period><startDate>2026-07-01</startDate><endDate>2026-09-30</endDate></period></context>
  <unit id="usd"><measure>iso4217:USD</measure></unit><unit id="eur"><measure>iso4217:EUR</measure></unit>
  <unit id="perShare"><divide><unitNumerator><measure>iso4217:USD</measure></unitNumerator><unitDenominator><measure>shares</measure></unitDenominator></divide></unit>
  <us-gaap:Revenues contextRef="q" decimals="-9" unitRef="usd">8000000000</us-gaap:Revenues><us-gaap:Revenues contextRef="q" decimals="-6" unitRef="usd">7966000000</us-gaap:Revenues>
  <us-gaap:Revenues contextRef="part" decimals="-6" unitRef="usd">5000000000</us-gaap:Revenues><us-gaap:Revenues contextRef="other" decimals="-6" unitRef="usd">1</us-gaap:Revenues>
  <us-gaap:NetIncomeLoss contextRef="q" decimals="-6" unitRef="eur">3</us-gaap:NetIncomeLoss><us-gaap:GrossProfit contextRef="q" unitRef="usd" xsi:nil="true"/>
  <us-gaap:EarningsPerShareDiluted contextRef="q" decimals="2" unitRef="perShare">1.18</us-gaap:EarningsPerShareDiluted><us-gaap:Assets contextRef="now" decimals="INF" unitRef="usd">9</us-gaap:Assets>
  <nee:Assets contextRef="now" decimals="-6" unitRef="usd">4</nee:Assets><us-gaap:Goodwill contextRef="now" decimals="-6" unitRef="usd">4</us-gaap:Goodwill></xbrl>"""


def test_the_numbers_of_a_report_from_the_report_itself():
    got = [(r.key, r.value["concept"], r.value["start"], r.value["end"], r.value["value"], r.value["form"], r.public_at) for r in report_numbers(5, REPORT, "10-Q", "2026-10-28")]
    assert got == [(5, "Revenues", "2026-07-01", "2026-09-30", 7966e6, "10-Q", "2026-10-28"), (5, "EarningsPerShareDiluted", "2026-07-01", "2026-09-30", 1.18, "10-Q", "2026-10-28"), (5, "Assets", "", "2026-09-30", 9, "10-Q", "2026-10-28")]


def test_a_report_that_the_list_leaves_out_is_read_once(cfg, home, monkeypatch):
    """NextEra, Citigroup, Duke and about 50 more had no numbers after the spring of 2026, though they filed every report."""
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    s, said = Store(), []
    line = lambda i, cik, form, at: dict(id=i, cik=cik, form=form, items="", public_at=at, url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{i}/x-20260930.htm", read=0)
    s.put("filings", [line("known", 5, "10-Q", "2026-07-24T14:07:31"), line("lost", 5, "10-Q", "2026-10-28T16:05:00"), line("late", 5, "10-K", "2026-11-05T18:20:00"), line("old", 5, "10-Q", "2024-10-28T16:05:00"),
                      line("news", 5, "8-K", "2026-10-28T16:05:00"), line("stranger", 7, "10-Q", "2026-10-28T16:05:00"), line("paper", 6, "10-Q", "2026-10-28T16:05:00")])
    s.put("facts", [dict(cik=5, concept="Revenues", start="2026-04-01", end="2026-06-30", value=1., filed="2026-07-24", form="10-Q")])
    g = Gather(s, cfg, NOW, say=said.append)
    folder = lambda *names: dict(directory=dict(item=[dict(name=n) for n in names]))
    sec, web = make(SEC, cfg, {"/5/lost/index.json": folder("x-20260930.htm", "x-20260930_htm.xml"), "/5/late/index.json": folder("x-20260930_htm.xml"), "_htm.xml": REPORT, "/6/paper/index.json": folder("x.htm")})
    assert g.lost(sec, [5, 6], date(2026, 12, 4), Patience()) == 6 and len(web.calls) == 5 and "2 reports" in said[0]
    assert {r[0] for r in s.rows("SELECT DISTINCT filed FROM facts WHERE cik=5")} == {"2026-07-24", "2026-10-28", "2026-11-06"}                    # sent after 5:30 PM, so it has the date of the next day
    assert g.lost(sec, [5, 6], date(2026, 12, 5), Patience()) == 0 and len(web.calls) == 5


# ---- spin-offs and special dividends that the price service forgets -------------------------------------------------
DAYS = [str(d) for d in cal.range_days(date(2026, 11, 9), date(2026, 12, 4))]


def two_sources(s, moves):
    """moves: {name: (what the main source says, what the backup says)}, day by day, starting at 100."""
    for name, pair in moves.items():
        for src, line in zip(("massive", "backup"), pair):
            c = 100 * np.cumprod(np.concatenate([[1], 1 + np.array(line)]))
            s.put("prices", [dict(sym=name, day=d, o=x, h=x, l=x, c=float(x), v=1e6, vw=float(x), src=src) for d, x in zip(DAYS, c) if np.isfinite(x)])
    s.set("sp500", dict(day=DAYS[-1], syms=sorted(moves), looked=DAYS[-1]))


def test_what_the_main_source_forgot_is_found_and_nothing_else(cfg, home):
    n, k, s = len(DAYS) - 1, 9, Store()
    calm = lambda **at: [at.get(f"d{i}", .001) for i in range(n)]
    two_sources(s, dict(SPUN=(calm(d9=-.10), calm(d9=.0)),                         # it gave its owners another company, worth 10% of itself
                        TWICE=(calm(d4=-.05, d9=-.05), calm()),
                        SPLIT=(calm(d9=-.50), calm()), PAID=(calm(d9=-.06), calm()),         # both are on the list of the main source
                        SLIP=(calm(), calm(d9=.05, d10=-.047)), LATE=(calm(), calm(d9=-.05, d10=.053)),     # a wrong price in the backup, for one day
                        WORSE=(calm(), calm(d9=-.08)),                                                 # the backup forgot a dividend
                        OTHER=(calm(d3=.0, d12=4.0), calm(d3=.09)),                                    # until day 12 this ticker was another company's
                        SMALL=(calm(d9=-.02), calm())))
    s.put("actions", [dict(sym="SPLIT", day=DAYS[k + 1], kind="split", value=2.0, src="massive"), dict(sym="PAID", day=DAYS[k + 1], kind="dividend", value=100 * 1.001 ** k * .061, src="massive")])
    g = Gather(s, cfg, NOW, say=quiet)
    assert g.forgotten() == 3 and g.forgotten() == 0
    got = {(q, d): x for q, d, x in s.rows("SELECT sym, day, value FROM actions WHERE src='backup'")}
    assert got == {("SPUN", DAYS[k + 1]): pytest.approx(1 / .9, abs=1e-3), ("TWICE", DAYS[5]): pytest.approx(1.001 / .95, abs=1e-3), ("TWICE", DAYS[k + 1]): pytest.approx(1.001 / .95, abs=1e-3)}
    assert not (s.get("ahead") or [])                                              # nobody held them


@pytest.mark.parametrize("booked, owed", [(DAYS[10], True), (DAYS[9], False)])
def test_an_account_that_held_it_gets_the_value_a_few_days_late(cfg, home, booked, owed):
    s, n = Store(), len(DAYS) - 1
    s.set("last_day", booked)                                                       # the spin-off came on DAYS[10]
    two_sources(s, dict(SPUN=([-.10 if i == 9 else 0. for i in range(n)], [0.] * n)))
    pos = lambda since: dict(n=10.0, paid=100.0, spy=500.0, since=since)
    acc = account.new_account("long", 20000, .5)
    acc["halves"]["rider"]["pos"]["SPUN"], acc["halves"]["analysts"]["pos"]["SPUN"] = pos("2026-11-10"), pos("2026-11-12")
    late = account.new_account("short", 20000, .5)
    late["halves"]["short"]["pos"]["SPUN"] = pos("2026-12-02")                      # bought after the spin-off
    s.set("accounts", dict(long=acc, short=late))
    s.set("ahead", [["2026-12-07", "ELSE", "split", 2.0]])
    assert Gather(s, cfg, NOW, say=quiet).forgotten() == 1
    if not owed:                                                                    # that day isn't booked yet, so its split gives the value. Paying it again would be too much
        assert s.get("ahead") == [["2026-12-07", "ELSE", "split", 2.0]] and s.rows("SELECT day, kind FROM actions") == [(DAYS[10], "split")]
        return
    row = ["2026-12-07", "SPUN", "late", 10.0]                                      # NOW is a Saturday, and it held 10 shares that lost $10 each
    assert s.get("ahead") == [["2026-12-07", "ELSE", "split", 2.0], row] and s.rows("SELECT day, sym, kind, value FROM actions WHERE kind='late'") == [tuple(row)]
    before, px = acc["halves"]["rider"]["cash"], dict(SPUN=90.0, SPY=500.0)
    account.corporate(acc, [], [("SPUN", "late", 10.0)], px)
    assert acc["halves"]["rider"]["cash"] == before + 100 and acc["halves"]["rider"]["pos"]["SPUN"]["n"] == 10 and px["SPUN"] == 80


def test_the_backup_is_read_once_a_week_to_compare(cfg, home, monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "k")
    s, asked = Store(), []
    two_sources(s, dict(EXMP=([0.] * (len(DAYS) - 1), [0.] * (len(DAYS) - 1))))
    g = Gather(s, cfg, NOW, say=quiet)
    monkeypatch.setattr(g, "labels", quiet)
    monkeypatch.setattr(g, "forgotten", lambda: asked.append("compare") or 0)
    g.src["massive"] = make(Massive, cfg, {"grouped": {"results": [{"T": "EXMP", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1, "vw": 1}]}, "/": {"results": []}})[0]
    b = g.src["usdata"]
    monkeypatch.setattr(b, "members", lambda day: ("2026-12-11", ["EXMP"]))
    monkeypatch.setattr(b, "fetch", lambda since, until=None: asked.append("read") or [])
    monkeypatch.setattr(b, "fund", lambda: [])
    monkeypatch.setattr(b, "vix", lambda: [])
    cfg["sources"]["first_load_days"] = 5
    s.set("compared", DAYS[-1])
    g.prices(date(2026, 12, 7))
    assert asked == []                                                              # it was compared on December 4
    g.prices(date(2026, 12, 11))
    assert asked == ["read", "compare"]


def test_two_dividends_on_one_day_are_added_up(cfg, home, monkeypatch):
    """Progressive paid $0.10 and $13.50 on January 2, 2026, and only the first one was kept."""
    monkeypatch.setenv("MASSIVE_API_KEY", "k")
    d = lambda usd, day="2026-01-02", money="USD": dict(ticker="PGR", ex_dividend_date=day, cash_amount=usd, currency=money)
    s, _ = make(Massive, cfg, {"splits": {"results": []}, "dividends": {"results": [d(.1), d(13.5), d(13.5), d(.1, "2026-04-02"), d(9, money="CAD")]}})
    assert [(r.about_date, r.value["value"]) for r in s.actions("2026-01-01", "2026-05-01")] == [("2026-01-02", 13.6), ("2026-04-02", .1)]                     # the same line twice counts once


# ---- a company that buys shares of another one ------------------------------------------------------------------
def test_a_13d_counts_for_the_company_that_it_is_about(cfg, home, monkeypatch):
    """Eli Lilly had an "investor who pushes for changes". It was Lilly itself, with shares of a small drug company."""
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    s = Store()
    s.put("companies", [dict(sym="BIG", cik=1), dict(sym="TINY", cik=2), dict(sym="ODD", cik=3)])
    base = "https://www.sec.gov/Archives/edgar/data"
    line = lambda i, cik, on="2026-10-16T16:19:25": dict(id=i, cik=cik, form="SCHEDULE 13D", items="", public_at=on, url=f"{base}/{cik}/{i}/xslSCHEDULE_13D_X02/primary_doc.xml", read=0)
    s.put("filings", [line("own", 1), line("real", 2), line("unclear", 3), line("old", 1, "2026-01-15T06:02:12")])
    doc = lambda cik: f"<edgarSubmission><formData><coverPageHeader><issuerInfo><issuerCIK>{cik:010d}</issuerCIK></issuerInfo></coverPageHeader></formData></edgarSubmission>".encode()
    names = {str(i): dict(ticker=x, cik_str=i, title=x) for i, x in enumerate(("BIG", "TINY", "ODD"), 1)}
    g = Gather(s, cfg, NOW, say=quiet)
    g.src["sec"], web = make(SEC, cfg, {"company_tickers": lambda q: names, "companyfacts": {"facts": {}}, "submissions": 404, "/1/own/primary_doc.xml": doc(2), "/2/real/primary_doc.xml": doc(2), "/3/unclear/primary_doc.xml": b"<html></html>"})
    g.company_math(["BIG", "TINY", "ODD"])
    assert dict(s.rows("SELECT id, cik FROM filings")) == dict(own=2, real=2, unclear=3, old=1) and not [q for q in web.calls if "/old/" in str(q.url)]
    m = type("M", (), dict(cik={"BIG": 1, "TINY": 2, "ODD": 3}, syms=["BIG", "TINY", "ODD"]))()
    s.set("covers", {"filings": "2025-12-01"})
    assert load.book(s, m, cfg).as_of("2026-12-05T06:15:00").activist(m.syms).tolist() == [0, 1, 1]
    n = len(web.calls)
    g.company_math(["BIG", "TINY", "ODD"])
    assert [str(q.url).split("/")[-2] for q in web.calls[n:] if "primary_doc" in str(q.url)] == ["unclear"]                     # what is known isn't asked again


def test_a_company_is_not_its_own_insider():
    form = lambda issuer: f"""<ownershipDocument><issuer><issuerCik>{issuer:010d}</issuerCik></issuer><reportingOwner><reportingOwnerId><rptOwnerCik>1</rptOwnerCik></reportingOwnerId></reportingOwner>
        <nonDerivativeTable><nonDerivativeTransaction><transactionCoding><transactionCode>P</transactionCode></transactionCoding><transactionAmounts><transactionShares><value>9</value></transactionShares>
        <transactionPricePerShare><value>2</value></transactionPricePerShare></transactionAmounts></nonDerivativeTransaction></nonDerivativeTable></ownershipDocument>"""
    assert [r.value["usd"] for r in insider_rows(1, "x", form(1), "2026-12-01T09:00:00")] == [18] and list(insider_rows(1, "x", form(2), "2026-12-01T09:00:00")) == []


def test_saving_two_kinds_of_the_same_day_keeps_both(cfg, home):
    """A forgotten spin-off can fall on the day of a normal dividend."""
    s = Store()
    s.put("actions", [dict(sym="A", day="2026-01-02", kind=k, value=v, src="x") for k, v in (("dividend", .1), ("split", 1.06), ("late", 3.0))])
    assert s.rows("SELECT kind, value FROM actions ORDER BY kind") == [("dividend", .1), ("late", 3.0), ("split", 1.06)]


def test_the_demo_companies_have_every_number_too(cfg, home):
    """Two of the demo's four quarters began a month too early, so its analysts had never seen sales or profits, and nobody noticed."""
    s, w = Store(home / "a.db"), demo.World(n=90, years=3.4)
    w.fill(s)
    m = load.market(s, cfg, w.days[-1], keep=w.syms, rows=5000)
    v = m.as_of(m.days[-1])
    ok = v.eligible(cfg)
    assert ok.sum() > 50 and not [k for k in FEATURES if k != "shares_year_ago" and np.isfinite(v.book.fact(m.syms, k)[ok]).mean() < .95]


# ---- numbers that are right and still say nothing ---------------------------------------------------------------------
def test_the_profit_of_all_owners_goes_with_the_money_of_all_owners():
    """Interactive Brokers only names the profit of all its owners. Divided by the money of the quarter of them that is on the stock market, it looked almost 4 times as good."""
    at = lambda c, v: dict(concept=c, start="", end="2026-09-30", value=v, filed="2026-11-02", form="10-Q")
    everyone, own, money = history("ProfitLoss", [100.] * 9), history("NetIncomeLoss", [25.] * 9), [at("Assets", 20_000.), at("StockholdersEquity", 500.)]
    whole = at("StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest", 2_000.)
    roe = lambda *rows: Company(sum(rows, [])).features("2026-12-24")["return_on_equity"]
    assert roe(everyone, money, [whole]) == .2 and roe(everyone, own, money, [whole]) == .2 and roe(own, money, [whole]) == .2
    assert roe(everyone, money) == .8                                                       # it has no other owners


def test_with_almost_no_money_of_its_own_a_company_has_no_return_on_it():
    """Porch had lost all of it before, and had just $8 million again, next to everything else it owns."""
    at = lambda c, v: dict(concept=c, start="", end="2026-09-30", value=v, filed="2026-11-02", form="10-Q")
    roe = lambda own: Company(history("NetIncomeLoss", [2.5] * 9) + [at("Assets", 900.), at("StockholdersEquity", own)]).features("2026-12-24")["return_on_equity"]
    assert np.isnan(roe(8.)) and np.isnan(roe(-20.)) and roe(20.) == .5


def test_an_insider_who_buys_every_quarter_follows_a_plan():
    """The directors of Simon Property put their dividends back into its shares on the first day of every quarter. That isn't a sign of anything."""
    b = Book()
    b.covers("insiders", "2020-01-01")
    for who, day in [("plan", "2026-07-01T13:43:44"), ("plan", "2026-10-01T15:09:06"), ("sure", "2026-10-01T15:09:06"), ("again", "2026-07-01T13:43:44"), ("again", "2026-10-01T15:09:06"), ("again", "2026-11-12T10:00:00"),
                     ("twice", "2026-10-20T10:00:00"), ("twice", "2026-11-12T10:00:00"), ("early", "2026-07-01T10:00:00")]:
        b.add("insiders", "A", day, who, "P", 0, 0, 1e4)
    assert b.as_of("2026-12-24").insider_buyers(["A", "B"], 90).tolist() == [3, 0]          # sure, again (in November) and twice
    assert b.as_of("2026-09-20").insider_buyers(["A"], 90).tolist() == [3]                  # in the first quarter nobody can know yet
