"""Round thirty-four: the biggest good ideas first. Every case here can be worked out by hand."""
import types

import numpy as np
import pytest

from engine import config, core, lab_big as B, lab_keep as K, lab_list as LL

A, D = config.load()["account"], config.load()["decisions"]
SIZE = lambda s, vol=.35, trust=.03: round(min(.25 * trust * min(s, 3) / (vol * .5), .1), 6)


def pick(score, place=None, held=(), vol=.35, trust=.03, room=.5, sector=None, other=None, allowed=None, shrink=None, holdings=8):
    """The targets by the new rule, or by today's when no stock has a place"""
    n = len(score)
    x = (np.array(score, float), np.full(n, vol), np.array(list(held) + [0.] * (n - len(held))), np.ones(n, bool) if allowed is None else np.array(allowed), np.ones(n) if shrink is None else np.array(shrink, float),
         np.full(n, -1) if sector is None else np.array(sector), np.zeros((n, 0), bool), np.zeros(n) if other is None else np.array(other, float), trust, room, 63., A["max_position"], .5, A["max_sector"], A["max_theme"],
         holdings, A["min_position"], A["min_change"], A["kelly_fraction"], D["enter_score"], D["exit_score"], D["min_edge"], D["held_head_start"], D["min_trust"], False)
    return (core.pick(*x) if place is None else B.big(*x, np.array(place, float)))[0].round(6).tolist()


def test_the_biggest_good_idea_comes_first():
    s = [2.9, 2.0, 1.8, 1.7]                                                  # the last one isn't good enough to be bought, however big it is
    assert pick(s, room=.15) == [.1, .05, 0, 0]                               # today the highest score gets the money
    assert pick(s, [.1, .5, .8, 1], room=.15) == [0, round(.15 - SIZE(1.8), 6), SIZE(1.8), 0]
    assert pick(s, [.1, .5, .8, 1]) == [.1, SIZE(2.0), SIZE(1.8), 0]          # with money for all of them the order doesn't matter
    assert pick([2.0] * 10, np.arange(10) / 9) == pytest.approx([0] * 4 + [.5 - 5 * SIZE(2.0)] + [SIZE(2.0)] * 5, abs=1e-5)      # sizes stay as they are, and the money runs out at the smallest


def test_what_is_held_stays_in_line_until_its_score_is_too_low():
    a = SIZE(1.3)
    assert pick([1.3, 2.9], [1, .5], held=[a], room=.1) == [a, round(.1 - a, 6)]             # 1.25 is enough for a stock that's held already
    assert pick([1.2, 2.9], [1, .5], held=[SIZE(1.2)], room=.1) == [0, .1]                   # under that the good ones come first
    assert pick([1.2, 2.9], [1, .5], held=[SIZE(1.2)]) == [SIZE(1.2), .1]                    # with money left it stays
    assert pick([.2, 2.9], [1, .5], held=[.05]) == [0, .1] and pick([float("nan")], [1], held=[.05]) == [0]
    assert pick([2.0, 2.0], [.5, 1], held=[SIZE(2.0)], room=SIZE(2.0)) == [0, SIZE(2.0)]     # a bigger good one takes the place of a smaller one


def test_only_the_order_is_different():
    """When the places are in the order of the scores, both rules do exactly the same"""
    r = np.random.default_rng(1)
    for _ in range(300):
        n = int(r.integers(1, 30))
        held, score = np.where(r.random(n) < .3, r.uniform(.01, .12, n), 0), r.normal(1.5, 1, n)
        s = score + D["held_head_start"] * (held > 0)
        x = dict(score=score.tolist(), held=held.tolist(), vol=float(r.uniform(.2, .6)), trust=float(r.uniform(.003, .06)), room=float(r.uniform(.1, .5)), sector=r.integers(-1, 4, n).tolist(),
                 other=np.where(r.random(n) < .2, .05, 0).tolist(), allowed=(r.random(n) < .8).tolist(), shrink=r.choice([1, .5, .25], n).tolist(), holdings=int(r.integers(2, 12)))
        assert pick(**x, place=np.argsort(np.argsort(s)) / max(1, n - 1)) == pick(**x)


def test_a_place_only_knows_the_past():
    dv = np.random.default_rng(2).uniform(1, 9, (90, 6))
    dv[:, 5] = np.nan                                                         # never traded: the smallest
    m = types.SimpleNamespace(dv=dv.copy())
    p = B.places(m, 70)
    m.dv[71:] *= 1000
    assert (B.places(m, 70) == p).all() and sorted(p) == [0, .2, .4, .6, .8, 1] and p[5] == 0
    assert (np.argsort(p[:5]) == np.argsort(dv[8:71, :5].mean(0))).all()      # 63 days, and the day itself is the last one


