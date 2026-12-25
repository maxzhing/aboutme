"""The third practice account, which does nothing but special offers: made-up stocks, results worked out by hand, and the same results as the two tested rules."""
import itertools
import json
import os
import re
from datetime import date, datetime

import numpy as np
import pytest

from engine import appdata, cal, cli, config, lab_guess, lab_offers, lab_swaps, ledger, offers, special
from engine.store import Store

DAYS = [str(d) for d in cal.range_days(date(2025, 1, 2), date(2025, 12, 31))]
AT = {d: i for i, d in enumerate(DAYS)}
OFFER = dict(id="x", kind="range", company="Snack Co.", sym="SNCK", new=None, daughter=None, filed="2025-03-03", planned="2025-04-01", end="2025-04-01", morning=False, moved=[], repriced=[], raised=[], first=True,
             low=10.0, high=11.0, dollar=None, limit=None, ratio=None, ratio_day=None, per=1.0, part=None, value=None, value_day=None, off=None, paid=10.8, many=False, url="", book=None)
SWAP = OFFER | dict(kind="swap", company="Big Tools Inc.", sym="BIG", new="LTL", daughter="Little Tools", low=None, high=None, paid=None, dollar=1.08, limit=4.5, ratio=4.3, ratio_day="2025-03-31")
FEE, FUND = 1.001, .9999                                                # what a trade costs, and what is left after a trade of the fund
COUNT = itertools.count()


def told(o, day):
    """An offer as its papers told it by the morning of a day."""
    o = dict(o, moved=[m for m in o["moved"] if m[0] < day], repriced=[r for r in o["repriced"] if r[0] < day], off=o["off"] if o["off"] and o["off"] < day else None)
    o["end"] = o["moved"][-1][1] if o["moved"] else o["planned"]
    if o["repriced"]:
        o["low"], o["high"] = o["repriced"][-1][3:]
    return dict(o, ratio=o["ratio"] if o["ratio_day"] and o["ratio_day"] < day else None, paid=o["paid"] if o["end"] < day else None)


@pytest.fixture
def cfg(cfg):
    cfg["offers"] = dict(cfg["offers"], on=True, part=.1)                # the results in this file are worked out by hand for a tenth
    return cfg


def world(prices, actions=(), days=DAYS, fund=100.0):
    """prices: {stock: one price, or {day: price}, or (average, close) of every day}. Each world has a folder of its own."""
    here = config.home()
    os.environ["CARBON_HOME"] = str((here.parent if re.fullmatch(r"world\d+", here.name) else here) / f"world{next(COUNT)}")      # the `home` fixture puts the old one back
    s = Store()
    s.put("companies", [dict(sym=k, cik=i, name=k.title() + " Inc. Common Stock") for i, k in enumerate(prices)])
    for sym, p in {"SPY": fund, **prices}.items():
        for i, d in enumerate(DAYS):
            a, c = (p[0][i], p[1][i]) if isinstance(p, tuple) else (p.get(d),) * 2 if isinstance(p, dict) else (p, p)
            if d in days and c is not None and np.isfinite(c):
                s.put("prices", [dict(sym=sym, day=d, vw=float(a), c=float(c), src="massive")])
    s.put("actions", [dict(sym=k, day=d, kind=kind, value=x, src="massive") for k, d, kind, x in actions])
    return s


def morning(s, cfg, day, papers, at=(6, 20), said=None):
    """The end of one morning run. It knows the prices until the day before."""
    s.set("last_day", str(cal.prev_day(day)))
    s.set("special", dict(offers={o["id"]: told(o, day) for o in papers if o["filed"] < day}))
    return offers.step(s, cfg, datetime(*map(int, day.split("-")), *at, tzinfo=cal.ET), (said if said is not None else []).append)


def play(s, cfg, papers, first="2025-03-10", until="2025-05-15", skip=()):
    for d in DAYS:
        if first <= d <= until and d not in skip:
            morning(s, cfg, d, papers)
    return s.get("offers")


