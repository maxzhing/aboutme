"""One test for every gap the final review found."""
import datetime as dt
import json

import numpy as np
import pytest

from engine import account, analysts, appdata, book, cal, core, demo, gather, ledger, load, reasons, skeptic, text, themes
from engine.run import Engine
from engine.sources import SourceError
from engine.sources.sec import public_time
from engine.store import Store

from .test_account import opened
from .test_run import dump


@pytest.fixture(scope="module")
def world():
    return demo.World(n=90, years=3.4)


@pytest.fixture
def ready(cfg, home, world):
    s = Store(home / "a.db")
    world.fill(s)
    return s, load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)


def view(rows, day="2026-12-10", form4=None, until="9999"):
    b = book.Book()
    for sym, at, *rest in rows:
        b.add("filings", sym, at, *rest)
    b.covers("filings", "2020-01-01")
    b.covers("insiders", "2020-01-01")
    b.form4, b.form4_all = form4 or {}, until
    return b.as_of(day)


# 1 -----------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("where", ["grade", "chances", "emergencies", "decide", "write"])
def test_a_run_that_dies_halfway_changes_nothing(ready, cfg, monkeypatch, where):
    s, m = ready
    days = demo.mornings("2026-10-01", "2026-10-13")
    run = lambda now: Engine(s, cfg, now, demo.DemoGather(s), say=lambda *a: None, market=m).run()
    for now in days[:3]:
        run(now)                                                   # the third is a Saturday, so orders are waiting for Monday
    assert s.rows("SELECT 1 FROM orders WHERE status='open'")
    before, old = dump(s), getattr(Engine, where)

    def dies(self, *a, **k):
        old(self, *a, **k)
        s.commit = lambda: pytest.fail("something was saved halfway")
        raise KeyboardInterrupt
    monkeypatch.setattr(Engine, where, dies)
    saturday = where in ("decide", "write")
    with pytest.raises(KeyboardInterrupt):
        run(days[8] if saturday else days[3])
    del s.commit
    s.rollback()
    assert dump(s) == before and len(ledger.files()) == 3
    monkeypatch.setattr(Engine, where, old)
    run(days[3])
    assert s.rows("SELECT COUNT(*) FROM orders WHERE status='filled'")[0][0]


def test_everything_is_loaded_before_money_moves(ready, cfg):
    s, m = ready
    seen = []

    class E(Engine):
        def look(self, *a):
            seen.append("look")
            return super().look(*a)

        def money(self, *a):
            seen.append("money")
            return super().money(*a)
    E(s, cfg, demo.mornings("2026-10-01", "2026-10-02")[0], demo.DemoGather(s), say=lambda *a: None, market=m).run()
    assert seen[0] == "look" and "money" in seen


# 2, 3, 4 -----------------------------------------------------------------------------------------------------
def test_auditor_and_delisting_need_the_filing_to_say_so():
    f = lambda items, tag: view([("A", "2026-12-08T17:00:00", "8-K", items, tag)])
    assert f("4.01", None).trouble("A", 90) is None and f("4.01", "dismissed").trouble("A", 90) is None
    assert "auditor" in f("4.01", "resigned").trouble("A", 90).lower()
    assert f("3.01", None).emergency("A", 10) is None and f("3.01", "").emergency("A", 10) is None
    assert f("3.01", "delisting").emergency("A", 10) and f("4.02", None).emergency("A", 10) and f("1.03", "").emergency("A", 10)


def test_words_in_filings():
    t = text.tag_filing
    assert t("8-K", "3.01", "The Company notified NYSE that it will voluntarily withdraw its listing and transfer to Nasdaq") == ""
    assert t("8-K", "3.01", "received a letter from Nasdaq that the Company is not in compliance with the minimum bid price rule") == "delisting"
    assert t("8-K", "8.01", "All claims were discharged, and the allegations of fraud were dismissed") == ""
    assert t("8-K", "8.01", "a shareholder filed a lawsuit alleging securities fraud") == ""
    assert t("8-K", "8.01", "the former CEO was indicted on two counts of securities fraud") == "fraud"
    assert t("8-K", "8.01", "The Securities and Exchange Commission filed a complaint against us alleging accounting fraud") == "fraud"
    deal = "entered into an Agreement and Plan of Merger with {}. Each issued and outstanding share of {} will be converted into the right to receive $40.00 in cash"
    bought = deal.format("Big Corp and Merger Sub, a wholly owned subsidiary of Big Corp", "the Company's common stock")
    buyer = deal.format("Small Inc. and Merger Sub, a wholly owned subsidiary of the Company", "Small Inc. common stock")
    assert t("8-K", "1.01", bought, "Small Inc.") == "buyout" and t("8-K", "1.01", buyer, "Big Corp") == ""
    named = deal.format("Big Corp and Merger Sub, a wholly owned subsidiary of Big Corp", "Small common stock")
    assert t("8-K", "1.01", named, "Big Corp") == "" and t("8-K", "1.01", named, "Small Inc.") == "buyout"