def scores(weeks=120, n=400, never=.3, slow=.4, p=.95, seed=3):
    r = np.random.default_rng(seed)
    base, x, out = r.standard_normal(n), r.standard_normal(n), []
    for _ in range(weeks):
        x = p * x + np.sqrt(1 - p * p) * r.standard_normal(n)
        out.append(np.sqrt(never) * base + np.sqrt(slow) * x + np.sqrt(1 - never - slow) * r.standard_normal(n))
    s = np.array(out)
    s[r.random(s.shape) < .1] = np.nan
    return s


def test_those_who_know_nothing_are_like_the_real_ones_in_everything_else():
    s = scores()
    habit, alike = B.habits(s)
    f = B.made_up(s, habit, 7)
    assert (np.isnan(f) == np.isnan(s)).all()                                 # a stock without a score has none here either
    for a, b in zip(s, f):
        assert (np.sort(a[np.isfinite(a)]) == np.sort(b[np.isfinite(b)])).all()          # the same scores every week
    q = np.isfinite(s)
    assert abs(np.corrcoef(s[q], f[q])[0, 1]) < .06                           # but for other companies
    again = B.habits(f)[1]
    assert np.abs(np.array(again) - alike).max() < .06                        # and they change their minds as slowly
    assert (np.nan_to_num(B.made_up(s, habit, 7)) == np.nan_to_num(f)).all() and not (np.nan_to_num(B.made_up(s, habit, 8)) == np.nan_to_num(f)).all()


def test_how_slowly_minds_change():
    (never, slow, p, q), alike = B.habits(scores(weeks=200))
    assert np.abs(np.array(alike) - [.3 + .4 * .95 ** k for k in B.LAGS]).max() < .04
    assert np.abs(np.array([never + slow * p ** k + (1 - never - slow) * q ** k for k in B.LAGS]) - alike).max() < .03
    r = np.random.default_rng(4)
    assert max(np.abs(B.habits(r.standard_normal((80, 400)))[1])) < .03       # a new mind every week
    assert min(B.habits(np.tile(r.standard_normal(400), (80, 1)))[1]) > .999  # never a new one


def half(score, move, fund, first=False, place=None, trust=.03, vol=.35):
    s = np.array(score, float)
    G, N = s.shape
    rule, cost, fund_cost = B.numbers(config.load())
    return B.play(s, np.full((G, N), vol), np.zeros((G, N)) if place is None else np.array(place, float), np.full(N, -1), np.full(G, trust), np.array(move, float), np.array(fund, float), first, rule, cost, fund_cost)


def test_the_small_copy_of_the_half_by_hand():
    c, f, a = A["cost_per_side"], A["fund_cost"], 2 * SIZE(2.0)               # 8.6% of the account is 17.1% of this half
    assert half([[2.0]], [[.1]], [.02])[0] == pytest.approx((1 - c * a - f * (1 - a)) * (a * 1.1 + (1 - a) * 1.02))
    assert half([[1.0]], [[.1]], [.02])[0] == pytest.approx((1 - f) * 1.02)   # nothing good enough: everything stays in the fund
    assert half([[2.0]], [[.1]], [.02], trust=.001)[0] == pytest.approx((1 - f) * 1.02)
    first = (1 - c * a - f * (1 - a)) * (a * 1.1 + (1 - a) * 1.02)
    now = a * 1.1 / (a * 1.1 + (1 - a) * 1.02)                                # what grew is kept: the difference is under 6% of this half
    assert half([[2.0], [2.0]], [[.1], [0]], [.02, 0])[0] == pytest.approx(first)
    assert half([[2.0], [.1]], [[.1], [0]], [.02, 0]) == pytest.approx((first * (1 - c * now - f * now), a + now), abs=1e-5)       # sold, and the money goes back into the fund


def test_money_never_comes_from_nothing():
    """The targets can add up to more than 100%, because a stock that's kept keeps its size. The first version of the small copy paid itself the extra, 2% to 5% a year."""
    r = np.random.default_rng(6)
    s, vol, place = scores(weeks=150, n=300) * 1.2 + .4, r.uniform(.2, .6, (150, 300)), r.random((150, 300))
    for size in K.SIZES:
        rule = B.numbers(K.settings("today", size))[0]
        for first in (False, True):
            for up in (0.0, .01):                                             # when everything moves alike, every choice ends the same
                x = B.play(s, vol, place, np.full(300, -1), np.full(150, .03), np.full((150, 300), up), np.full(150, up), first, rule, 0.0, 0.0)
                assert x[0] == pytest.approx((1 + up) ** 150) and x[1] > 5


def test_when_the_money_runs_out_the_new_buy_gets_less():
    w, s, vol = 5 * [.2] + [0], np.array([[2.9] * 5 + [0], [2.9] * 5 + [2.95]]), np.full((2, 6), .35)
    vol[1, 5] = 2.6                                                           # a wild one, so it only gets a small part: about 5% of the half
    rule = B.numbers(config.load())[0]
    new = pick([2.95], vol=2.6)[0] * 2
    assert .03 < new < .06 and sum(w) == 1                                    # five stocks fill the half, all of them are kept, and there's nothing left for the sixth
    x = B.play(s, vol, np.zeros((2, 6)), np.arange(6), np.full(2, .03), np.array([[0] * 6, [0] * 5 + [1.0]]), np.zeros(2), False, rule, 0.0, 0.0)
    assert x[0] == pytest.approx(1) and x[1] == pytest.approx(1)


