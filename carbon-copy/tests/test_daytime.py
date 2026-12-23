"""Buying at a moment of its own, and the rough look that is only for the eyes."""
import json
from datetime import datetime, timedelta

import pytest

from engine import account, appdata, cal, daytime, ledger
from engine.run import Engine
from engine.sources import Finnhub
from engine.sources.base import Down
from engine.store import Store

from .test_account import opened, total
from .test_run import dump
from .test_sources import make

DAY, NOW = "2026-01-06", datetime(2026, 1, 6, 12, 41, tzinfo=cal.ET)
quiet = lambda *a: None


class Quotes:
    """moves: {stock: change since yesterday's close}. The closes are 100, 50, 400 and 20."""

    def __init__(self, moves, at=NOW, why=None, mids={}):
        self.moves, self.at, self.why, self.mids, self.asked = moves, at, why, mids, []

    def ready(self):
        return self.why

    def quote(self, q):
        self.asked.append(q)
        if q == "DOWN":
            raise Down("no answer")
        p = round(CLOSE[q] * (1 + self.moves[q]), 4) if q in self.moves else None
        return dict(price=p, mid=self.mids.get(q, p), move=self.moves[q], at=self.at) if q in self.moves else None


CLOSE = dict(AAA=100., BBB=50., SPY=400., CCC=20., DDD=10.)


def go(s, cfg, q, now=NOW):
    q.at = now if q.at == NOW else q.at
    return daytime.visit(s, cfg, now, q, quiet)


def an_order(q, day=DAY, **more):
    o = dict(id=q, mode="short", half="short", sym=q, side="buy", weight=.2, usd=4000., part=0, ref=CLOSE.get(q, 1.), skip=round(CLOSE.get(q, 1.) * 1.02, 2), fill_day=day, status="open", **more)
    return dict(id=q, mode="short", sleeve="short", sym=q, side="buy", fill_day=day, status="open", body=json.dumps(o))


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
    s.put("orders", [an_order("CCC"), an_order("DDD", "2026-01-07")])
    s.commit()
    return s, acc


@pytest.fixture(autouse=True)
def on(cfg):
    cfg["daytime"]["starts"] = "2026-01-06"


def test_orders_from_before_the_new_rule_keep_the_old_one(held, cfg):
    s, _ = held
    cfg["daytime"]["starts"] = "2026-01-07"
    assert go(s, cfg, Quotes({"SPY": .01, "CCC": .01}))[1] == [] and not ledger.files() and s.get("today")


def body(s, q):
    return json.loads(s.rows("SELECT body FROM orders WHERE id=?", (q,))[0][0])


def test_the_sum_is_right_and_missing_stays_missing(held, cfg):
    s, acc = held
    h = acc["halves"]["short"]
    q = Quotes({"SPY": .01, "AAA": .05, "CCC": -.02})
    early = NOW.replace(hour=10, minute=5)                                    # too early to buy, so this is only a look
    assert go(s, cfg, q, early) == (None, [])
    x = s.get("today")
    m = x["modes"]["short"]
    assert m["change"] == pytest.approx(h["pos"]["AAA"]["n"] * 100 * .05 + h["fund"] * 400 * .01, abs=.01)
    assert m["fund"] == pytest.approx(acc["bench"] * 400 * .01, abs=.01) and m["missing"] == ["BBB"]
    assert [(r["sym"], r["move"], r["got"]) for r in m["buying"]] == [("CCC", -.02, None)] and x["at"] == "2026-01-06T10:05"
    assert not x["modes"]["long"]["opened"] and "change" not in x["modes"]["long"] and "DDD" not in q.asked and len(q.asked) == len(set(q.asked))


def test_a_look_changes_nothing_but_the_picture(held, cfg):
    s, _ = held
    before, files = dump(s), ledger.files()
    go(s, cfg, Quotes({"SPY": .01, "AAA": .05, "CCC": .5}))                   # CCC is far above its limit, so it isn't bought
    assert s.get("today")["modes"]["short"]["buying"][0]["high"]
    s.db.execute("DELETE FROM state WHERE key='today'")
    assert dump(s) == before and ledger.files() == files


