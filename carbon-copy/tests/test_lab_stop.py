"""Round thirty-eight: the analysts' brake on the Rider and on short term."""
import numpy as np
import pytest

from engine import config, lab_fresh as F, lab_stop as X


def test_the_brake_by_hand():
    r, f = np.array([.1, -.1, -.15, .5, .5, .3, .2]), np.array([0., .02, .02, .01, .03, .04, .05])
    out, hit = X.stop(r, f, far=.2, wait=2, side=.001)
    assert hit == [2]                                                         # after the third month: 0.9/1.02 * 0.85/1.02 = 0.735 of its best point
    assert out[:3].tolist() == pytest.approx(r[:3].tolist())                  # the loss that set it off is in the result
    assert out[3] == pytest.approx(.998 * 1.01 - 1) and out[4] == pytest.approx(.03)      # two months in the fund, the way there costs 0.2%
    assert out[5] == pytest.approx(.998 * 1.3 - 1) and out[6] == pytest.approx(.2)        # and back, which costs the same
    assert X.after(r, f, hit, wait=2) == [pytest.approx(1.5 * 1.5 / (1.01 * 1.03) - 1)]


def test_it_starts_anew_after_the_wait():
    r, f = np.r_[-.25, np.zeros(6), -.1, -.15, np.zeros(9)], np.zeros(18)
    assert X.stop(r, f)[1] == [0, 8]                                          # 0.9 * 0.85 = 0.765 of the new best point, not of the old one
    assert X.stop(np.full(30, .01), np.full(30, .01))[1] == []
    assert X.stop(np.r_[-.1, np.zeros(5)], np.zeros(6))[1] == []


def test_it_never_looks_ahead():
    rng = np.random.default_rng(4)
    r, f = rng.normal(0, .08, 200), rng.normal(0, .03, 200)
    s = r.copy()
    s[120:] = rng.normal(0, .08, 80)
    assert (X.stop(r, f)[0][:120] == X.stop(s, f)[0][:120]).all() and X.stop(r, f)[1]


def test_the_numbers_are_the_ones_of_the_analysts():
    b = config.load()["brakes"]
    assert X.FAR == b["behind_sp500"] and X.WAIT * 21 == b["out_days"]
    assert [x[2] for x in F.PERIODS[-X.LATER:]] == ["2012-12-28", "2020-12-28"]   # these two sets begin with 2013 and 2021


def test_several_sets_in_a_row():
    a, b = np.array([-.3, .1, .1]), np.array([.1, .1, .1])
    x = X.braked({"p": {"the Rider": [(a, np.zeros(3))]}, "q": {"the Rider": [(b, np.zeros(3))]}}, "the Rider", 0, ["p", "q"])
    assert x["hit"] == 1 and x["after"] == [pytest.approx(.21)]
    assert x["brake"] == pytest.approx((.7 * .998 * 1.1 ** 3) ** 2 - 1) and x["without"] == pytest.approx((.7 * 1.1 ** 5) ** 2 - 1)      # 6 months, so a year is the square. The second set begins without a brake
    assert x["behind"] == (pytest.approx(.3), pytest.approx(1 - .7 * .998))


def test_the_pass_rule():
    n = lambda more, behind=.06, fall=0.: {"more": more, "behind less": behind, "fall less": fall}
    failed = lambda a, parts, b, later: [k[0] for k, v in X.judge(a, dict(enumerate(parts)), b, later).items() if not v]
    good = [n(.01), n(0), n(-.01)]
    assert failed(n(.003), good, n(.003), n(0)) == []
    assert failed(n(.002), good, n(.003), n(0)) == ["1"] and failed(n(.003), [n(.01), n(-.01), n(-.01)], n(.003), n(0)) == ["2"]
    assert failed(n(.003), good, n(.002), n(0)) == ["3"] and failed(n(.003), good, n(.003), n(-.001)) == ["3"]
    assert failed(n(.003, .04), good, n(.003), n(0)) == ["4"] and failed(n(.003), good, n(.003, fall=-.04), n(0)) == ["5"]
