"""The midday look is only for the eyes."""
import json
from datetime import datetime

import pytest

from engine import appdata, cal, ledger, midday
from engine.sources import Finnhub
from engine.store import Store

from .test_account import opened
from .test_run import dump
from .test_sources import make

DAY, NOW = "2026-01-06", datetime(2026, 1, 6, 12, 41, tzinfo=cal.ET)
quiet = lambda *a: None


class Quotes:
    def __init__(self, moves, at=NOW, why=None):
        self.moves, self.at, self.why, self.asked = moves, at, why, []

    def ready(self):
        return self.why

    def quote(self, q):
        self.asked.append(q)
        return dict(move=self.moves[q], at=self.at) if q in self.moves else None


@pytest.fixture
def held(cfg, home):
    """An account that holds AAA and BBB since yesterday, and orders CCC for today."""
    acc, px = opened(cfg)
    acc["opened"] = "2026-01-05"
    s = Store()
    s.set("accounts", {"short": acc})
    s.set("quotes", {q: dict(c=x) for q, x in px.items()})
    s.set("last_day", "2026-01-05")
    s.put("companies", [dict(sym="AAA", name="Aaa Inc")])
    s.put("orders", [dict(id="1", mode="short", sleeve="short", sym="CCC", side="buy", fill_day=DAY, status="open", body="{}"), dict(id="2", mode="short", sleeve="short", sym="DDD", side="buy", fill_day="2026-01-07", status="open", body="{}")])
    s.commit()
    return s, acc


def test_the_sum_is_right_and_missing_stays_missing(held):
    s, acc = held
    h = acc["halves"]["short"]
    q = Quotes({"SPY": .01, "AAA": .05, "CCC": -.02})
    assert midday.look(s, NOW, q, quiet) is None
    x = s.get("midday")
    m = x["modes"]["short"]
    assert m["change"] == pytest.approx(h["pos"]["AAA"]["n"] * 100 * .05 + h["fund"] * 400 * .01, abs=.01)
    assert m["fund"] == pytest.approx(acc["bench"] * 400 * .01, abs=.01) and m["missing"] == ["BBB"]
    assert [(r["sym"], r["move"]) for r in m["buying"]] == [("CCC", -.02)] and x["at"] == "2026-01-06T12:41"
    assert not x["modes"]["long"]["opened"] and x["modes"]["long"]["change"] is None and "DDD" not in q.asked


def test_it_changes_nothing_but_the_picture(held):
    s, _ = held
    before, files = dump(s), ledger.files()
    midday.look(s, NOW, Quotes({"SPY": .01, "AAA": .05}), quiet)
    s.db.execute("DELETE FROM state WHERE key='midday'")
    assert dump(s) == before and ledger.files() == files


@pytest.mark.parametrize("now, last, quotes, word", [
    (NOW.replace(hour=9, minute=31), "2026-01-05", Quotes({"SPY": .01}), "isn't open"), (NOW.replace(day=10), "2026-01-09", Quotes({"SPY": .01}), "isn't open"),
    (NOW, "2026-01-02", Quotes({"SPY": .01}), "isn't in the record"), (NOW, "2026-01-05", Quotes({}), "no price"), (NOW, "2026-01-05", Quotes({"SPY": .01}, at=NOW.replace(day=5)), "no price"),
    (NOW, "2026-01-05", Quotes({"SPY": .01}, why="No key yet"), "No key")])
def test_when_it_cannot_know_it_says_so(held, now, last, quotes, word):
    s, _ = held
    s.set("last_day", last)
    assert word in midday.look(s, now, quotes, quiet) and s.get("midday") is None


def test_the_morning_replaces_it(held):
    s, _ = held
    midday.look(s, NOW, Quotes({"SPY": .01}), quiet)
    assert appdata.today(s, dict(data_day="2026-01-05"))["day"] == DAY
    assert appdata.today(s, dict(data_day=DAY)) is None


def test_a_quote_is_measured_against_yesterday(cfg, home, monkeypatch):
    monkeypatch.setenv("FINNHUB_API_KEY", "k-123")
    s, web = make(Finnhub, cfg, {"symbol=AAA": dict(c=102.0, pc=100.0, t=int(NOW.timestamp())), "symbol=NONE": dict(c=0, pc=0, t=0)})
    x = s.quote("AAA")
    assert x["move"] == pytest.approx(.02) and x["at"] == NOW and s.quote("NONE") is None
    assert "k-123" not in str(web.calls[0].url)
