"""The "How good is it?" part: every number in it is counted, and what comes from old prices says so."""
import json
from datetime import datetime

import numpy as np
import pytest

from engine import appdata, cal, config, demo, ideas, learn
from engine.store import Store


def test_its_guesses_are_counted_by_hand(monkeypatch):
    syms = [f"S{i}" for i in range(6)]
    m = type("M", (), dict(days=np.array(["2026-01-05"]), at={s: i for i, s in enumerate(syms[:5])}, index=lambda self, d: 0))()          # S5 isn't in the prices any more
    lead = np.array([.04, -.01, .02, np.nan, -.03])                                                                                    # how each did against the fund. S3 has no result
    monkeypatch.setattr(learn.answers, "forward", lambda m, t, h: lead)
    p = dict(day="2026-01-05", blob=learn.pack(syms=np.array(syms), ok=np.array([1, 1, 1, 1, 1, 1], bool), score=np.array([.9, .8, .1, 2, -.5, 3], "f4")))
    assert learn.checked(m, p, 21, 2) == dict(day="2026-01-05", h=21, n=2, won=1, all=4, all_won=2)                                    # the best two are S0, ahead, and S1, behind


def test_the_first_checks_have_a_date_and_late_guesses_never_count(cfg, home):
    s = Store()
    assert appdata.guesses(s, cfg)["first"] is None and all(c["due"] is None and not c["days"] for c in appdata.guesses(s, cfg)["checks"])
    s.put("predictions", [dict(day=d, made_at=at, cutoff=at, late=late, model="1", trust="{}", blob=b"") for d, at, late in (("2026-12-21", "2026-12-23T00:05:00", 1), ("2026-12-22", "2026-12-23T00:05:06", 0))])
    s.set("checked", [dict(day="2026-12-22", h=21, n=30, won=18, all=1700, all_won=800), dict(day="2026-12-23", h=21, n=30, won=12, all=1700, all_won=900)])
    g = appdata.guesses(s, cfg)
    assert g["first"] == "2026-12-23" and g["top"] == ideas.TOP and [c["h"] for c in g["checks"]] == [21, 63, 252]
    assert [c["due"] for c in g["checks"]] == ["2027-01-26", "2027-03-26", "2027-12-24"]                                                 # the morning after the 21st, 63rd and 252nd trading day
    assert (g["checks"][0]["days"], g["checks"][0]["right"], g["checks"][0]["all"]) == (2, .5, .5) and g["checks"][1]["right"] is None


def test_a_real_run_counts_what_it_grades(cfg, home):
    """Six weeks through the real engine: each graded day is counted once, and a finished sale counts for or against it."""
    from engine import load
    from engine.run import Engine
    w, s = demo.World(n=90, years=3.4), Store()
    w.fill(s)
    m = load.market(s, cfg, w.days[-1], keep=w.syms, rows=5000)
    for morning in demo.mornings("2026-08-03", "2026-10-20"):
        Engine(s, cfg, morning, demo.DemoGather(s), say=lambda *a: None, market=m).run()
    graded, rows = s.rows("SELECT day, horizon FROM grades WHERE late=0 ORDER BY day, horizon"), s.get("checked")
    assert len(rows) > 25 and sorted((r["day"], r["h"]) for r in rows) == graded
    assert all(r["n"] == ideas.TOP and 0 <= r["won"] <= r["n"] < r["all"] and r["all_won"] <= r["all"] for r in rows)
    d = appdata.build(s, cfg, datetime(2026, 10, 20, 7, tzinfo=cal.ET))
    first = d["report"]["guesses"]["checks"][0]
    assert first["days"] == sum(r["h"] == 21 for r in rows) and first["right"] == pytest.approx(sum(r["won"] for r in rows if r["h"] == 21) / sum(r["n"] for r in rows if r["h"] == 21), abs=1e-4)
    exact = 0
    for k in ("long", "short"):
        sales = [json.loads(b) for (b,) in s.rows("SELECT body FROM orders WHERE mode=? AND side='sell' AND status='filled'", (k,))]
        whole = [o for o in sales if o["part"] >= 1 - 1e-9]
        assert d["modes"][k]["sold"] == dict(n=len(whole), won=sum(o["gain"] > o["fund_gain"] for o in whole))
        for h in d["modes"][k]["holdings"]:
            trades = [r[0] for r in s.rows("SELECT side FROM orders WHERE mode=? AND sleeve=? AND sym=? AND status='filled'", (k, h["half"], h["sym"]))]
            if trades == ["buy"]:                                                                                                       # bought once and never touched since: the fund's price then and now, and what it paid in between
                then = s.get("accounts")[k]["halves"][h["half"]]["pos"][h["sym"]]["spy"]
                now = s.rows("SELECT c FROM prices WHERE sym='SPY' AND day=?", (d["status"]["data_day"],))[0][0]
                paid = s.rows("SELECT COALESCE(SUM(value), 0) FROM actions WHERE sym='SPY' AND kind='dividend' AND day>? AND day<=?", (h["since"], d["status"]["data_day"]))[0][0]
                assert h["fund_made"] == pytest.approx(h["put"] / then * (now - then + paid), abs=.02), h
                exact += 1 + (paid > 0) * 100
    assert exact > 300 and d["modes"]["long"]["sold"]["n"] > 0                                                                           # at least three of them lived through a payment of the fund


