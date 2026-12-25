"""Trading at a minute of its own, the emergency sale at any hour, and an hourly graph that is exact."""
import json
import zlib
from datetime import datetime, timedelta

import numpy as np
import pytest

from engine import account, appdata, cal, daytime, demo, ledger, load, page, tour
from engine.run import Engine
from engine.sources import Finnhub
from engine.sources.base import Down
from engine.store import Store

from .test_account import opened, total
from .test_run import dump
from .test_sources import make

DAY, NOW = "2026-01-06", datetime(2026, 1, 6, 12, 41, tzinfo=cal.ET)
quiet = lambda *a: None
CLOSE = dict(AAA=100., BBB=50., SPY=400., CCC=20., DDD=10., EEE=30.)


class Quotes:
    """moves: {stock: change since yesterday's close}."""

    def __init__(self, moves, at=NOW, why=None, old=()):
        self.moves, self.at, self.why, self.old, self.asked = moves, at, why, old, []

    def ready(self):
        return self.why

    def quote(self, q):
        self.asked.append(q)
        if q == "DOWN":
            raise Down("no answer")
        return dict(price=round(CLOSE[q] * (1 + self.moves[q]), 4), before=CLOSE[q], at=self.at - timedelta(minutes=40) if q in self.old else self.at) if q in self.moves else None


def go(s, cfg, q, now=NOW):
    q.at = now if q.at == NOW else q.at
    return daytime.visit(s, cfg, now, q, quiet)


def an_order(q, day=DAY, side="buy", **more):
    o = dict(id=q if side == "buy" else f"{q}-sell", mode="short", half="short", sym=q, side=side, weight=.2, usd=4000., part=1. if side == "sell" else 0, ref=CLOSE.get(q, 1.), fill_day=day, status="open")
    o |= dict(skip=round(CLOSE.get(q, 1.) * 1.02, 2)) if side == "buy" else {}
    o |= more
    return dict(id=o["id"], mode=o["mode"], sleeve=o["half"], sym=q, side=side, fill_day=day, status="open", body=json.dumps(o))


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


def body(s, q):
    return json.loads(s.rows("SELECT body FROM orders WHERE id=?", (q,))[0][0])


def last(s, mode="short"):
    return daytime.points(DAY)[-1][mode]


# ---- exact ------------------------------------------------------------------------------------------------------
class Tape:
    """Live prices for the made-up world: somewhere between the day's real low and high, and the real close at the end."""

    def __init__(self, s):
        self.s, self.now = s, None

    def ready(self):
        return None

    def quote(self, q):
        d, end = str(self.now.date()), daytime.late(self.now)
        r = self.s.rows("SELECT l, h, c FROM prices WHERE sym=? AND day=?", (q, d))
        if not r:
            return None
        lo, hi, c = r[0]
        return dict(price=c if end else lo + (hi - lo) * (zlib.crc32(f"{q}{d}{self.now.hour}".encode()) % 100) / 100, before=0., at=min(self.now, self.now.replace(hour=16, minute=0)))