def of(a, *keys):
    return [tuple(x.get(k) for k in keys) for x in a["did"]]


def test_the_whole_life_of_an_offer(cfg, home):
    s = world(dict(SNCK=9.5))
    a = play(s, cfg, [OFFER])
    n = int(4999.5 * .1 / (9.5 * FEE))                                   # a tenth of its money, in whole shares
    assert n == 52 and of(a, "day", "what", "n", "price") == [("2025-03-25", "bought", n, 9.5), ("2025-04-08", "paid", n, 10.8)]
    put, back = n * 9.5 * FEE, n * 10.8
    assert a["did"][0]["usd"] == round(put, 2) and a["did"][1]["usd"] == round(back, 2) and a["did"][1]["gain"] == round(back / put - 1, 6) and a["did"][1]["sure"] is True
    marks = {d: (v, b) for d, v, b in a["marks"]}
    assert marks["2025-03-10"] == marks["2025-03-24"] == (4999.5, 4999.5)                                       # all of it in the fund, like the money next to it
    assert marks["2025-03-25"][0] == round(4999.5 - put / FUND + n * 9.5, 2) and marks["2025-04-01"][0] == marks["2025-03-25"][0]
    assert marks["2025-04-02"][0] == marks["2025-04-07"][0] == round(4999.5 - put / FUND + back, 2)             # the price that it pays is known, the money is on its way
    assert a["marks"][-1][1] == round(4999.5 - put / FUND + back * FUND, 2) and a["marks"][-1][2] == 4999.5 and not a["pos"] and not a["orders"]


def test_every_order_is_in_the_record_before_its_day_opens(cfg, home):
    s = world(dict(SNCK=9.5, BIG=80.0, LTL=20.0))
    papers = [OFFER, SWAP | dict(id="y"), OFFER | dict(id="z", sym="BIG", low=90.0, high=95.0, off="2025-03-27", paid=None)]
    play(s, cfg, papers)
    assert ledger.verify(s) == []
    written, done = {}, 0
    for f in ledger.files():
        e = ledger.read(f)["offers"]
        for x in e["did"]:
            if x["what"] != "paid":
                key = (x["id"], "sell" if x["what"] == "sold" else "buy", x["day"])
                assert written[key] < f"{x['day']}T09:30:00", x                                                 # the last word about it was written before that day opened
                done += 1
        for x in e["orders"]:
            assert x["at"] == e["made_at"] or x["at"] < e["made_at"]
            written[x["id"], x["side"], x["day"]] = x["at"]
    assert done == 5


def test_it_never_uses_a_price_from_the_future(cfg, home):
    """The same mornings twice: once with all prices of the year in the table, and once with a table that only fills up day by day."""
    r = np.random.default_rng(3)
    walk = lambda p, v: (lambda c: (c * np.exp(r.normal(0, v / 2, len(DAYS))), c))(p * np.exp(np.cumsum(r.normal(0, v, len(DAYS)))))
    prices, papers = dict(SNCK=walk(9.6, .004), BIG=walk(80, .01), LTL=walk(20, .01)), [OFFER, SWAP | dict(id="y", limit=6.0)]
    fund = walk(100, .01)
    want = play(world(prices, fund=fund), cfg, papers)
    s = world(prices, fund=fund, days=[d for d in DAYS if d < "2025-03-07"])
    for d in DAYS:
        if "2025-03-10" <= d <= "2025-05-15":
            y = str(cal.prev_day(d))
            s.put("prices", [dict(sym=k, day=y, vw=float(p[0][AT[y]]), c=float(p[1][AT[y]]), src="massive") for k, p in {**prices, "SPY": fund}.items()])
            morning(s, cfg, d, papers)
    assert len(want["did"]) == 4 and s.get("offers") == want


