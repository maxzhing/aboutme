"""The test of selling hours can't see ahead, finds a real effect, and finds nothing in noise."""
import numpy as np
import pytest

from engine import lab_sells, lab_times as lab

from .test_times import world


def test_a_sale_never_sees_what_comes_after_it():
    x = world(D=90)
    y = x.copy()
    y[:, 89, 14:] *= 1.2                                                       # the last afternoon changes, so a sale at 10:45 or 12:45 that day must not
    a, b = lab.facts(x), lab.facts(y)
    how = lambda f: f["now"][:, 89, lab_sells.HOURS[:3]]
    assert np.array_equal(how(a), how(b)) and lab_sells.HOURS.tolist() == [1, 5, 9, 13, 17, 21, 25]


def test_the_score_is_the_fund_against_what_was_sold():
    x = world(D=80)
    f, close = lab.facts(x), lab_sells.closes(x)
    day, five = lab_sells.stops(f, close, [(-1, 1., 1), (-1, 1., 5)])
    d = next(d for d in range(64, 80) if np.isfinite(day[d]))
    fund = f["now"][0] / f["prev"][0][:, None] - 1
    got = []
    for s in range(1, 16):
        how = (f["now"][s, d] / f["prev"][s, d] - 1 - fund[d]) / f["usual"][s, d]
        k = next((k for k in lab_sells.HOURS if how[k] <= -1), None)
        if k is not None:
            got.append(close[0, d] / f["now"][0, d, k] - close[s, d] / f["now"][s, d, k] - .001)
    assert day[d] == pytest.approx(np.mean(got)) and np.isfinite(five).sum() >= np.isfinite(day).sum()


def test_noise_does_not_pass_and_a_real_effect_does():
    def judge(x):
        return lab_sells.judge(lab_sells.stops(lab.facts(x), lab_sells.closes(x)), tries=60, least=40)
    assert not judge(world(D=500))["passed"]
    K = judge(world(D=500, back=-1.5))                                          # a morning move that keeps going all afternoon
    assert K["passed"] and K["recipe"][0] == -1 and K["recipe"][2] == 1