def test_the_last_point_of_the_day_is_the_official_result_to_the_cent(cfg, home):
    """Three weeks of whole days through the real engine: decisions, rebalancing, dividends, sales and buys at different hours."""
    w, s = demo.World(n=90, years=3.4), Store()
    w.fill(s)
    s.put("actions", [dict(sym=q, day=d, kind="dividend", value=.4, src="demo") for d in ("2026-10-07", "2026-10-14") for q in [*w.syms, "SPY"]])
    m = load.market(s, cfg, w.days[-1], keep=w.syms, rows=5000)
    tape, sides, paid, days, walks, owned, same = Tape(s), [], 0, 0, [], {}, 0
    for morning in demo.mornings("2026-09-28", "2026-10-20"):
        Engine(s, cfg, morning, demo.DemoGather(s), say=quiet, market=m).run()
        for k, rows in owned.items():                                    # what each stock did for it: the last look of a day against the next morning
            real = {}
            for h in appdata.build(s, cfg, morning)["modes"][k]["holdings"]:
                real[h["sym"]] = np.add(real.get(h["sym"], (0, 0, 0, 0)), (h["put"], h["made"], h["fund_made"], h["usd"]))
            assert rows.keys() == real.keys() and all(rows[q] == pytest.approx(tuple(real[q]), abs=.021) for q in rows), (morning, k)
            same += len(rows)
        owned = {}
        day = cal.fill_day(morning)
        if str(day) > "2026-10-19" or morning.weekday() == 5 and day.weekday() != 0:
            continue
        s.set("ahead", [list(r) for r in s.rows("SELECT day, sym, kind, value FROM actions WHERE day=?", (str(day),))])
        for hour in (9, 10, 11, 15, 16):
            tape.now = datetime(day.year, day.month, day.day, hour, 46, tzinfo=cal.ET)
            why, got = daytime.visit(s, cfg, tape.now, tape, quiet)
            assert why is None
            if day.weekday() == 0 and hour in (9, 10, 16):               # the page a person would open at that hour, with the engine's own numbers
                file = page.build(appdata.build(s, cfg, tape.now))[0]
                walks.append(tour.walk(file))
        owned = {k: {r["sym"]: (r["put"], r["made"], r["fund_made"], r["worth"]) for r in x["stocks"] if r["held"]} for k, x in s.get("today")["modes"].items()}
        held = {q for a in s.get("accounts").values() for h in a["halves"].values() for q in h["pos"]}
        paid += any(q in held | {"SPY"} for _, q, _, _ in s.get("ahead"))
    marks = {k: [json.loads(b) | dict(day=d) for d, b in s.rows("SELECT day, body FROM marks WHERE mode=? ORDER BY day", (k,))] for k in ("long", "short")}
    for k, line in appdata.hours(marks).items():
        for d in line:
            if d["real"]:
                p = d["pts"][-1]
                assert p["end"] and p["miss"] == 0 and [p["v"], p["b"]] == pytest.approx(d["real"], abs=.011), (k, d["day"])
                assert p["c"] == pytest.approx(p["v"] - next((r["value"] for r in reversed(marks[k]) if r["day"] < d["day"]), 20000), abs=.011)
                sides += [t["side"] for x in d["pts"] for t in x["did"]]
                days += 1
    orders = [json.loads(b) for b, in s.rows("SELECT body FROM orders WHERE status='filled'")]
    assert days > 20 and same > 100 and paid and {"buy", "sell"} <= set(sides) and len(sides) == len([o for o in orders if o["filled"] <= "2026-10-19"]) and all(o["timed"]["at"][:10] == o["filled"] for o in orders if o["filled"] <= "2026-10-19")
    assert not ledger.verify(s) and not [e for e in s.get("events") if e["kind"] == "price"]
    assert len(walks) >= 6 and (tour.browser() is None or all(w[0] == [] and w[1] > 15 for w in walks)), walks


def test_a_dividend_and_a_split_do_not_look_like_a_fall(held, cfg):
    s, acc = held
    s.set("ahead", [[DAY, "AAA", "split", 2.0], [DAY, "BBB", "dividend", 1.0], [DAY, "CCC", "split", 2.0], ["2026-01-07", "BBB", "split", 9.0]])
    q = Quotes({"SPY": 0., "AAA": -.5, "BBB": -.02, "CCC": -.5})                    # exactly what the split and the dividend take off
    go(s, cfg, q, NOW.replace(hour=9, minute=50))
    assert last(s)["c"] == pytest.approx(0, abs=.01) and all(abs(r["move"]) < 1e-9 for r in s.get("today")["modes"]["short"]["stocks"])
    assert not s.get("today")["modes"]["short"]["waiting"][0]["high"]
    go(s, cfg, Quotes({"SPY": 0., "AAA": -.5, "BBB": -.02, "CCC": -.48}))           # half of 20.40 is the limit now, so 10.40 is too much
    assert "timed" not in body(s, "CCC") and s.get("today")["modes"]["short"]["waiting"][0]["high"]


def test_the_sum_is_right_and_missing_stays_missing(held, cfg):
    s, acc = held
    h = acc["halves"]["short"]
    q = Quotes({"SPY": .01, "AAA": .05, "CCC": -.02})
    assert go(s, cfg, q, NOW.replace(hour=10, minute=5)) == (None, [])               # too early to trade, so this is only a look
    x, p = s.get("today")["modes"]["short"], last(s)
    assert p["c"] == pytest.approx(h["pos"]["AAA"]["n"] * 100 * .05 + h["fund"] * 400 * .01, abs=.01) and p["v"] == pytest.approx(total(acc, CLOSE) + p["c"], abs=.01)
    assert p["f"] == pytest.approx(acc["bench"] * 400 * .01, abs=.01) and x["missing"] == ["BBB"] and p["miss"] == 1
    assert [(r["sym"], r["side"], r["price"]) for r in x["waiting"]] == [("CCC", "buy", 19.6)] and x["stocks"][0]["name"] == "Aaa Inc" and x["stocks"][0]["usd"] == pytest.approx(200, abs=.3)
    assert "DDD" not in q.asked and len(q.asked) == len(set(q.asked)) and s.get("today")["modes"]["long"] == dict(waiting=[])