def test_how_much_goes_into_one_offer(cfg, home):
    cfg["offers"]["part"] = .5
    a = play(world(dict(SNCK=9.5)), cfg, [OFFER])
    assert a["did"][0]["n"] == 99                                        # owners of fewer than 100 shares go first
    cfg["offers"]["part"] = 1.0
    a = play(world(dict(SNCK=95.0, BIG=95.0)), cfg, [OFFER | dict(low=100.0, high=110.0, paid=108.0), OFFER | dict(id="y", sym="BIG", low=100.0, high=110.0, paid=108.0)])
    assert of(a, "n", "why")[:2] == [(52, None), (0, "too big")] and all(v > 0 for _, v, _ in a["marks"])       # there's no money left for the second one, and it never borrows any
    cfg["offers"]["part"] = .1
    a = play(world(dict(SNCK=950.0)), cfg, [OFFER | dict(low=1000.0, high=1100.0, paid=1080.0)])
    assert of(a, "what", "why", "usd") == [("left out", "too big", 0.0)]


@pytest.mark.parametrize("price, low, high, want", [(10.77, 10.0, 11.0, "too expensive"), (10.76, 10.0, 11.0, None), (9.9, 10.0, 10.0, "too expensive"), (9.89, 10.0, 10.0, None), (5.4, 6.0, 6.5, "too cheap"), (5.5, 6.0, 6.5, None)])
def test_what_it_leaves_out(cfg, home, price, low, high, want):
    a = play(world(dict(SNCK=price)), cfg, [OFFER | dict(low=low, high=high, paid=high)])
    assert a["did"][0]["why"] == want and a["did"][0]["what"] == ("left out" if want else "bought") and len(a["did"]) == (1 if want else 2)


def test_what_it_never_orders(cfg, home):
    s = world(dict(SNCK=9.5))
    for change in (dict(first=False), dict(many=True), dict(end=None, planned=None), dict(low=30.0, high=33.0), dict(kind="unread"), dict(low=None, high=None), dict(off="2025-03-20"), dict(filed="2025-03-26"), dict(sym="GONE")):
        s.set("offers", None)
        o = OFFER | change
        if o["planned"] is None:                                         # nobody could read the last day
            s.set("special", dict(offers=dict(x=o)))
            s.set("last_day", "2025-03-21")
            assert offers.step(s, cfg, datetime(2025, 3, 24, 6, 20, tzinfo=cal.ET), lambda t: None) and not s.get("offers")["orders"]
            continue
        a = play(s, cfg, [o])
        assert not a["did"] and not a["pos"], change


def test_a_day_without_a_price(cfg, home):
    a = play(world(dict(SNCK={d: 9.5 for d in DAYS if d != "2025-03-25"})), cfg, [OFFER])
    assert of(a, "day", "what", "why") == [("2025-03-25", "left out", "no price")]                              # a purchase isn't made up for later
    a = play(world(dict(SNCK=9.5), fund={d: 100.0 for d in DAYS if d != "2025-03-25"}), cfg, [OFFER])
    assert of(a, "day", "what", "why") == [("2025-03-26", "left out", "no price")]                              # not even if the whole market was closed on that day
    a = play(world(dict(BIG=80.0, LTL={d: 20.0 for d in DAYS if d < "2025-03-18"})), cfg, [SWAP])
    assert of(a, "what", "why") == [("left out", "no price")]            # the new shares have no price of the last days, so nobody knows what the swap gives


def test_an_offer_that_is_called_off(cfg, home):
    p = {d: 9.5 if d < "2025-03-28" else 8.9 for d in DAYS}
    a = play(world(dict(SNCK=p), [("SNCK", "2025-03-26", "dividend", .10)]), cfg, [OFFER | dict(off="2025-03-27", paid=None)])
    assert of(a, "day", "what", "why", "price") == [("2025-03-25", "bought", None, 9.5), ("2025-03-28", "sold", "called off", 8.9)]           # the paper came on the 27th, and it sells on the next morning
    assert a["did"][1]["gain"] == pytest.approx((8.9 * .999 + .10) / (9.5 * FEE) - 1, abs=1e-5)                 # with the dividend that came in between


