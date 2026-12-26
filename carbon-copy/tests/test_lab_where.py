"""Round thirty-five: one part of the program switched off at a time. The program itself must stay as it is."""
import numpy as np
import pytest

from engine import backtest, config, demo, lab_keep as K, lab_list as LL, lab_where as W, picks


@pytest.fixture(scope="module")
def market():
    m = demo.small_market(n=90, years=3.4)
    bad = np.arange(len(m.days)) % 160 > 110                                  # weeks in which the VIX and the high-yield spread warn
    m.vix, m.hy = np.where(bad, 45.0, 15.0), np.where(bad, 9.0, 4.0)
    return m


def play(m, without, cls=W.Without, cfg=None, **k):
    more = dict(without=without) if cls is W.Without else {}
    return cls(m, cfg or W.settings(without), config.kit()["votes"], backtest.PRICE_ONLY, pickers=1, **more, **k).run(m.days[300], m.days[-2])


def half(r):
    return [x["sides"]["analysts"] for x in r.rows["long"]]


def test_with_every_part_it_is_the_program(market):
    a, b = play(market, ()), play(market, (), LL.Weeks)
    assert half(a) == half(b) and [x["ai"] for x in a.rows["long"]] == [x["ai"] for x in b.rows["long"]]
    assert W.settings(()) == K.settings("today", "slices")


def test_each_part_is_really_off(market):
    seen = []
    real = picks.decide

    def spy(v, scores, trust, cfg, held, other, room, brake=None, warnings=(), max_active=None, use_skeptic=True, barred=()):
        d = real(v, scores, trust, cfg, held, other, room, brake, warnings, max_active, use_skeptic, barred)
        seen.append((len(other), len(warnings), use_skeptic, d["cash"]))
        return d
    picks.decide = spy
    try:
        runs = {}
        for without in ((), ("economy",), ("skeptic",), ("rider",)):
            seen.clear()
            play(market, without)
            runs[without] = list(zip(*seen))
        assert picks.decide is spy
    finally:
        picks.decide = real
    other, warned, sceptic, cash = runs[()]
    assert max(other) > 0 and max(warned) > 0 and all(sceptic) and max(cash) > 0
    assert max(runs[("economy",)][1]) == 0 and max(runs[("economy",)][3]) == 0 and max(runs[("economy",)][0]) > 0
    assert not any(runs[("skeptic",)][2]) and max(runs[("rider",)][0]) == 0 and max(runs[("rider",)][1]) > 0
    assert picks.decide is real                                               # and afterwards everything is back


def test_without_the_skip_price_every_buy_is_filled(market):
    class Spy(W.Without):
        def orders(self, k, side, *a):
            n = len(self.open[k])
            super().orders(k, side, *a)
            got.extend((side, o["skip"]) for o in self.open[k][n:] if o["side"] == "buy")
    got = []
    Spy(market, W.settings(()), config.kit()["votes"], backtest.PRICE_ONLY, pickers=1, without=("skip",)).run(market.days[300], market.days[400])
    assert {side for side, _ in got} >= {"analysts", "rider"} and all((x is None) == (side == "analysts") for side, x in got)


def test_the_brakes(market):
    cfg = W.settings(())
    cfg["brakes"]["behind_sp500"] = cfg["brakes"]["drop_from_peak"] = .001    # so tight that they must go off
    a, b = play(market, (), cfg=cfg), play(market, ("brakes",), cfg=cfg)
    assert a.events and not b.events
    assert max(x["out"] for x in a.looked) and not any(x["out"] or x["slowed"] for x in b.looked)


def test_the_two_half_sizes_of_the_skeptic():
    a, b, c = (W.settings(x)["skeptic"] for x in ((), ("reports",), ("officers",)))
    assert b == {**a, "earnings_days": -1} and c == {**a, "officers_selling": 10 ** 6}
    assert W.settings(W.PARTS) == W.settings(()) and set(W.WITHOUT) == {"as it is", "all", "reports", "officers", *W.PARTS}


def result(line, **k):
    return dict(half=line, fund=[1.0, 1.1], all=line, orders=5, **{**dict(stocks=.9, cash=.05, out=0, slowed=.1), **k})


def test_the_table_by_hand():
    got = {p: {k: {"as it is": result([1.0, 1.2]), "skip": result([1.2, 1.3 + k / 100], stocks=.8)} for k in LL.LATE} for p in ("a", "b")}
    t = W.table(got)
    years = 4 / 252
    assert t["as it is"]["a_year"] == pytest.approx(1.44 ** (1 / years) - 1) and t["as it is"]["costs"] == 0
    assert t["skip"]["ends"] == [pytest.approx(1.315)] * 2 and t["skip"]["stocks"] == pytest.approx(.8) and t["skip"]["costs"] == t["skip"]["a_year"] - t["as it is"]["a_year"] > 0
    assert t["as it is"]["fund_fall"] == pytest.approx(0) and t["as it is"]["fall"] == pytest.approx(0) and t["as it is"]["orders_a_month"] == pytest.approx(10 / years / 12)
    assert W.fall([1, 2, 1.5, 3, 1.2]) == pytest.approx(.6) and W.fall([1, 2, 3]) == 0
