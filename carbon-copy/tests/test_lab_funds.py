"""Round 13: funds and their twins. A planted gap must be found, and only with what was known on that day."""
import numpy as np
import pytest

from engine import lab_funds as L

G = np.random.default_rng(5)
DAYS = np.array([d for d in np.arange("2000-01-01", "2008-01-01", dtype="datetime64[D]") if np.is_busday(d)])


def world(gap=True, n=40):
    """40 funds in 2 families. Each price is its basket times a gap that closes by half in 40 days, or never."""
    market = G.normal(.0004, .01, (len(DAYS), 2))
    basket = np.cumsum(np.concatenate([market[:, [k]] + G.normal(0, .002, (len(DAYS), n // 2)) for k in (0, 1)], 1), 0)
    g = np.zeros(basket.shape)
    for i in range(1, len(DAYS)):
        g[i] = g[i - 1] * (.983 if gap else 1) + G.normal(0, .008, n)
    c = 10 * np.exp(basket + g)
    f = c / c[0]
    spy = np.exp(np.cumsum(market[:, 0])) * 100
    return DAYS, [f"F{j}" for j in range(n)], c, c.copy(), np.full(c.shape, 1e6), f, spy, spy.copy()


def test_twins_come_from_the_same_family():
    d = world()
    ok = np.ones(40, bool)
    lag, like = L.behind(d[5], d[6], ok, 1200)
    assert (like[:20] > .8).all() and (np.abs(like[20:]) < .5).all()
    pushed = d[5].copy()
    pushed[1190:, 3] *= .9                                                 # this fund falls 10% behind
    assert L.behind(pushed, d[6], ok, 1200)[0][3] == pytest.approx(lag[3] + np.log(.9), abs=.01)


def test_a_gap_that_closes_pays_and_one_that_stays_does_not():
    paid = [L.run(world(True), 0, "all", 2003)[0] for _ in range(3)]
    none = [L.run(world(False), 0, "all", 2003)[0] for _ in range(3)]
    lead = lambda x: np.mean([(r[:, 0] - r[:, 1]).mean() * 12 for r in x])
    assert lead(paid) > .06
    assert abs(lead(none)) < .05


def test_nothing_after_the_decision_day_is_used():
    d = world()
    t = L.months(DAYS, 0)[50]
    before = L.behind(d[5], d[6], L.usable(d[2], d[4], d[5], t), t)
    f, spy, c, v = d[5].copy(), d[6].copy(), d[2].copy(), d[4].copy()
    f[t + 1:], spy[t + 1:], c[t + 1:], v[t + 1:] = 1, 1, 1, 1
    after = L.behind(f, spy, L.usable(c, v, f, t), t)
    assert np.allclose(before[0], after[0]) and np.allclose(before[1], after[1])


def test_a_dividend_counts_and_a_bad_print_does_not():
    c = np.full((60, 1), 10.)
    div = np.zeros((60, 1))
    div[30:32, 0] = .5, 0
    assert L.line(c, div, np.ones((60, 1)))[-1, 0] == pytest.approx(1.05)
    c[40] = 3.                                                             # one day at 3, then 10 again
    assert L.line(c, div, np.ones((60, 1)))[-1, 0] == pytest.approx(1.05)


def test_the_pass_rule():
    y = np.repeat(np.arange(2003, 2027), 12)
    g = np.random.default_rng(0)
    fund = g.normal(.008, .04, len(y))
    good = np.stack([fund + .005 + g.normal(0, .01, len(y)), fund - .001, fund], 1)
    assert L.verdict([(good, y)] * 4)["passed"]
    half = np.stack([fund - .001 + g.normal(0, .004, len(y)), fund - .005, fund], 1)
    v = L.verdict([(half, y)] * 4)
    assert v["real"] and not v["passed"]
