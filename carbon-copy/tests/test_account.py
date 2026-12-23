"""The practice accounts: splits, dividends, buyouts, failures, brakes, limits."""
import copy
import json

import numpy as np
import pytest

from engine import account


def opened(cfg, mode="short", prices=None):
    """An account that bought 20% each of AAA and BBB at 100 and 50."""
    acc = account.new_account(mode, 20000)
    half = "short" if mode == "short" else "rider"
    px = prices or {"AAA": 100., "BBB": 50., "SPY": 400.}
    orders = [dict(id=f"o{s}", half=half, sym=s, side="buy", weight=.2, part=0, ref=px[s], skip=px[s] * 1.02) for s in ("AAA", "BBB")]
    account.fill(acc, orders, {"cash": {}}, px, px, cfg, "2026-01-05")
    return acc, px


def total(acc, px):
    return account.value(acc, px, px["SPY"])


def test_opening_costs_are_exactly_the_trading_costs(cfg):
    acc, px = opened(cfg)
    # 8,000 in stocks at 0.10%, and the other 12,000 into the fund at 0.01%
    want = 8000 / 1.001 + 12000 * (1 - .0001)
    assert total(acc, px) == pytest.approx(want, abs=.01)
    assert acc["bench"] * 400 == pytest.approx(20000 * .9999)


def test_no_picks_is_exactly_the_fund(cfg):
    acc = account.new_account("long", 20000)
    r = np.random.default_rng(0)
    px = 400.
    account.fill(acc, [], {"cash": {}}, {"SPY": px}, {"SPY": px}, cfg, "2026-01-05")
    for _ in range(300):
        px *= 1 + r.normal(0, .01)
    assert total(acc, {"SPY": px}) == pytest.approx(acc["bench"] * px, rel=1e-12)


def test_split_changes_nothing(cfg):
    acc, px = opened(cfg)
    before = total(acc, px)
    waiting = [dict(id="x", half="short", sym="AAA", side="buy", weight=.1, part=0, ref=100., skip=102.)]
    account.corporate(acc, waiting, [("AAA", "split", 4.0)], px)
    assert px["AAA"] == 25 and total(acc, px) == pytest.approx(before) and waiting[0]["skip"] == 25.5
    assert acc["halves"]["short"]["pos"]["AAA"]["paid"] == pytest.approx(100.1 / 4)


def test_dividends_are_paid_to_the_account_and_to_the_fund(cfg):
    acc, px = opened(cfg)
    before, bench = total(acc, px), acc["bench"] * px["SPY"]
    account.corporate(acc, [], [("AAA", "dividend", 2.0), ("SPY", "dividend", 4.0)], px)
    assert px["AAA"] == 98 and px["SPY"] == 396
    assert total(acc, px) == pytest.approx(before, rel=2e-4) and acc["bench"] * 396 == pytest.approx(bench, rel=2e-4)
    assert acc["halves"]["short"]["cash"] > 70


def test_a_buyout_or_failure_pays_the_last_price(cfg):
    acc, px = opened(cfg)
    before = total(acc, px)
    account.corporate(acc, [], [("AAA", "gone", 100.0)], px)
    assert "AAA" not in acc["halves"]["short"]["pos"] and total(acc, px) == pytest.approx(before)


def test_nothing_fills_above_the_skip_price(cfg):
    acc, px = opened(cfg)
    o = [dict(id="c", half="short", sym="CCC", side="buy", weight=.2, part=0, ref=10., skip=10.2)]
    got = account.fill(acc, o, {"cash": {}}, {**px, "CCC": 10.21}, {**px, "CCC": 10.}, cfg, "2026-01-06")
    assert got[0][1] == "above the skip price" and "CCC" not in acc["halves"]["short"]["pos"]
    got = account.fill(acc, o, {"cash": {}}, {**px, "CCC": 10.19}, {**px, "CCC": 10.}, cfg, "2026-01-07")
    assert got[0][1] == "filled" and got[0][2] == 10.19


def test_a_stock_that_does_not_trade_keeps_its_sell_order_waiting(cfg):
    acc, px = opened(cfg)
    o = [dict(id="s", half="short", sym="AAA", side="sell", weight=.2, part=1.0, ref=100.)]
    assert account.fill(acc, o, {}, {"SPY": 400.}, px, cfg, "2026-01-06")[0][1] == "open"
    assert "AAA" in acc["halves"]["short"]["pos"]


