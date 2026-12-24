"""The learning lab never sees the future, and its small parts add up."""
import numpy as np
import pytest

from engine import config, demo, lab_learn as L

DAYS = np.array([f"2010-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)])


def test_a_machine_only_learns_from_results_that_were_known(monkeypatch):
    assert L.known(DAYS, "2010-01-01", 1) == DAYS[22] and L.known(DAYS, "2010-12-20", 1) == "9999"
    seen = []

    class Spy:
        def __init__(self, **k): pass
        def fit(self, X, y): seen.append(set(np.round(X[:, 0]).astype(int))); return self
    monkeypatch.setattr("sklearn.linear_model.Ridge", Spy)
    monkeypatch.setattr("sklearn.ensemble.HistGradientBoostingRegressor", Spy)
    days = np.r_[DAYS, [d.replace("2010", "2011") for d in DAYS]]
    lines = [(d, np.ones(60, bool), np.full((60, 2), i, "f4"), {1: np.linspace(-.5, .5, 60), 3: np.linspace(-.5, .5, 60)}) for i, d in enumerate(days)]
    L.learn([(days, lines)], 3, 2011)
    last = max(seen[0])
    assert days[last + 1 + 63] < "2011-01-01" <= days[last + 2 + 63]


def test_switching_only_looks_back():
    rng = np.random.default_rng(1)
    before, now, b0, b1 = rng.normal(.01, .05, (300, 40)), rng.normal(.01, .05, (300, 30)), rng.normal(0, .02, 40), rng.normal(0, .02, 30)
    a = L.switching(before, now, b0, b1)
    changed = now.copy()
    changed[:, 20:] = rng.normal(.5, .1, (300, 10))
    assert np.allclose(a[:, :20], L.switching(before, changed, b0, b1)[:, :20]) and a.shape == (len(L.SWITCH), 30)


@pytest.mark.filterwarnings("ignore")
def test_the_riders_never_use_a_later_list(cfg):
    m = demo.small_market(n=90, years=3.4)
    m.member = np.isfinite(m.c)
    first, last = str(m.days[400]), str(m.days[600])
    single, four, fund = L.riders(m, first, last, cfg)
    assert len(single) == 4 and len(four) == len(fund) == 200 and .3 < four[-1] < 4
    m2 = demo.small_market(n=90, years=3.4)
    m2.member = np.isfinite(m2.c)
    r = np.random.default_rng(3).uniform(.5, 2, m2.f.shape[1])
    for x in (m2.f, m2.avg):
        if x is not None:
            x[520:] = x[520:] * r
    s2, f2, _ = L.riders(m2, first, last, cfg)
    assert np.allclose(four[:118], f2[:118]) and all(np.allclose(a[:118], b[:118]) for a, b in zip(single, s2)) and not np.allclose(four[125:], f2[125:])