def test_a_look_changes_nothing_but_the_picture(held, cfg):
    s, _ = held
    before, files = dump(s), ledger.files()
    go(s, cfg, Quotes({"SPY": .01, "AAA": .05, "CCC": .5}))                   # CCC is far above its limit, so it isn't bought
    s.db.execute("DELETE FROM state WHERE key='today'")
    assert dump(s) == before and ledger.files() == files


# ---- buying and selling --------------------------------------------------------------------------------------------
def test_it_trades_once_at_the_price_of_that_minute_and_writes_it_down(held, cfg):
    s, _ = held
    s.put("orders", [an_order("BBB", side="sell")])
    why, got = go(s, cfg, Quotes({"SPY": .01, "CCC": .015, "BBB": .1}))
    buy, sell = dict(at=f"{DAY}T12:41", price=20.3, spy=404.), dict(at=f"{DAY}T12:41", price=55., spy=404.)
    assert why is None and [o["sym"] for o in got] == ["BBB", "CCC"] and body(s, "CCC")["timed"] == buy and body(s, "BBB-sell")["timed"] == sell
    line = ledger.read(ledger.files()[-1])
    assert line["traded"] == [dict(order="BBB-sell", mode="short", side="sell", sym="BBB", **sell), dict(order="CCC", mode="short", side="buy", sym="CCC", **buy)] and not ledger.verify(s)
    did = last(s)["did"]
    assert [(t["side"], t["sym"], t["price"]) for t in did] == [("sell", "BBB", 55.), ("buy", "CCC", 20.3)] and did[0]["gain"] == pytest.approx(55 * .999 / 50.05 - 1, abs=1e-3)
    assert go(s, cfg, Quotes({"SPY": .03, "CCC": -.05}), NOW + timedelta(hours=1)) == (None, []) and body(s, "CCC")["timed"] == buy and len(ledger.files()) == 1
    assert last(s)["did"] == [] and [r["sym"] for r in s.get("today")["modes"]["short"]["stocks"] if not r["held"]] == ["BBB"]


def test_a_missing_or_old_price_trades_nothing(held, cfg):
    s, _ = held
    s.put("orders", [an_order("DOWN")])
    for q in (Quotes({"SPY": .01}), Quotes({"CCC": .01}), Quotes({"SPY": .01, "CCC": .01}, at=NOW - timedelta(minutes=40)), Quotes({"SPY": .01, "CCC": .01}, old=["CCC"])):
        assert go(s, cfg, q)[1] == [] and "timed" not in body(s, "CCC") and not ledger.files()
    assert [o["sym"] for o in go(s, cfg, Quotes({"SPY": .01, "CCC": .01}))[1]] == ["CCC"]            # one source error doesn't stop the rest


def test_a_buy_waits_for_the_sale_that_pays_for_it(held, cfg):
    s, _ = held
    s.put("orders", [an_order("BBB", side="sell")])
    assert go(s, cfg, Quotes({"SPY": 0., "CCC": 0., "BBB": 0.}, old=["BBB"]))[1] == []
    got = go(s, cfg, Quotes({"SPY": 0., "CCC": 0., "BBB": 0.}, old=["BBB"]), NOW.replace(hour=15, minute=46))[1]
    assert [o["sym"] for o in got if o.get("timed")] == ["CCC"] and body(s, "BBB-sell")["waits"] == DAY             # the last visit doesn't wait any longer


def test_the_last_visit_settles_the_day(held, cfg):
    """What wasn't bought isn't bought at some average later, and what wasn't sold waits. So the closing point is final."""
    s, acc = held
    s.put("orders", [an_order("EEE"), an_order("BBB", side="sell")])
    go(s, cfg, Quotes({"SPY": 0., "CCC": .5}), NOW.replace(hour=15, minute=46))
    assert (body(s, "CCC")["lapsed"], body(s, "CCC")["saw"], body(s, "EEE")["lapsed"]) == ("above the skip price", 30., "not filled")
    assert [x["why"] for x in ledger.read(ledger.files()[-1])["left"]] == ["waits for tomorrow", "above the skip price", "not filled"]
    mine = [body(s, q) for q in ("CCC", "EEE", "BBB-sell")]
    out = account.fill(acc, mine, {}, CLOSE, CLOSE, cfg, DAY)
    assert [(o["sym"], x) for o, x, _, _ in out] == [("BBB", "open"), ("CCC", "above the skip price"), ("EEE", "not filled")] and "BBB" in acc["halves"]["short"]["pos"]
    assert account.fill(acc, mine[2:], {}, CLOSE, CLOSE, cfg, "2026-01-07")[0][1] == "filled"