def test_a_stock_that_costs_more_than_the_offer_can_pay(cfg, home):
    p = {d: 9.5 if d < "2025-03-27" else 11.4 for d in DAYS}
    a = play(world(dict(SNCK=p)), cfg, [OFFER])
    assert of(a, "day", "what", "why", "price")[1] == ("2025-03-28", "sold", "the market pays more", 11.4)      # it looks 3 trading days before the end, and sells on the next day
    p = {d: 9.5 if d < "2025-03-28" else 11.4 for d in DAYS}
    assert of(play(world(dict(SNCK=p)), cfg, [OFFER]), "what")[1] == ("paid",)                                  # what comes after that look doesn't count


def test_it_leaves_out_what_another_country_takes_a_part_of(cfg, home):
    a = play(world(dict(SNCK=9.5)), cfg, [OFFER | dict(tax="subject to Canadian withholding tax at a rate of 25%")])
    assert not a["did"] and not a["orders"] and a["marks"]


def test_a_price_and_an_end_that_change_on_the_way(cfg, home):
    o = OFFER | dict(repriced=[["2025-03-26", 10.0, 11.0, 11.5, 12.0]], moved=[["2025-03-27", "2025-04-10"]], paid=11.9)
    a = play(world(dict(SNCK=10.2)), cfg, [o])
    assert of(a, "day", "what", "price") == [("2025-03-25", "bought", 10.2), ("2025-04-17", "paid", 11.9)]      # the day to buy stays, and the money comes 5 trading days after the new end
    a = play(world(dict(SNCK=10.2)), cfg, [o | dict(repriced=[["2025-03-20", 10.0, 11.0, 9.0, 9.5]], paid=9.4)])
    assert of(a, "what", "why", "most") == [("left out", "too expensive", 9.29)]                                # the new price was known before the day to buy


def test_a_price_that_nobody_could_read(cfg, home):
    s = world(dict(SNCK=9.5))
    a = play(s, cfg, [OFFER | dict(paid=None)])
    assert of(a, "day", "what", "price", "sure")[1] == ("2025-04-16", "paid", 10.0, False)                      # two weeks after the end it takes the least that is possible, and says so


def test_a_split_on_the_way(cfg, home):
    p = {d: 9.5 if d < "2025-03-27" else 4.75 for d in DAYS}
    a = play(world(dict(SNCK=p), [("SNCK", "2025-03-27", "split", 2.0)]), cfg, [OFFER | dict(paid=None)])
    assert of(a, "what", "price", "n") == [("bought", 9.5, 52), ("paid", 5.0, 104.0)] and a["did"][1]["gain"] == pytest.approx(10 / (9.5 * FEE) - 1, abs=1e-6)       # two half-price shares, and the offer pays half for each
    v = dict((d, x) for d, x, _ in a["marks"])
    assert v["2025-03-26"] == pytest.approx(v["2025-03-27"], abs=.01)
    p = {d: 9.5 if d < "2025-03-27" else 6.0 for d in DAYS}
    a = play(world(dict(SNCK=p), [("SNCK", "2025-03-27", "split", 2.0)]), cfg, [OFFER])
    assert of(a, "what", "why")[1] == ("sold", "the market pays more")   # 6.00 is more than half of 11.00


def test_a_swap(cfg, home):
    p = dict(BIG=80.0, LTL={d: 20.0 if d <= "2025-04-01" else 19.0 for d in DAYS})
    a = play(world(p, [("BIG", "2025-03-28", "dividend", .5), ("BIG", "2025-04-03", "dividend", .5)]), cfg, [SWAP])
    n = int(4999.5 * .1 / (80 * FEE))
    assert of(a, "day", "what", "why", "price", "n") == [("2025-03-25", "bought", None, 80.0, n), ("2025-04-10", "sold", "swapped", 19.0, round(n * 4.3, 4))]
    assert a["did"][1]["gain"] == pytest.approx((4.3 * 19 * .999 + .5) / (80 * FEE) - 1, abs=1e-6)              # the second dividend comes after the swap, so the old shares don't get it any more
    a = play(world(p), cfg, [SWAP | dict(ratio=None)])
    assert a["did"][1]["n"] == round(n * 1.08 * 80 / 20, 4)              # nobody could read the final number, so it's worked out with the closing prices of the last day