def test_serious_filings_are_read_for_every_stock(cfg, home):
    s = Store()
    s.put("companies", [dict(sym=x, name=x, cik=i, sector=None, industry=None) for i, x in enumerate("ABC", 1)])
    s.put("filings", [dict(id=f"f{i}{j}", cik=i, form="8-K", items=it, public_at="2026-12-08T17:00:00", url=f"u{i}{it}", text="", read=0) for i in (1, 2, 3) for j, it in enumerate(("4.01", "2.02", "5.02"))])

    class Sec:
        def text(self, url):
            assert "4.01" in url, "only the serious ones are read here"
            return "the firm resigned as our auditor"
    v = type("V", (), dict(syms=list("ABC"), at=dict(A=0, B=1, C=2), names=list("ABC")))()
    g = gather.Gather(s, cfg, cal.now().replace(year=2026, month=12, day=10), say=lambda *a: None)
    g.safe, g.read, g.reader = lambda name, f: f(Sec()), lambda *a: None, object()
    g.serious(v)
    assert s.rows("SELECT cik, text FROM filings WHERE read=1 ORDER BY cik") == [(1, "resigned"), (2, "resigned"), (3, "resigned")]


def many(n):
    s = Store()
    s.put("companies", [dict(sym=f"S{i:03}", name=f"S{i:03}", cik=i + 1, sector=None, industry=None) for i in range(n)])
    s.put("filings", [dict(id=f"f{i:03}", cik=i + 1, form="8-K", items="4.01", public_at="2026-12-08T17:00:00", url=f"u{i:03}", text="", read=0) for i in range(n)])
    syms = [f"S{i:03}" for i in range(n)]
    return s, type("V", (), dict(syms=syms, at={x: i for i, x in enumerate(syms)}, names=syms))()


def serious(s, v, cfg, sec):
    g = gather.Gather(s, cfg, cal.now().replace(year=2026, month=12, day=10), say=lambda *a: None)
    g.src["sec"], g.read, g.reader, g.batch = sec, lambda *a: None, object(), 4
    sec.ready, sec.label = lambda: None, "SEC"
    g.serious(v)
    s.rollback()                                                    # only what was saved for good counts
    return [r[0] for r in s.rows("SELECT id FROM filings WHERE read=1 ORDER BY id")]


def test_one_missing_document_does_not_stop_the_reading(cfg, home):
    s, v = many(10)

    class Sec:
        gone = {"u002", "u007"}

        def text(self, url):
            if url in self.gone:
                raise SourceError("SEC said no: HTTP 404")
            return "the firm resigned as our auditor"
    sec = Sec()
    assert serious(s, v, cfg, sec) == [f"f{i:03}" for i in range(10) if i not in (2, 7)]
    sec.gone = set()
    assert len(serious(s, v, cfg, sec)) == 10                       # what was missing is asked for again


def test_a_cut_off_reading_keeps_what_it_has_and_refusals_stop_it(cfg, home):
    s, v = many(12)
    s.commit()

    class Dies:
        def text(self, url):
            if url == "u009":
                raise KeyboardInterrupt
            return "the firm resigned as our auditor"
    with pytest.raises(KeyboardInterrupt):
        serious(s, v, cfg, Dies())
    s.rollback()
    assert s.rows("SELECT COUNT(*) FROM filings WHERE read=1")[0][0] >= 8

    s.db.execute("UPDATE filings SET read=0")
    s.commit()
    asked = []

    class Refuses:
        def text(self, url):
            asked.append(url)
            raise SourceError("SEC said no: HTTP 403")
    assert serious(s, v, cfg, Refuses()) == [] and len(asked) == 5  # it doesn't keep knocking
    assert s.rows("SELECT status FROM health WHERE source='sec'") == [("down",)]


# 5, 6 --------------------------------------------------------------------------------------------------------
def pick(cfg, held, allowed, no_new=False):
    a, d, n = cfg["account"], cfg["decisions"], len(held)
    return core.pick(np.full(n, 2.5), np.full(n, .25), np.array(held), np.array(allowed), np.ones(n), np.full(n, -1), np.zeros((n, 0), bool), np.zeros(n), .05, .5, 63., a["max_position"], .5, 9., 9., 12,
                     a["min_position"], a["min_change"], a["kelly_fraction"], d["enter_score"], d["exit_score"], d["min_edge"], d["held_head_start"], d["min_trust"], no_new)[0]


