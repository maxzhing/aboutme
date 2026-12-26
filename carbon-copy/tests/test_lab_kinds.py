"""Round thirty-seven: own the kind of fund that grew the most in the last 12 months."""
import numpy as np
import pytest

from engine import lab_kinds as X


def test_the_six_kinds():
    v = np.arange(25.)[None]                                                  # smallest and most expensive group first
    assert dict(zip(X.KINDS, X.six(v)[0])) == {"big growth": 20.5, "big value": 23.5, "middle growth": 15.5, "middle value": 18.5, "small growth": 8.0, "small value": 11.0}


def test_it_only_looks_back():
    R = np.random.default_rng(1).normal(.01, .05, (80, 6))
    for top in X.TOPS:
        W, S = X.choose(R, top), R.copy()
        S[50:] = np.random.default_rng(2).normal(.01, .05, (30, 6))
        V = X.choose(S, top)
        assert (W[:51] == V[:51]).all() and (W[51:] != V[51:]).any()           # what happens in month 50 can only change month 51
        assert (W[:12] == 0).all() and W[12:].sum(1) == pytest.approx(1) and ((W > 0).sum(1)[12:] == top).all()


def test_it_owns_the_leader():
    R = np.full((40, 6), .01)
    R[:20, 3], R[20:, 3], R[20:, 5] = .03, 0, .06
    own = X.choose(R, 1).argmax(1)
    assert (own[12:24] == 3).all() and (own[27:] == 5).all()                   # it takes some months until the new one has grown more over a year
    assert (X.choose(R, 2)[27:, 5] == .5).all()


def test_costs_by_hand():
    R, W = np.array([[.1, 0.], [.1, 0.], [0., .2]]), np.array([[1., 0.], [1., 0.], [0., 1.]])
    r = X.money(R, W, side=.001, fee=0)
    assert r.tolist() == pytest.approx([.999 * 1.1 - 1, .1, .998 * 1.2 - 1])
    assert X.money(R, W, side=0, fee=.012)[1] == pytest.approx(.1 - .001)
    half = X.money(np.array([[.2, 0.], [0., 0.]]), np.full((2, 2), .5), side=.001, fee=0)     # back to equal parts: 0.6/1.1 and 0.5/1.1 of the money
    assert half[1] == pytest.approx(-.001 * 2 * (.6 / 1.1 - .5))


def test_numbers():
    assert X.a_year(np.full(24, .01)) == pytest.approx(1.01 ** 12 - 1) and X.fall(np.array([.1, -.5, .2])) == pytest.approx(.5)
    d = np.array([202001 + k for k in range(12)] + [202101])
    assert X.years(d, np.full(13, .01)) == {2020: pytest.approx(1.01 ** 12 - 1)}  # a year with one month doesn't count
    a = np.tile([.02, .0], 50)
    assert X.t_of(a, np.zeros(100)) == pytest.approx(np.log1p(a).mean() / np.log1p(a).std(ddof=1) * 10) and X.t_of(a, a) == 0


def test_the_same_switches_at_other_times():
    rng, R = np.random.default_rng(3), []
    for k in range(20):                                                        # each kind leads for 3 years
        m = np.full(6, .005)
        m[k % 6] = .03
        R.append(m + rng.normal(0, .005, (36, 6)))
    R = np.concatenate(R)[:, rng.permutation(6)]
    fund, W = R.mean(1), X.choose(R, 1)
    go = slice(12, None)
    lead = (np.log1p(X.money(R[go], W[go])).mean() - np.log1p(fund[go]).mean()) * 12
    other = X.moved(R[go], W[go], fund[go])
    assert len(other) == len(R) - 12 - 2 * X.SHIFT and (other < lead).mean() == 1.0


def result(**k):
    p = lambda a, f, m=.10, t=3.0, fall=.5: dict(a_year=a, fund=f, mix=m, t=t, fall=fall, fund_fall=.5)
    x = dict(parts={"all": p(.13, .10, .11), "until 1962": p(.12, .10), "1963 to 2002": p(.14, .10), "since 2003": p(.115, .10), "the last 10 years": p(.13, .12)}, t_mix=2.5, better=.97)
    for path, v in k.items():
        part, _, q = path.partition("__")
        if q:
            x["parts"][part.replace("_", " ")][q] = v
        else:
            x[path] = v
    return [n[0] for n, ok in X.judge(x).items() if not ok]


def test_the_pass_rule():
    assert result() == []
    assert result(all__a_year=.119, all__mix=.10) == ["1"] and result(all__t=2.4) == ["1"]
    assert result(until_1962__a_year=.09) == ["2"] and result(since_2003__a_year=.105) == ["3"] and result(the_last_10_years__a_year=.11) == ["3"]
    assert result(all__mix=.125) == ["4"] and result(t_mix=1.9) == ["4"]
    assert result(better=.94) == ["5"] and result(all__fall=.61) == ["6"]
