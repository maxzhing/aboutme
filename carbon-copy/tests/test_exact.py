"""The exact answers in SPEC.md section 17."""
import numpy as np
import pytest

from engine import core, sizing
from engine.odds import TooGoodToBeTrue, check, odds


@pytest.mark.parametrize("signal,want", [(0, (30.85, 38.29, 30.85)), (.06, (33.00, 38.23, 28.77)), (.12, (35.20, 38.04, 26.76))])
def test_odds(signal, want):
    from scipy.stats import norm
    b = norm.cdf(-.5)
    assert np.allclose([100 * float(x) for x in odds(signal, b, b)], want, atol=.0101)


def test_odds_with_the_real_normal():
    assert [round(100 * float(x), 1) for x in odds(.035, .285, .312)] == [29.7, 40.3, 30.0]


def test_a_buy_chance_too_good_to_be_true_stops_the_run():
    with pytest.raises(TooGoodToBeTrue):
        check(np.array([.3, .61]), .60)


@pytest.mark.parametrize("trust,score,vol,usd,sure,mine", [
    (.02, 3.0, .30, 2000, 10, 10.00), (.02, 2.0, .30, 1333, 7, 6.67), (.02, 1.75, .30, 1167, 6, 5.83),
    (.02, 3.0, .60, 1000, 5, 5.00), (.03, 2.5, .45, 1667, 8, 8.33), (-.01, 3.0, .30, 0, 0, 0.00)])
def test_size(cfg, trust, score, vol, usd, sure, mine):
    s = sizing.size(trust, score, vol, cfg)
    assert round(s * 20000) == usd and sizing.how_sure(trust, score, vol, cfg) == sure and sizing.my_copy(s, 100) == mine


@pytest.mark.parametrize("ic,days,trust,chance", [(0, 0, .0200, 75), (.05, 252, .0279, 86), (0, 252, .0147, 72),
                                                  (-.05, 252, .0015, 52), (.05, 756, .0356, 96)])
def test_trust(ic, days, trust, chance):
    t, _, c = core.trust_of(ic, .10, days, 63, .02, .03, .10)
    assert round(t, 4) == trust and round(100 * c) == chance


def test_picking_when_the_money_runs_out(cfg):
    a, d = cfg["account"], cfg["decisions"]
    rows = dict(A=(3.2, .30), B=(2.6, .25), C=(2.2, .45), D=(1.9, .60), E=(1.7, .30), H=(2.9, .18), I=(2.5, .20), J=(2.4, .22),
                K=(2.3, .24), L=(2.1, .20), M=(2.0, .21), F=(.4, .30), G=(.1, .30))
    held = dict(F=.06, G=.05)
    n = len(rows)
    s, v = np.array(list(rows.values())).T
    t, _ = core.pick(s, v, np.array([held.get(k, 0.) for k in rows]), np.ones(n, bool), np.ones(n), np.full(n, -1), np.zeros((n, 0), bool),
                     np.zeros(n), .03, 1.0, 63., a["max_position"], .80, 9., 9., 12, a["min_position"], a["min_change"], a["kelly_fraction"],
                     d["enter_score"], d["exit_score"], d["min_edge"], d["held_head_start"], d["min_trust"], False)
    got = {k: round(20000 * x) for k, x in zip(rows, t)}
    assert got == dict(A=2000, B=2000, C=1467, D=0, E=0, H=2000, I=2000, J=2000, K=2000, L=2000, M=533, F=0, G=0)


def test_limits_hold_for_thousands_of_random_inputs(cfg):
    a, d = cfg["account"], cfg["decisions"]
    r = np.random.default_rng(1)
    for _ in range(4000):
        n = int(r.integers(5, 60))
        k = int(r.integers(0, 5))
        held = np.where(r.random(n) < .2, r.uniform(0, .10, n), 0.)
        other = np.where(r.random(n) < .2, .05, 0.)
        sector, themes = r.integers(-1, 11, n), r.random((n, k)) < .2
        room = float(r.uniform(.2, .7))
        s = r.normal(1.5, 1.2, n)
        s[r.random(n) < .1] = np.nan
        t, _ = core.pick(s, r.uniform(.18, .8, n), held, r.random(n) < .9, r.choice([1., .5, .25], n), sector, themes, other,
                         float(r.uniform(-.01, .08)), room, 63., a["max_position"], a["max_active"], a["max_sector"], a["max_theme"],
                         a["max_holdings"], a["min_position"], a["min_change"], a["kelly_fraction"], d["enter_score"], d["exit_score"],
                         d["min_edge"], d["held_head_start"], d["min_trust"], bool(r.random() < .2))
        assert (t >= 0).all() and (t > 0).sum() <= a["max_holdings"]
        slack = a["min_change"]
        moved = (t > 0) & (t != held)                  # a held stock may drift a little past a line before it is worth a ticket
        assert (t[moved] + other[moved] <= a["max_position"] + 1e-9).all()
        assert (t[moved] >= a["min_position"] - 1e-9).all()
        kept = int(((t > 0) & ~moved).sum())
        assert t.sum() <= min(a["max_active"], room) + slack * kept + 1e-9
        for q in range(11):
            if moved[sector == q].any():
                assert (t + other)[sector == q].sum() <= a["max_sector"] + slack * kept + 1e-9
        for j in range(k):
            if moved[themes[:, j]].any():
                assert (t + other)[themes[:, j]].sum() <= a["max_theme"] + slack * kept + 1e-9