def test_what_stops_a_buy_also_stops_adding(cfg):
    small = cfg["account"]["min_position"] / 2
    free = pick(cfg, [.03, .03, 0.], [True] * 3)
    assert (free > .05).all()
    assert pick(cfg, [.03, small, 0.], [False] * 3).tolist() == pytest.approx([.03, small, 0])
    assert pick(cfg, [.03, small, 0.], [True] * 3, no_new=True).tolist() == pytest.approx([.03, small, 0])


def test_an_emergency_is_never_bought_back_the_same_day(ready, cfg, monkeypatch):
    s, m = ready
    days = demo.mornings("2026-10-01", "2026-10-31")
    run = lambda now: Engine(s, cfg, now, demo.DemoGather(s), say=lambda *a: None, market=m).run()
    first = next(i for i, d in enumerate(days) if d.weekday() == 5)
    for d in days[:first + 6]:
        run(d)
    mine = list(s.get("accounts")["long"]["halves"]["analysts"]["pos"])
    assert mine, "the analysts hold something"
    acc = s.get("accounts")
    for q in mine:
        acc["long"]["halves"]["analysts"]["pos"][q]["paid"] *= 3             # as if it had fallen by two thirds since
    s.set("accounts", acc)
    s.commit()
    seen = days[first + 5 + next(i for i, d in enumerate(days[first + 6:], 1) if d.weekday() == 5)]
    for d in days[first + 6:days.index(seen) + 1]:
        run(d)
    rows = [json.loads(r[0]) for r in s.rows("SELECT body FROM orders WHERE mode='long'")]
    urgent = [o for o in rows if o.get("reason") == "emergency"]
    assert urgent
    for o in urgent:
        assert not [x for x in rows if x["sym"] == o["sym"] and x["side"] == "buy" and x["decided_at"] == o["decided_at"]]


# 7, 8, 9, 10, 11 ---------------------------------------------------------------------------------------------
def test_bank_notes_are_not_share_offerings():
    f = lambda form, tag: view([("A", "2026-12-08", form, "", tag)]).offering("A", 30)
    assert not f("424B2", None) and not f("424B5", None) and not f("424B5", "debt") and not f("S-3", "")
    assert f("424B5", "offering") and f("424B4", None) and f("S-1", None)


def test_insider_trades_are_missing_until_they_were_read():
    v = view([], form4=dict(A="2026-12-09"), until="2026-09-30")
    x = v.insider_buyers(["A", "B"], 90)
    assert x[0] == 0 and np.isnan(x[1])


def test_the_insider_gap_after_the_last_quarter_is_filled(cfg, home):
    s = Store()
    s.put("companies", [dict(sym="A", name="A", cik=1, sector=None, industry=None)])
    s.set("insiders_until", "2026-09-30")
    asked = []

    class Sec:
        def company(self, c):
            return {}, [], [("a1", "d", "2026-08-01T10:00:00"), ("a2", "d", "2026-10-20T10:00:00"), ("a3", "d", "2026-12-01T10:00:00")]

        def form4(self, c, acc, doc, at):
            asked.append(acc)
            return []
    g = gather.Gather(s, cfg, cal.now().replace(year=2026, month=12, day=10), say=lambda *a: None)
    g.insiders(Sec(), ["A"])
    g.insiders(Sec(), ["A"])
    assert asked == ["a2", "a3"] and s.get("form4_read") == {"A": "2026-12-10"}


def test_this_mornings_posts_count_this_morning(cfg, home):
    s = Store()
    s.put("crowd", [dict(sym="A", day=f"2026-{11 + (i > 29)}-{i % 30 + 1:02}", posts=10 + i % 3, authors=5, mood=.1, copies=0, src="all") for i in range(40)])
    s.set("covers", dict(crowd="2026-10-01"))
    m = type("M", (), dict(syms=["A"], cik={}, days=np.array(["2026-12-10"], "datetime64[D]")))()
    b = load.book(s, m, cfg).as_of("2026-12-10T06:15:00")
    assert len(b._line("crowd", "A")) == 40


def test_priced_in_starts_at_the_last_close_before_the_story(cfg, home, monkeypatch):
    s = Store()
    days = np.array(["2026-12-07", "2026-12-08", "2026-12-09"])
    v = type("V", (), dict(syms=["A"], at=dict(A=0), n=1, names=["Acme"], book=None, days=days, t=2, own_vol=np.array([np.sqrt(252) * .01]),
                           f=np.array([[100.], [110.], [121.]]), spy=np.ones(3)))()
    got = {}
    monkeypatch.setattr(text, "read", lambda fresh, x, name, reader, sales, old, already: [got.update({g["id"]: round(already(g), 2)}) for g in fresh] and [])
    g = gather.Gather(s, cfg, cal.now(), say=lambda *a: None)
    g.read(v, dict(A=[dict(id="noon", public_at="2026-12-08T12:00:00", title="x"), dict(id="night", public_at="2026-12-08T17:00:00", title="y"), dict(id="weekend", public_at="2026-12-10T05:00:00", title="z")]))
    assert got == dict(noon=21.0, night=10.0, weekend=0.0)


