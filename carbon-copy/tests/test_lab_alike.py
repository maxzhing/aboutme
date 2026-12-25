"""Round twenty-eight: funds that move like the S&P 500, at the turn of the year. Made-up prices, results worked out by hand."""
import json

import numpy as np
import pytest

from engine import config, lab_alike as A, lab_funds as F, lab_yearend as Y

DAYS = np.arange(np.datetime64("2000-01-03"), np.datetime64("2026-03-01"))
DAYS = DAYS[np.is_busday(DAYS)]


def world(n=30, like=14, seed=3):
    """The first funds move like the S&P 500, each one with a little more noise of its own than the one before. The others do what they want."""
    r = np.random.default_rng(seed)
    m = r.normal(0, .006, len(DAYS))
    own = r.normal(0, 1, (len(DAYS), n)) * np.array([.0004 * (i + 1) if i < like else .006 for i in range(n)])
    c = 20 * np.exp(np.cumsum(m[:, None] * (np.arange(n) < like) + own, 0) * .5)
    spy = 100 * np.exp(np.cumsum(m) * .5)
    return DAYS, [f"F{i}" for i in range(n)], c, c.copy(), np.full(c.shape, 1e6), c / c[0], spy, spy.copy()


def test_the_funds_that_move_like_the_market():
    d = world()
    w = Y.windows(DAYS)[5]
    ok = F.usable(d[2], d[4], d[5], w[2])
    like = F.behind(d[5], d[6], ok, w[2])[1]
    got = A.alike(d)(d[5], ok, w[1], w[2], 10)
    assert len(got) == 10 and set(got) <= set(range(14)) and got == sorted(got, key=lambda j: -like[j]) and min(like[got]) >= max(like[[j for j in range(14) if j not in got]])
    worst = A.alike(d, worst=True)(d[5], ok, w[1], w[2], 10)
    year = d[5][w[2]] / d[5][w[1]]
    assert worst == sorted(range(14), key=lambda j: year[j])[:10]
    ok[got[0]] = False
    assert got[0] not in A.alike(d)(d[5], ok, w[1], w[2], 10)
    few = world(like=4)
    assert sorted(A.alike(few)(few[5], F.usable(few[2], few[4], few[5], w[2]), w[1], w[2], 10)) == [0, 1, 2, 3]                                       # the others aren't alike enough, so their places stay empty


def test_the_whole_account():
    few = world(like=4)
    w = Y.windows(DAYS)[5]
    mid = Y.average_price(few[2], few[3], few[5])
    r = Y.turn(few, mid, w, pick=A.alike(few))
    keep, market = .9985 / 1.0015 * .9999 ** 2, few[7][w[4]] / few[7][w[3]]
    assert len(r["picks"]) == 4 and r["lead"] == pytest.approx(sum(mid[w[4], j] / mid[w[3], j] * keep - market for j in range(4)) / 10)               # six tenths stay in the S&P 500 fund and make no difference


def test_no_look_into_the_future():
    d, w = world(), Y.windows(DAYS)[5]
    ok = F.usable(d[2], d[4], d[5], w[2])
    before = A.alike(d)(d[5], ok, w[1], w[2], 10)
    for x in (d[2], d[3], d[5], d[6], d[7]):
        x[w[2] + 1:] *= np.random.default_rng(1).uniform(.2, 3, x[w[2] + 1:].shape)
    assert A.alike(d)(d[5], F.usable(d[2], d[4], d[5], w[2]), w[1], w[2], 10) == before


def test_the_rule():
    rows = lambda lead: [dict(year=2002 + i, lead=x, over=0.) for i, x in enumerate(lead)]
    good = [.03, .02, .01, -.01] * 6
    assert A.verdict(rows(good), [.001] * 11)["passed"]
    assert A.verdict(rows(good), [.001] * 10 + [.02])["parts"] == [True, True, True, True, False]                                                       # another month was better
    weak = [.05, .04, -.015, -.015] * 6
    assert 2 <= Y.verdict(rows(weak))["t"] < 3 and A.verdict(rows(weak), [0.])["parts"] == [False, True, False, True, True]                             # a t of 2 isn't enough here
    assert A.verdict(rows([.03, .02, .01, -.01] * 4 + [-.001] * 8), [0.])["parts"][1:3] == [False, False]


def test_the_whole_program_on_made_up_numbers(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(F, "load", world)
    monkeypatch.setattr(config, "data_dir", lambda *a: tmp_path)
    A.main()
    text, out = capsys.readouterr().out, json.load(open(tmp_path / "alike.json"))
    assert out["rule"]["n"] == 24 == len(out["rows"]) and len(out["months"]) == 11 and len(out["information"]) == 3 and "end of month 11" in text
    assert not out["rule"]["passed"] and abs(out["rule"]["lead"]) < .01 and all(len(r["picks"]) == 10 for r in out["rows"])