def test_a_swap_that_gives_too_little(cfg, home):
    p = dict(BIG=80.0, LTL={d: 20.0 if d < "2025-03-27" else 17.0 for d in DAYS})
    a = play(world(p), cfg, [SWAP | dict(ratio=4.5)])
    assert of(a, "day", "what", "why", "price")[1] == ("2025-04-01", "sold", "gives too little", 80.0)          # 4.5 x 17 is less than 80, so it keeps the old shares and sells them
    a = play(world(dict(BIG=80.0, LTL=18.0)), cfg, [SWAP])
    assert of(a, "what", "why") == [("left out", "not worth it")]        # 4.5 x 18 / 80 is 1.01, and the rule wants 1.03


def test_two_runs_on_one_day_and_a_run_that_is_missing(cfg, home):
    s, papers = world(dict(SNCK=9.5, BIG=80.0, LTL=20.0)), [OFFER, SWAP | dict(id="y")]
    want = play(s, cfg, papers)
    n = len(ledger.files())
    assert morning(s, cfg, "2025-05-15", papers) is False and len(ledger.files()) == n and s.get("offers") == want                  # nothing new, so nothing is written
    late = play(world(dict(SNCK=9.5, BIG=80.0, LTL=20.0)), cfg, papers, skip=("2025-03-25", "2025-04-08", "2025-04-10"))            # no run on the very days on which it buys and sells
    assert late["did"] == want["did"] and late["marks"] == want["marks"]
    gone = play(world(dict(SNCK=9.5)), cfg, [OFFER], skip=("2025-03-24", "2025-03-25"))
    assert not gone["did"]                                               # two days without a run: nobody wrote an order in time, so it doesn't pretend that it bought


def test_a_run_after_the_market_has_opened(cfg, home):
    s = world(dict(SNCK=9.5))
    morning(s, cfg, "2025-03-21", [OFFER])
    a = s.get("offers")
    assert a["opens"] == "2025-03-21" and not a["orders"]
    morning(s, cfg, "2025-03-25", [OFFER], at=(9, 31))                   # the day to buy has opened, so nobody can order for it any more
    assert not s.get("offers")["orders"]
    morning(s, cfg, "2025-03-26", [OFFER])
    assert not s.get("offers")["did"] and s.get("offers")["marks"][-1][0] == "2025-03-25"


def test_a_stock_that_stops_trading(cfg, home):
    p = {d: 9.5 for d in DAYS if d < "2025-03-27"}
    a = play(world(dict(SNCK=p)), cfg, [OFFER | dict(off="2025-03-27", paid=None)])
    x = a["did"][1]
    assert (x["what"], x["price"]) == ("sold", 9.5) and x["day"] == str(cal.add_days("2025-03-28", cfg["account"]["gone_days"])) and not a["pos"] and not a["orders"]


def test_off_paused_and_switched_off_again(cfg, home):
    s = world(dict(SNCK=9.5))
    cfg["offers"]["on"] = False
    assert play(s, cfg, [OFFER]) is None and not ledger.files() and offers.show(s, cfg) is None                 # the owner hasn't started it
    cfg["offers"]["on"] = True
    s.set("paused", True)
    assert play(s, cfg, [OFFER]) is None
    s.set("paused", None)
    s.set("offers", None)
    play(s, cfg, [OFFER], until="2025-03-26")
    cfg["offers"]["on"] = False
    a = play(s, cfg, [OFFER, OFFER | dict(id="y", filed="2025-03-20", planned="2025-04-10")], first="2025-03-27")
    assert of(a, "id", "what") == [("x", "bought"), ("x", "paid")] and offers.show(s, cfg)["on"] is False       # it finishes what it began, and starts nothing new


def test_the_settings_are_the_owners():
    """The owner started it on December 25, 2026, with at most half of its money in one offer. Nobody else changes that, and the learning part never writes to that file. The two other accounts keep their tenth."""
    c = config.load(config.ROOT / "config.toml")
    assert [c["offers"][k] for k in ("on", "start", "part", "shares")] == [True, 5000, .5, 99] and c["account"]["max_position"] == .1


