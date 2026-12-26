"""Round thirty-three: buy once, sell once. Every case here can be worked out by hand."""
import numpy as np
import pytest

from engine import config, core, lab_keep as K, lab_list as LL

A, D = config.load()["account"], config.load()["decisions"]


def pick(score, held=(), f=K.keep, vol=.35, trust=.03, room=.5, head=K.HEAD, sector=None, other=None, allowed=None, shrink=None, brake=False, no_new=False, holdings=8):
    n = len(score)
    x = (np.array(score, float), np.full(n, vol), np.array(list(held) + [0.] * (n - len(held))), np.ones(n, bool) if allowed is None else np.array(allowed), np.ones(n) if shrink is None else np.array(shrink, float),
         np.full(n, -1) if sector is None else np.array(sector), np.zeros((n, 0), bool), np.zeros(n) if other is None else np.array(other, float), trust, room, 63., A["max_position"], .5, A["max_sector"], A["max_theme"],
         holdings, A["min_position"], A["min_change"], A["kelly_fraction"], D["enter_score"], D["exit_score"], D["min_edge"], head, D["min_trust"], no_new)
    return f(*x, *([brake] if f is K.keep else []))[0].round(6).tolist()


SIZE = lambda s, vol=.35, trust=.03: round(min(.25 * trust * min(s, 3) / (vol * .5), .1), 6)


def test_what_is_held_keeps_its_size():
    assert pick([2.0], [.05]) == [.05] and SIZE(2.0) == .085714               # today's rule would buy more of it
    assert pick([2.0], [.05], f=K.PLAIN) == [SIZE(2.0)]
    assert pick([.4], [.09]) == [.09] and pick([.4], [.09], f=K.PLAIN) == [SIZE(.4)]      # and here it would sell most of it
    assert pick([.24], [.09]) == [0.0]                                        # a bad score still sells
    assert pick([float("nan")], [.09]) == [0.0]                               # and so does no score at all
    assert pick([2.0], [.012]) == [.012]                                      # one that fell a lot is kept, and nothing is added


def test_a_new_stock_must_be_a_lot_better():
    full = [.0834] * 6                                                        # six stocks fill the half
    assert pick([1.5] * 6 + [2.9], full) == full + [0.0]                      # 1.4 points better isn't enough
    assert pick([1.5] * 6 + [3.1], full) == [.0834] * 5 + [0.0, .1]          # 1.6 points are: one goes, one comes
    many = [.05] * 8                                                          # eight stocks are the most, even with money left
    assert pick([1.2] * 7 + [1.0, 2.4], many) == many + [0.0]
    assert pick([1.2] * 7 + [1.0, 2.6], many) == [.05] * 7 + [0.0, .1]


def test_only_a_limit_or_the_brake_makes_it_smaller():
    assert pick([2.0], [.12]) == [.12] and pick([2.0], [.14]) == [.1]         # 10% is the most, and less than 3 points above that isn't worth a trade
    assert pick([2.0], [.08], other=[.05]) == [.05]                           # the Rider bought it too
    assert pick([2.5, 2.4, 2.3], [.1, .1, .1], sector=[1, 1, 1], other=[0, 0, 0]) == [.1, .1, .1]
    assert pick([2.5, 2.4, 2.3, 0], [.1, .1, .1, 0], sector=[1, 1, 1, 1], other=[0, 0, 0, .05]) == [.1, .1, .05, 0]      # 30% in one sector, the Rider's 5% included
    assert pick([2.0], [.08], shrink=[.5]) == [.08] and pick([2.0], [.08], shrink=[.5], f=K.PLAIN) == [round(SIZE(2.0) / 2, 6)]      # a warning speaks against buying only
    assert pick([2.0], shrink=[.5]) == [round(SIZE(2.0) / 2, 6)]
    assert pick([2.0], [.08], shrink=[.5], brake=True) == [round(SIZE(2.0) / 2, 6)]
    assert pick([2.0, 2.0], [.05], no_new=True) == [.05, 0.0] and pick([2.0, 2.0], [.05], allowed=[False, False]) == [.05, 0.0]
    assert pick([2.0], [.05], trust=.001) == [0.0]                            # no skill, no stocks