def test_it_buys_once_at_the_price_of_that_minute_and_writes_it_down(held, cfg):
    s, _ = held
    why, got = go(s, cfg, Quotes({"SPY": .01, "CCC": .015}))
    want = dict(at="2026-01-06T12:41", price=20.3, spy=404.)
    assert why is None and [o["sym"] for o in got] == ["CCC"] and body(s, "CCC")["timed"] == want
    line = ledger.read(ledger.files()[-1])
    assert line["bought"] == [dict(order="CCC", mode="short", sym="CCC", **want)] and not ledger.verify(s)
    later = NOW + timedelta(hours=1)
    assert go(s, cfg, Quotes({"SPY": .03, "CCC": -.05}), later) == (None, []) and body(s, "CCC")["timed"] == want and len(ledger.files()) == 1
    r, h = s.get("today")["modes"]["short"], s.get("accounts")["short"]["halves"]["short"]
    assert r["buying"][0]["since"] == pytest.approx(19 / 20.3 - 1, abs=1e-6)
    usd = .2 * total(s.get("accounts")["short"], dict(AAA=100., BBB=50., SPY=400.))                    # a fifth of the account left the fund at 404 and went into CCC at 20.30
    want = (h["fund"] - (usd - h["cash"]) / .9999 / 404) * 412 + usd / (20.3 * 1.001) * 19 - h["cash"] - h["fund"] * 400
    assert r["change"] == pytest.approx(want, abs=.02) and [p[0] for p in r["line"]] == [191, 251]


def test_a_missing_or_old_price_buys_nothing(held, cfg):
    s, _ = held
    s.put("orders", [an_order("DOWN")])
    for q in (Quotes({"SPY": .01}), Quotes({"CCC": .01}), Quotes({"SPY": .01, "CCC": .01}, at=NOW - timedelta(minutes=40))):
        assert go(s, cfg, q)[1] == [] and "timed" not in body(s, "CCC") and not ledger.files()
    assert [o["sym"] for o in go(s, cfg, Quotes({"SPY": .01, "CCC": .01}))[1]] == ["CCC"]            # one source error doesn't stop the rest


@pytest.mark.parametrize("now, last, quotes, word", [
    (NOW.replace(hour=9, minute=31), "2026-01-05", Quotes({"SPY": .01}), "isn't open"), (NOW.replace(hour=21), "2026-01-05", Quotes({"SPY": .01}), "isn't open"),
    (NOW.replace(day=10), "2026-01-09", Quotes({"SPY": .01}), "isn't open"), (NOW, "2026-01-02", Quotes({"SPY": .01}), "isn't in the record"), (NOW, "2026-01-05", Quotes({}), "no price"),
    (NOW, "2026-01-05", Quotes({"SPY": .01}, at=NOW.replace(day=5)), "no price"), (NOW, "2026-01-05", Quotes({"SPY": .01}, why="No key yet"), "No key")])
def test_when_it_cannot_know_it_says_so(held, cfg, now, last, quotes, word):
    s, _ = held
    s.set("last_day", last)
    why, got = go(s, cfg, quotes, now)
    assert word in why and got == [] and s.get("today") is None


def test_the_first_day_is_a_rough_guess_until_the_real_average_is_out(cfg, home):
    """The same sum as the official morning, with a guess of the day's average as the price paid."""
    s, cost = Store(), cfg["account"]["cost_per_side"]
    cfg["daytime"]["starts"] = "2026-01-07"
    s.set("accounts", {k: account.new_account(k, 20000) for k in ("long", "short")})
    s.set("quotes", {q: dict(c=x) for q, x in CLOSE.items()})
    s.set("last_day", "2026-01-05")
    s.set("plan:short", dict(fill_day=DAY, cash={}, share=None))
    s.put("orders", [an_order("AAA"), an_order("BBB"), dict(an_order("CCC"), mode="long", body=an_order("CCC")["body"].replace("short", "long"))])
    before = dump(s)
    go(s, cfg, Quotes({"SPY": .01, "AAA": .05, "BBB": -.02}, mids=dict(SPY=402., AAA=101.)))
    m, x = s.get("today")["modes"]["short"], s.get("today")["modes"]["long"]
    want = 4000 / (101 * (1 + cost)) * 105 + 4000 / (49 * (1 + cost)) * 49 + 12000 * .9999 / 402 * 404 - 20000
    assert m["change"] == pytest.approx(want, abs=.02) and m["fund"] == pytest.approx(20000 * .9999 / 402 * 404 - 20000, abs=.02) and m["guess"] == 2 and not m["opened"]
    assert "change" not in x and x["line"] == []                               # the long account has no plan for today, so it doesn't start
    s.db.execute("DELETE FROM state WHERE key='today'")
    assert dump(s) == before and not ledger.files()