def test_the_funds_dividends_count_for_the_fund(cfg):
    from engine import account
    acc = dict(opened="2026-10-01", bench=1.0, halves=dict(short=dict(cash=0.0, fund=0.0, pos=dict(AAA=dict(n=10.0, paid=100.0, spy=500.0, since="2026-10-01")))))
    account.corporate(acc, [], [("SPY", "dividend", 2.0), ("AAA", "dividend", 1.0)], dict(SPY=505.0, AAA=101.0))
    p = acc["halves"]["short"]["pos"]["AAA"]
    assert p["income"] == 10 and p["fund_income"] == pytest.approx(1000 / 500 * 2)                                                       # $1,000 would have been 2 fund shares


def test_what_the_page_says_about_old_prices_is_what_was_measured():
    x = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["how_good"]
    view = (config.ROOT / "app/view.js").read_text(encoding="utf-8")
    hk = x["hong_kong"]
    assert hk["short"] < hk["fund"] and hk["rider"] < hk["fund"] and "both ended behind the index fund" in view
    for k in ("short", "long"):
        assert x[k]["right"] - x[k]["coin"] < .05 and x[k]["picks"] > 5000 and 0 < x[k]["fund"] < .2
    part = view[view.index("function howGood"):view.index("/* famous companies that aren't")]
    assert "Past-data tests, not real results" in part and part.index("Past-data tests") < part.index("x.fair.short") and "x[k]" not in part         # the results of the tests stand in the comparison (tests/test_lab_three.py)


def test_the_fair_exam_on_the_first_screen_is_what_the_table_gives():
    """The exam with the failed companies in it can be run again from the table in this repository, so the page can't say anything else"""
    from engine import lab_fair as F, lab_short as L
    x = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["how_good"]["fair"]
    table, (days, index, stop) = F.load(), F.levels()
    v = {k: F.verdict(F.choices(table, days, stop, F.SIZES[n]), days, index, F.LESS) for k, n in (("five", "5 stocks"), ("twenty", "20 stocks"))}
    v["short"] = F.verdict(L.choices(table, days, stop, L.industries()), days, index, L.LESS)                                              # short term's whole rule
    for k, r in v.items():
        assert x[k] == round(r["rule"], 3) and x["fund"] == round(r["fund"], 3) and x[f"{k}_ahead"] == round(r["ahead"] * r["years"]) and x["of"] == r["years"] and not r["passed"]
    assert x["companies"] == len({r["id"] for rows in table.values() for r in rows})
    view = (config.ROOT / "app/view.js").read_text(encoding="utf-8")
    assert "short term's lead in tests isn't proven" in view[view.index("function howGood"):] and "Short term isn't proven." in view                                                       # as long as no version of it has passed