def test_random_trading_never_goes_negative_or_over_100_percent(cfg):
    r = np.random.default_rng(4)
    for mode in ("long", "short"):
        acc = account.new_account(mode, 20000)
        px = {f"S{i}": 50. for i in range(12)} | {"SPY": 400.}
        for day in range(500):
            last = dict(px)
            px = {k: x * (1 + float(np.clip(r.normal(0, .03), -.3, .3))) for k, x in px.items()}
            orders = []
            for h, half in acc["halves"].items():
                w = account.weights(acc, last, last["SPY"], h)
                for s in w:
                    if r.random() < .15:
                        orders.append(dict(id=f"{day}s{s}{h}", half=h, sym=s, side="sell", weight=w[s], part=float(r.choice([1., .4])), ref=last[s]))
                for s in r.choice(12, 2, replace=False):
                    if r.random() < .3:
                        orders.append(dict(id=f"{day}b{s}{h}", half=h, sym=f"S{s}", side="buy", weight=float(r.uniform(.02, .3)), part=0, ref=last[f"S{s}"], skip=None))
            plan = {"cash": {"analysts": float(r.uniform(0, .3))}, "share": .5 if day % 20 == 0 else None} if day % 5 == 0 else {}
            before = acc.get("snap") or dict(w={}, cash=1.0, econ=0.0)
            account.fill(acc, orders, plan, px, last, cfg, day)
            row = account.mark(acc, before, px, px, last, cfg, day, list(px))
            acc["snap"] = account.snapshot(acc, px)
            for h in acc["halves"].values():
                assert h["cash"] >= -1e-6 and h["fund"] >= -1e-9 and all(p["n"] > 0 for p in h["pos"].values())
            assert sum(account.weights(acc, px, px["SPY"]).values()) <= 1 + 1e-9 and row["value"] > 0


def test_moving_money_between_the_halves_does_not_count_as_a_gain(cfg):
    acc = account.new_account("long", 20000)
    px = {"AAA": 100., "SPY": 400.}
    account.fill(acc, [dict(id="a", half="rider", sym="AAA", side="buy", weight=.2, part=0, ref=100., skip=None)], {"cash": {}}, px, px, cfg, 1)
    account.mark(acc, dict(w={}, cash=1., econ=0.), px, px, px, cfg, 1, [])
    snap, up = account.snapshot(acc, px), {"AAA": 150., "SPY": 400.}
    row = account.mark(acc, snap, up, up, px, cfg, 2, [])
    snap = account.snapshot(acc, up)
    account.fill(acc, [], {"cash": {}, "share": .5}, up, up, cfg, 3)
    again = account.mark(acc, snap, up, up, up, cfg, 3, [])
    assert again["sides"] == pytest.approx(row["sides"], abs=1e-3)
    v = {h: account.half_value(x, up, 400.) for h, x in acc["halves"].items()}
    assert v["rider"] == pytest.approx(v["analysts"], rel=1e-6)


def test_brakes(cfg):
    acc = account.new_account("long", 20000)
    r, a = acc["halves"]["rider"], acc["halves"]["analysts"]
    r["index"], a["index"] = 120., 110.
    assert account.brakes(acc, 100., cfg, 1) == []
    r["index"] = 120 * .61
    a["index"] = 110 * .85
    assert account.brakes(acc, 100., cfg, 2) == []
    a["index"] = 110 * .79                                 # over 20% off its peak while the market fell too
    got = account.brakes(acc, 80., cfg, 3)
    assert [g["half"] for g in got] == ["analysts"] and not got[0]["sell_all"] and a["brake"]["pause"]
    a["index"] = 90.
    account.brakes(acc, 82., cfg, 24)
    assert a["brake"]["half"] and not a["brake"]["pause"]          # the pause is over, half sizes stay
    a["index"] = 100.
    account.brakes(acc, 91., cfg, 30)
    assert not a["brake"]                                         # half of the loss is recovered
    r["index"] = 60.
    got = account.brakes(acc, 100., cfg, 31)
    assert ("rider", True) in [(g["half"], g["sell_all"]) for g in got]
    a["index"] = 60.
    got = account.brakes(acc, 100., cfg, 32)
    assert got[-1]["half"] == "analysts" and got[-1]["sell_all"] and a["brake"]["out"]
    assert not account.back_in(acc, 100., cfg, 33 + 100, .02) and not account.back_in(acc, 100., cfg, 32 + 126, .014)
    assert account.back_in(acc, 100., cfg, 32 + 126, .015) and not a["brake"]


def test_accounts_never_share_anything(cfg):
    a, _ = opened(cfg, "short")
    b = account.new_account("long", 20000)
    frozen = json.dumps(b, sort_keys=True)
    account.corporate(a, [], [("AAA", "gone", 1.0)], {"AAA": 1., "BBB": 50., "SPY": 400.})
    assert json.dumps(b, sort_keys=True) == frozen and a["halves"].keys().isdisjoint(b["halves"])
    assert copy.deepcopy(a) == a