def test_the_line_grows_all_day_and_ends_at_the_close(held, cfg):
    s, _ = held
    for h, m, move in ((9, 46, .001), (10, 46, .002), (15, 46, .003), (16, 46, .004), (17, 46, .005)):
        t = NOW.replace(hour=h, minute=m)
        go(s, cfg, Quotes({"SPY": move, "CCC": .5}, at=min(t, NOW.replace(hour=16, minute=0))), t)
    x = s.get("today")
    assert [p[0] for p in x["modes"]["short"]["line"]] == [16, 76, 376, 390] and x["closed"] and x["spy"] == .004               # one look after the close, and no more
    assert "already on the page" in go(s, cfg, Quotes({"SPY": .01}), NOW.replace(hour=18))[0]
    assert daytime.line("2026-01-06") and daytime.line("2026-01-07") == []


def test_nothing_is_bought_after_the_close(held, cfg):
    s, _ = held
    t = NOW.replace(hour=16, minute=30)
    assert go(s, cfg, Quotes({"SPY": .01, "CCC": .01}, at=NOW.replace(hour=16, minute=0)), t)[1] == [] and "timed" not in body(s, "CCC") and s.get("today")["modes"]["short"]["guess"] == 1


def test_the_morning_replaces_it(held, cfg):
    s, _ = held
    go(s, cfg, Quotes({"SPY": .01}))
    assert appdata.today(s, dict(data_day="2026-01-05"))["day"] == DAY and appdata.today(s, dict(data_day=DAY)) is None


def test_the_account_pays_the_price_of_that_minute(cfg):
    """The stock and the fund that is sold for it both change hands at the same moment."""
    acc, px = opened(cfg)
    px = {**px, "CCC": 20., "SPY": 400.}
    o = json.loads(an_order("CCC")["body"]) | dict(timed=dict(at=f"{DAY}T10:46", price=19., spy=404.))
    was, fund = total(acc, px), acc["halves"]["short"]["fund"]
    _, status, price, usd = account.fill(acc, [o], {}, {**px, "CCC": 20.5, "SPY": 402.}, px, cfg, DAY)[0]
    p = acc["halves"]["short"]["pos"]["CCC"]
    assert (status, price, p["spy"]) == ("filled", 19., 404.) and usd == pytest.approx(.2 * was) and p["n"] == pytest.approx(usd / (19 * 1.001))
    assert fund - acc["halves"]["short"]["fund"] == pytest.approx((usd / .9999 - 0) / 404, rel=1e-6)


@pytest.mark.parametrize("price, spy, good", [(19., 404., True), (18.7, 404., False), (19., 440., False)])
def test_a_price_that_was_never_real_is_refused(held, cfg, price, spy, good):
    s, _ = held
    s.put("prices", [dict(sym="CCC", day=DAY, o=20, h=21, l=18.95, c=20, v=1e6, vw=20.0, src="massive"), dict(sym="SPY", day=DAY, o=400, h=406, l=399, c=402, v=1e8, vw=402.0, src="massive")])
    e = Engine(s, cfg, NOW + timedelta(days=1), None, quiet)
    o = dict(sym="CCC", timed=dict(at=f"{DAY}T10:46", price=price, spy=spy))
    e.check_price(o, DAY, {"CCC": 20.0, "SPY": 402.0})
    assert ("timed" in o) == good == ("refused" not in o)
    if good:
        assert o["edge"] == pytest.approx(1 - (19 / 20) / (404 / 402), abs=1e-6)
    else:
        assert "doesn't fit" in e.events[0]["text"]


def test_a_quote_is_measured_against_yesterday(cfg, home, monkeypatch):
    monkeypatch.setenv("FINNHUB_API_KEY", "k-123")
    s, web = make(Finnhub, cfg, {"symbol=AAA": dict(c=102.0, pc=100.0, t=int(NOW.timestamp())), "symbol=NONE": dict(c=0, pc=0, t=0)})
    x = s.quote("AAA")
    assert x["move"] == pytest.approx(.02) and x["price"] == 102 and x["at"] == NOW and s.quote("NONE") is None
    assert "k-123" not in str(web.calls[0].url)