def test_the_other_accounts_never_see_it(cfg, home):
    names = set()
    for p in [*(config.ROOT / "engine").glob("*.py"), *(config.ROOT / "engine").glob("*/*.py")]:
        if re.search(r"import [^\n]*\boffers\b|\b(s|store|self\.s|self\.store)\.[gs]et\(.offers.", p.read_text(encoding="utf-8")):
            names.add(p.stem)
    assert names == {"offers", "cli", "appdata", "demo"}                 # the morning run, the page and the sample app. Nothing that decides, grades or scores
    s = world(dict(SNCK=9.5))
    s.set("accounts", dict(long=1))
    play(s, cfg, [OFFER], until="2025-03-31")
    assert s.get("accounts") == dict(long=1)


def test_it_never_stops_a_run(cfg, home, monkeypatch):
    s, said = world(dict(SNCK=9.5)), []
    monkeypatch.setattr(offers, "step", lambda *a: 1 / 0)
    assert cli.third(s, cfg, datetime(2025, 3, 25, 6, 20, tzinfo=cal.ET), said.append) is False and "ZeroDivisionError" in said[0]


def test_what_the_app_gets(cfg, home):
    s = world(dict(SNCK=9.5, BIG=80.0, LTL=20.0))
    now = datetime(2025, 3, 24, 6, 20, tzinfo=cal.ET)
    assert "own=offers.show(s, cfg)" in (config.ROOT / "engine/appdata.py").read_text(encoding="utf-8") and appdata.offers is offers
    morning(s, cfg, "2025-03-24", [OFFER])
    x = offers.show(s, cfg)
    assert (x["on"], x["start"], x["part"], x["shares"], x["opens"], x["opened"], x["marks"], x["holds"], x["did"]) == (True, 5000, .1, 99, "2025-03-24", None, [], [], [])
    assert x["orders"] == [dict(side="buy", id="x", name="Snck", sym="SNCK", kind="range", day="2025-03-25", usd=500.0, price=9.5, most=10.76, least=None, above=None, under=None, why=None)]
    for d in ("2025-03-25", "2025-03-26", "2025-03-27"):
        morning(s, cfg, d, [OFFER])
    x = offers.show(s, cfg)
    assert x["holds"] == [dict(id="x", name="Snck", sym="SNCK", kind="range", n=52, price=9.5, since="2025-03-25", usd=494.49, now=494.0, end="2025-04-01", over=False)]
    assert [(o["side"], o["day"], o["above"], o["why"]) for o in x["orders"]] == [("sell", "2025-03-28", 11.0, "the market pays more")]
    json.dumps(x)
    assert special.build(s, cfg, now)["cash"][0]["id"] == "x"            # and the page that explains the offers still gets all of them


# ---- the same results as the tested rules --------------------------------------------------------------------------
def walks(r, n, price, vol):
    c = price * np.exp(np.cumsum(r.normal(0, vol, (n, len(DAYS))), 1))
    return c * np.exp(r.normal(0, vol / 3, c.shape)), c