def test_sec_times_are_utc():
    assert public_time("2026-11-02T21:30:23.000Z", "2026-11-02") == "2026-11-02T16:30:23"       # winter
    assert public_time("2026-07-30T20:30:28.000Z", "2026-07-30") == "2026-07-30T16:30:28"       # summer
    assert public_time("2026-12-02T01:10:00.000Z", "2026-12-02") == "2026-12-01T20:10:00" and public_time("", "2026-12-02") == "2026-12-02"


# 12, 13, 14 --------------------------------------------------------------------------------------------------
def test_counts_are_not_called_growth():
    x = dict(offerings=float(np.log1p(3)), insider_selling=0.0, papers=float(np.log(1.5)))
    t = {e["signal"]: e["text"] for e in themes.evidence(x, dict(offerings=1.5, insider_selling=-.5, papers=.5))}
    assert t["offerings"].startswith("Companies that sold new shares: 3 in 6 months") and ": 0 in 6 months" in t["insider_selling"] and "+50% in a year" in t["papers"]
    assert "more than 10 times" in themes.evidence(dict(papers=9.0), dict(papers=2.0))[0]["text"]


def test_a_bank_gets_a_true_reason():
    nan = float("nan")
    s = type("S", (), dict(z={"quality": {k: np.array([2.0, 2.0]) for k in ("profit", "cash", "accruals", "margin", "debt")}},
                           raw={"quality": dict(profit=np.array([nan, .4]), cash=np.array([nan, .3]), accruals=np.array([nan, .1]), margin=np.array([nan, .1]), debt=np.array([nan, 1.]), **{"return": np.array([.17, nan])})}))()
    assert reasons.of_stock(s, 0, dict(quality=1))[0] == ["It earned 17% on its owners' money in a year, more than most banks, insurers and landlords"]
    assert "earns a lot" in " ".join(reasons.of_stock(s, 1, dict(quality=1))[0])


def test_emergency_money_goes_straight_to_the_fund(cfg):
    a = opened(cfg, "long")[0]
    h = a["halves"]["analysts"]
    h["pos"]["A"] = dict(n=10.0, paid=50.0, spy=100.0, since="2026-01-05")
    h["cash"], h["keep"] = 7.0, 5.0
    fund = h["fund"]
    o = dict(id="1", sym="A", half="analysts", side="sell", part=1.0, weight=.01, reason="emergency")
    account.fill(a, [o], {}, dict(A=40.0, AAA=100.0, BBB=50.0, SPY=100.0), dict(A=50.0, AAA=100.0, BBB=50.0, SPY=100.0), cfg, "2026-01-06")
    assert h["cash"] == 7.0 and h["fund"] == pytest.approx(fund + 4 * (1 - cfg["account"]["cost_per_side"]) * (1 - cfg["account"]["fund_cost"]))
    assert account.snapshot(a, dict(AAA=100.0, BBB=50.0, SPY=100.0))["econ"] == 5.0                       # only the cash the economy reader asked for


def test_theme_shares_follow_the_yearly_report(cfg, home):
    t = next(x for x in themes.load() if x["name"] == "Quantum computing")
    assert themes.mentions("post-quantum computing " * 5 + "word " * 995, t) == 0 and themes.mentions("quantum computing " * 3 + "word " * 994, t) == 1
    s = Store()
    gather.Gather(s, cfg, cal.now(), say=lambda *a: None).theme_shares("IBM", "word " * 1000)
    p = load.theme_parts(s)
    assert p["Quantum computing"]["IBM"] == .025 and p["Quantum computing"]["IONQ"] == 1 and set(p) == {x["name"] for x in themes.load()}


def test_the_work_report_counts_what_was_saved(cfg, ready):
    s, m = ready
    assert appdata.work(s) is None                                   # nothing done yet, so nothing is claimed
    for now in demo.mornings("2026-10-01", "2026-10-03"):
        Engine(s, cfg, now, demo.DemoGather(s), say=lambda *a: None, market=m).run()
    w = appdata.work(s)
    n = s.rows("SELECT COUNT(*) FROM orders WHERE status='open' AND side='buy'")[0][0]
    assert 0 < w["scored"] <= w["looked"] and not w["late"] and w["day"] == s.get("last_day")
    assert n and sum(x["buys"] for x in w["waiting"].values()) == n
    assert all(0 <= x <= 1 for x in w["analysts"].values())
    s.db.execute("DELETE FROM stories")
    assert appdata.work(s)["stories"] == 0