def test_with_empty_hands_both_rules_buy_the_same():
    r = np.random.default_rng(1)
    for _ in range(200):
        n = int(r.integers(1, 30))
        x = dict(score=r.normal(1.5, 1, n).tolist(), vol=float(r.uniform(.2, .6)), trust=float(r.uniform(.003, .06)), room=float(r.uniform(.1, .5)), sector=r.integers(-1, 4, n).tolist(),
                 other=np.where(r.random(n) < .2, .05, 0).tolist(), allowed=(r.random(n) < .8).tolist(), shrink=r.choice([1, .5, .25], n).tolist())
        assert pick(**x) == pick(**x, f=K.PLAIN, head=D["held_head_start"])


def test_nothing_ever_breaks_a_limit():
    r = np.random.default_rng(2)
    for _ in range(300):
        n = int(r.integers(2, 30))
        held, sector, other = np.where(r.random(n) < .3, r.uniform(.01, .12, n), 0), r.integers(0, 4, n), np.where(r.random(n) < .2, .05, 0)
        t = np.array(pick(r.normal(1.5, 1, n).tolist(), held.tolist(), sector=sector.tolist(), other=other.tolist(), room=.5))
        assert (t > 0).sum() <= 8 and ((t == 0) | (t >= A["min_position"]) | (np.abs(t - held) < 1e-6)).all()
        assert (t <= np.maximum(held, A["max_position"]) + 1e-6).all() and (t[held > 0] <= held[held > 0] + 1e-6).all()       # nothing is ever added
        assert t[held == 0].sum() == 0 or t.sum() <= .5 + 8 * A["min_change"]
        for k in range(4):
            new = (held == 0) & (sector == k) & (t > 0)
            assert not new.any() or (t + other)[sector == k].sum() <= A["max_sector"] + 8 * A["min_change"]


def result(half, orders=10, low=1.0):
    return dict(half=[low, half], fund=[1.0, 1.1], all=[1.0, half], orders=orders)


def runs(real, slices, orders=(20, 10), low=1.0):
    """One pair (today, once) for each period, in both sizes"""
    return {f"p{i}": {k: {"real today": result(a, orders[0]), "real once": result(b, orders[1], low), "slices today": result(c), "slices once": result(d)} for k in LL.LATE} for i, ((a, b), (c, d)) in enumerate(zip(real, slices))}


def test_the_pass_rule():
    same, good = [(1.2, 1.2)] * 3, [(1.2, 1.3), (1.2, 1.3), (1.2, 1.19)]
    fails = lambda *a, **k: [q for q, x in K.judge(runs(*a, **k))["rule"].items() if not x]
    assert fails(same, good) == [] and K.judge(runs(same, good))["passed"]
    assert fails(same, same) == ["in slices: grows more a year", "in slices: ahead in 2 of 3 periods"]                    # a tie is no win
    assert fails(same, [(1.2, 1.9), (1.2, 1.1), (1.2, 1.1)]) == ["in slices: ahead in 2 of 3 periods"]
    assert "real: at most 1% a year less" in fails([(1.2, 1.1)] * 3, good)
    assert fails(same, good, low=.95) == ["real: not much further behind the fund"]
    assert fails(same, good, orders=(20, 11)) == ["real: at most half the trades"]


def test_slices_are_the_same_rule_with_smaller_stocks():
    real, small = K.settings("once", "real"), K.settings("once", "slices")
    assert real["account"] == config.load()["account"] and real["decisions"]["held_head_start"] == 1.5 and K.settings("today", "real") == config.load()
    a, b = real["account"], small["account"]
    assert b["max_holdings"] == 40 and all(b[k] == pytest.approx(a[k] / 5) for k in ("max_position", "min_position", "min_change", "kelly_fraction")) and b["cost_per_side"] == a["cost_per_side"]
    assert core.pick is K.PLAIN