def test_the_same_results_as_the_tested_rules(cfg, home):
    """A hundred made-up offers that overlap, once through engine/lab_guess.py and engine/lab_swaps.py, and once morning by morning through the practice account."""
    r, days = np.random.default_rng(11), np.array(DAYS, "datetime64[D]")
    cfg["offers"] |= dict(start=1_000_000, part=.5)                      # so much money that it never decides what gets bought
    n, m = 75, 25
    avg, close = walks(r, n + 2 * m, 40, .012)
    avg[:6], close[:6] = avg[:6] * .14, close[:6] * .14                  # some are cheap
    fund = tuple(x[0] for x in walks(r, 1, 100, .008))
    f = (days, fund[1], fund[0])
    prices, papers, want, div = {}, [], {}, np.zeros((n + 2 * m, len(DAYS)))
    for i in range(n + m):
        a, sym = int(r.integers(20, 170)), f"S{i}"
        end = a + int(r.integers(9, 40))
        last = min(end + (int(r.integers(2, 15)) if r.random() < .25 else 0), len(DAYS) - 30)
        end = min(end, last)
        off = DAYS[int(r.integers(a + 1, last))] if r.random() < .15 else None
        if r.random() < .3:
            div[i, int(r.integers(a, last))] = close[i, a] * .01
        prices[sym] = (avg[i], close[i])
        o = OFFER | dict(id=str(i), sym=sym, filed=DAYS[a], planned=DAYS[end], end=DAYS[last], moved=[[DAYS[end - 4], DAYS[last]]] if last > end else [], off=off, paid=None)
        if i < n:
            low = round(close[i, a] * r.uniform(.96, 1.08), 2)
            high = round(low * r.choice([1, 1.06, 1.15]), 2)
            o |= dict(kind="price" if low == high else "range", low=low, high=high, paid=None if off else round(r.uniform(low, high), 2))
            want[o["id"]] = lab_guess.follow(dict(kind=o["kind"], filed=o["filed"], planned=o["planned"], ended=o["end"], stopped=off, paid=o["paid"], changed=None, low=low, high=high),
                                             (avg[i], close[i], div[i], np.ones(len(DAYS))), f)
        else:
            j = i + m
            prices["N" + sym] = (avg[j], close[j])
            each, off = close[j, a] / close[i, a], None
            limit = round(1.08 / each * r.uniform(.98, 1.15), 4)
            ratio = round(min(limit, 1.08 / (close[j, last - 2] / close[i, last - 2])), 4)
            o |= dict(kind="swap", new="N" + sym, off=None, dollar=1.08, limit=limit, ratio=ratio, ratio_day=DAYS[last - 1])
            want[o["id"]] = lab_swaps.follow(dict(company="", daughter="", filed=o["filed"], ends=o["planned"], moves=o["moved"], morning="", discount=100 - 100 / 1.08, most=limit, raises=[], ratio=ratio, known=DAYS[last - 1], minus=None),
                                             np.array([avg[i], close[i], div[i]]), np.array([avg[j], close[j]]), np.array([avg[j], close[j]]), f)
        papers.append(o)
    s = world(prices, [(papers[i]["sym"], DAYS[k], "dividend", float(div[i, k])) for i, k in zip(*np.nonzero(div))], fund=fund)
    a = play(s, cfg, papers, DAYS[15], DAYS[-1])
    did, ends = {}, dict(paid=0, sold=0, swap=0, out=0)
    for x in a["did"]:
        did.setdefault(x["id"], []).append(x)
    for i, w in want.items():
        got = did.get(i, [])
        if isinstance(w, str):
            assert [x["why"] for x in got] == ([] if w == "no time" else [w]), (i, w, got)
            ends["out"] += 1
            continue
        buy, out = got
        if isinstance(w, tuple):                                         # an offer that pays money
            b, price, lead, how = w
            back = AT[out["day"]]
            gain = lead + (fund[1] if how == "paid" else fund[0])[back] / fund[0][b] * (1 - lab_offers.FUND) ** 2 - 1
            assert {"paid": "paid", "called off": "sold", "sold in the market": "sold"}[how] == out["what"] and (out.get("why") or "paid") == {"sold in the market": "the market pays more"}.get(how, how), (i, w, out)
            ends[out["what"]] += 1
        else:
            b, price, gain = w["days"][0], w["price"], w["gain"]
            assert (DAYS[w["days"][1]], {"swapped": "swapped", "sold": "gives too little"}[w["how"]]) == (out["day"], out["why"]), (i, w, out)
            ends["swap"] += 1
        assert (buy["day"], buy["what"], buy["n"]) == (DAYS[b], "bought", 99) and buy["price"] == pytest.approx(price) and out["gain"] == pytest.approx(gain, abs=2e-6), (i, w, got)
    assert min(ends.values()) >= 5, ends                                 # every ending really happened
