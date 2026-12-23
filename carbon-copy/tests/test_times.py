"""The test of buying times can't see ahead, finds a real effect, and finds nothing in noise."""
import numpy as np
import pytest

from engine import lab_times as lab


def world(seed=0, S=16, D=420, back=0.0):
    """Made-up bars. back: how much of a stock's morning move comes undone in the afternoon."""
    rng = np.random.default_rng(seed)
    step = rng.normal(0, .003, (S, D, lab.BARS)) + rng.normal(0, .001, (1, D, lab.BARS))
    if back:
        step[1:, :, 13:] -= back * step[1:, :, :8].sum(-1, keepdims=True) / 13
    p = 100 * np.exp(np.cumsum(step.reshape(S, -1), 1)).reshape(S, D, lab.BARS)
    o = np.concatenate([np.full((S, 1), 100.), p.reshape(S, -1)[:, :-1]], 1).reshape(p.shape)
    return np.stack([o, np.maximum(o, p) * 1.0005, np.minimum(o, p) * .9995, p, np.full(p.shape, 1000.), (o + p) / 2], -1)


def test_a_look_never_sees_what_comes_after_it():
    x = world(D=80)
    y = x.copy()
    y[:, 79, 11:] *= 1.07                                          # change the last day from noon-ish on
    a, b = lab.facts(x), lab.facts(y)
    for k in ("now", "hi", "lo"):
        assert np.array_equal(a[k][:, 79, :11], b[k][:, 79, :11])
    for k in ("open", "prev", "usual"):
        assert np.array_equal(a[k], b[k], equal_nan=True)


def test_noise_does_not_pass_and_a_real_effect_does():
    assert not lab.judge(lab.scores(lab.facts(world())), tries=60)["passed"]
    J = lab.judge(lab.scores(lab.facts(world(back=1.0))), tries=60)
    assert J["passed"] and J["recipe"][0] == "wait" and J["recipe"][2] == -1


def test_the_score_is_the_price_paid_against_the_average():
    x = world(D=70)
    f, E = lab.facts(x), lab.scores(lab.facts(x), [("at", 5)])
    d = 69
    avg = (x[:, d, :, 5] * x[:, d, :, 4]).sum(-1) / x[:, d, :, 4].sum(-1)
    want = (avg[1:] / x[1:, d, 5, 0]) / (avg[0] / x[0, d, 5, 0]) - 1
    assert E[0, d] == pytest.approx(want.mean()) and len(lab.RECIPES) == 121 and f["now"].shape == (16, 70, 26)


def test_bars_land_on_new_york_time():
    row = lambda t: dict(t=t, o=1., h=2., l=.5, c=1.5, v=10, vw=1.2)
    from datetime import datetime
    from engine import cal
    ms = lambda *a: datetime(*a, tzinfo=cal.ET).timestamp() * 1000
    g = lab.grid([row(ms(2026, 7, 6, 9, 30)), row(ms(2026, 12, 7, 15, 45)), row(ms(2026, 12, 7, 16, 0)), row(ms(2026, 12, 7, 8, 0))])
    assert np.isfinite(g["2026-07-06"][:, 0]).nonzero()[0].tolist() == [0] and np.isfinite(g["2026-12-07"][:, 0]).nonzero()[0].tolist() == [25]