def test_nothing_trades_after_the_close(held, cfg):
    s, _ = held
    t = NOW.replace(hour=16, minute=30)
    assert go(s, cfg, Quotes({"SPY": .01, "CCC": .01}, at=NOW.replace(hour=16, minute=0)), t)[1] == [] and "timed" not in body(s, "CCC") and daytime.points(DAY)[-1]["closed"]


# ---- the emergency sale ----------------------------------------------------------------------------------------------
@pytest.fixture
def two(cfg, home):
    """A long-term account in which both halves hold AAA."""
    s, acc = Store(), account.new_account("long", 20000)
    first = [dict(id=h, half=h, sym="AAA", side="buy", weight=.1, part=0, ref=100.) for h in ("rider", "analysts")]
    account.fill(acc, first, {"cash": {}}, CLOSE, CLOSE, cfg, "2026-01-05")
    s.set("accounts", dict(long=acc)), s.set("quotes", {q: dict(c=x) for q, x in CLOSE.items()}), s.set("last_day", "2026-01-05")
    return s, acc


def test_a_stock_that_falls_apart_is_sold_at_any_hour(two, cfg):
    s, acc = two
    s.put("orders", [an_order("AAA", mode="long", half="analysts")])                                    # it was about to buy more of it
    early = NOW.replace(hour=9, minute=46)
    assert go(s, cfg, Quotes({"SPY": 0., "AAA": -.24}), early)[1] == []
    got = go(s, cfg, Quotes({"SPY": 0., "AAA": -.26}), early.replace(minute=56))[1]
    assert [(o["half"], o["side"], o["part"], o["timed"]["price"]) for o in got] == [("analysts", "sell", 1., 74.)]                  # the Rider keeps his: early exits made that worse
    assert go(s, cfg, Quotes({"SPY": 0., "AAA": -.3}))[1][0].get("lapsed") and len(s.rows("SELECT 1 FROM orders WHERE side='sell'")) == 1
    entry = ledger.read(ledger.files()[0])
    assert entry["orders"][0]["reason"] == "emergency" and entry["traded"][0]["price"] == 74. and s.get("events")[-1]["kind"] == "emergency"
    t = appdata.tickets([json.loads(b) for b, in s.rows("SELECT body FROM orders WHERE side='sell'")], cfg)[0]
    assert t["id"].endswith("|live") and t["part"] == .5 and t["ai"] == dict(status="open", price=74., at=f"{DAY}T09:56") and t["day"] == DAY
    h = daytime.points(DAY)[-1]["long"]
    n, fund = acc["halves"]["analysts"]["pos"]["AAA"]["n"], sum(x["fund"] for x in acc["halves"].values())
    assert h["v"] == pytest.approx(n * 70 + n * 74 * .999 * .9999 + fund * 400, abs=.02)


def test_a_split_is_no_emergency(two, cfg):
    s, _ = two
    s.set("ahead", [[DAY, "AAA", "split", 2.0]])
    assert go(s, cfg, Quotes({"SPY": 0., "AAA": -.5}))[1] == [] and last(s, "long")["c"] == 0


# ---- when it can't ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("now, day, quotes, word", [
    (NOW.replace(hour=9, minute=31), "2026-01-05", Quotes({"SPY": .01}), "isn't open"), (NOW.replace(hour=21), "2026-01-05", Quotes({"SPY": .01}), "isn't open"),
    (NOW.replace(day=10), "2026-01-09", Quotes({"SPY": .01}), "isn't open"), (NOW, "2026-01-02", Quotes({"SPY": .01}), "isn't in the record"), (NOW, "2026-01-05", Quotes({}), "no price"),
    (NOW, "2026-01-05", Quotes({"SPY": .01}, at=NOW.replace(day=5)), "no price"), (NOW, "2026-01-05", Quotes({"SPY": .01}, why="No key yet"), "No key")])