def test_the_small_copy_follows_the_rule_it_is_given():
    s, move, place = [[2.9] * 6 + [1.8] * 3], [[0] * 6 + [.5] * 3], [np.arange(9) / 8]
    assert half(s, move, [0.], False, place)[0] < 1 < half(s, move, [0.], True, place)[0]
    assert half(s, move, [0.], True, place)[0] == pytest.approx((1 - A["cost_per_side"]) * (1 + .5 * 6 * SIZE(1.8)), abs=1e-6)


def test_what_happened_between_two_decisions(tmp_path):
    """Bought at the next day's average price, held until the day after the next decision, and the last one until the last close"""
    r = np.random.default_rng(5)
    f = np.exp(np.cumsum(r.normal(0, .01, (100, 3)), 0))
    spy = np.exp(np.cumsum(r.normal(0, .01, 100)))
    m = types.SimpleNamespace(f=f, avg=f * 1.01, dv=np.ones((100, 3)), spy=spy, spy_avg=spy * .99, sector=[0, 1, 1])
    m.avg[76, 2] = np.nan                                                     # it didn't trade that day: the last price counts
    say = lambda ok: types.SimpleNamespace(ok=np.array(ok), score=np.array([1., 2., 3.]), vol=np.full(3, .3))
    B.write_down(m, types.SimpleNamespace(preds=[(70, say([True] * 3)), (75, say([True, False, True])), (80, say([True] * 3))], trusts=[.01, .02, .03]), 80, tmp_path / "x.npz")
    x = np.load(tmp_path / "x.npz")
    assert x["score"].shape == (2, 3) and np.isnan(x["score"][1, 1]) and x["trust"].tolist() == [.01, .02]       # nothing follows the decision on the last day
    assert x["move"][0, :2] == pytest.approx(m.avg[76, :2] / m.avg[71, :2] - 1) and x["move"][0, 2] == pytest.approx(f[76, 2] / m.avg[71, 2] - 1)
    assert x["move"][1, :2] == pytest.approx(f[80, :2] / m.avg[76, :2] - 1)
    assert x["fund"].tolist() == pytest.approx([m.spy_avg[76] / m.spy_avg[71] - 1, spy[80] / m.spy_avg[76] - 1])


def result(end, low=1.0, fund=1.2):
    return dict(half=[low, end], fund=[1.0, fund], all=[1.0, end], orders=10)


def runs(slices, real, low=1.0):
    """One pair (today, the biggest first) for each of the four periods, in both sizes"""
    return {f"p{i}": {k: {"real today": result(a), "real big": result(b, low), "slices today": result(c), "slices big": result(d)} for k in LL.LATE} for i, ((c, d), (a, b)) in enumerate(zip(slices, real))}


def test_the_pass_rule():
    same, good = [(1.2, 1.2)] * 4, [(1.2, 1.1), (1.1, 1.3), (1.1, 1.3), (1.1, 1.3)]
    fails = lambda *a, beats=.95, **k: [q for q, x in B.judge(runs(*a, **k), {"slices big": dict(beats=beats)})["rule"].items() if not x]
    assert fails(good, same) == [] and B.judge(runs(good, same), {"slices big": dict(beats=.9)})["passed"]
    fund, today, blind, less, deep = B.judge(runs(good, same), {"slices big": dict(beats=.9)})["rule"]
    assert fails(good, same, beats=.89) == [blind]
    assert fails([(1.1, 1.2)] * 4, same) == [fund]                            # as much as the fund isn't more
    assert fails([(1.2, 1.1), (1.2, 1.2), (1.1, 1.6), (1.1, 1.6)], same) == [today]                 # 2 of 4 periods, and a tie is no win
    assert fails([(1.2, 1.9), (1.1, 1.19), (1.1, 1.19), (1.1, 1.19)], same) == [fund]               # the early years don't count here
    assert less in fails(good, [(1.2, 1.1)] * 4) and fails(good, same, low=.95) == [deep]


def test_how_many_of_those_who_know_nothing_do_worse():
    got = {(k, late): {"slices big": (.1 * late, [0., .2, .4, .9])} for k in (1, 2) for late in (0, 1, 2, 3)}      # .3 in two periods, as the middle of the four days
    x = B.compare(got)["slices big"]
    assert x["real"] == pytest.approx(.3) and x["middle"] == pytest.approx(.6) and x["beats"] == .25


def test_the_program_itself_is_not_changed():
    assert core.pick is K.PLAIN and (B.EARLY[3] < LL.ERAS[0][2]) and [e[0] for e in LL.ERAS] == ["Apr 2012 to 2016", "2017 to Nov 2020", "2021 to Nov 2026"]