def test_when_it_cannot_know_it_says_so(held, cfg, now, day, quotes, word):
    s, _ = held
    s.set("last_day", day)
    why, got = go(s, cfg, quotes, now)
    assert word in why and got == [] and s.get("today") is None


def test_the_line_grows_all_day_and_stays(held, cfg):
    s, _ = held
    daytime.hours_file().write_text(json.dumps(dict(days=[dict(day="2026-01-05", length=390, rough=True, points=[dict(m=390, at="2026-01-05T16:46", closed=True)])])))
    for h, m, move in ((9, 46, .001), (10, 46, .002), (15, 46, .003), (16, 46, .004), (17, 46, .005)):
        t = NOW.replace(hour=h, minute=m)
        go(s, cfg, Quotes({"SPY": move, "CCC": .5}, at=min(t, NOW.replace(hour=16, minute=0))), t)
    assert [p["m"] for p in daytime.points(DAY)] == [16, 76, 376, 390] and [p["closed"] for p in daytime.points(DAY)] == [False] * 3 + [True]               # one look after the close, and no more
    assert "already on the page" in go(s, cfg, Quotes({"SPY": .01}), NOW.replace(hour=18))[0]
    old, new = daytime.hours()
    assert old["rough"] and "rough" not in new and appdata.hours(dict(short=[dict(day=DAY, value=1.234, bench=2.)]))["short"][0]["real"] == [1.23, 2.]
    assert daytime.merge([old], [new]) == [old, new] == daytime.merge([old, new], [old, dict(new, points=new["points"][:2])])


def test_the_morning_replaces_it(held, cfg):
    s, _ = held
    go(s, cfg, Quotes({"SPY": .01}))
    assert appdata.today(s, dict(data_day="2026-01-05"))["day"] == DAY and appdata.today(s, dict(data_day=DAY)) is None


# ---- the account ----------------------------------------------------------------------------------------------------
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


@pytest.mark.parametrize("side, price, spy, good", [("buy", 19., 404., True), ("sell", 19., 404., True), ("buy", 18.7, 404., False), ("sell", 19., 440., False)])
def test_a_price_that_was_never_real_is_refused(held, cfg, side, price, spy, good):
    s, _ = held
    s.put("prices", [dict(sym="CCC", day=DAY, o=20, h=21, l=18.95, c=20, v=1e6, vw=20.0, src="massive"), dict(sym="SPY", day=DAY, o=400, h=406, l=399, c=402, v=1e8, vw=402.0, src="massive")])
    e = Engine(s, cfg, NOW + timedelta(days=1), None, quiet)
    o = dict(sym="CCC", side=side, timed=dict(at=f"{DAY}T10:46", price=price, spy=spy))
    e.check_price(o, DAY, {"CCC": 20.0, "SPY": 402.0})
    assert ("timed" in o) == good == ("refused" not in o)
    if good:
        assert o["edge"] == pytest.approx((1 - (19 / 20) / (404 / 402)) * (1 if side == "buy" else -1), abs=1e-6)
    else:
        assert "doesn't fit" in e.events[0]["text"]


def test_a_quote_has_the_minute_it_happened(cfg, home, monkeypatch):
    monkeypatch.setenv("FINNHUB_API_KEY", "k-123")
    s, web = make(Finnhub, cfg, {"symbol=AAA": dict(c=102.0, pc=100.0, t=int(NOW.timestamp())), "symbol=NONE": dict(c=0, pc=0, t=0)})
    assert s.quote("AAA") == dict(price=102.0, before=100.0, at=NOW) and s.quote("NONE") is None
    assert "k-123" not in str(web.calls[0].url)


def test_the_status_says_how_exact_the_graph_was(held, cfg, capsys):
    from engine import cli
    s, _ = held
    s.put("marks", [dict(mode="short", day=DAY, body=json.dumps(dict(value=20010.5, bench=20020., ai=100.05, fund=100.1)))]), s.commit()
    point = lambda v, b: dict(v=v, b=b, c=0, f=0, miss=0, did=[])
    daytime.hours_file().write_text(json.dumps(dict(days=[dict(day=DAY, length=390, points=[dict(m=390, at=f"{DAY}T16:46", closed=True, short=point(20010.25, 20020.))])])))
    cli.cmd_status(None)
    out = capsys.readouterr().out
    assert "AI $20,010.50, same money in the S&P 500 fund $20,020.00" in out and "$0.25 away from the official value, and $0.00 for the fund" in out and "Orders: 2 open" in out
