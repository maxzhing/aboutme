"""The engine against the starter kit on real past prices, and proof that no decision can see the future."""
import ast
from pathlib import Path

import numpy as np
import pytest

from engine import config, history, rider, score, short
from engine.market import Market
from tests.conftest import ROOT, needs_history


@needs_history
@pytest.mark.parametrize("which", ["old", "new"])
def test_rider_and_short_term_pick_the_same_stocks_as_the_starter_kit(cfg, which):
    modes = history.starter()
    s, m = modes.Stocks(which), history.load(which)
    s.inn = np.zeros_like(s.inn)
    s.inn[:len(m.days)] = m.member                                       # the kit's own list has companies in it that joined years later (engine/lab_members.py)
    ends = s.months("2002-01-01" if which == "old" else "2019-06-01", "2020-10-31" if which == "old" else "2026-11-01")
    for t in ends[np.linspace(0, len(ends) - 1, 12).astype(int)]:
        v = m.as_of(int(t))
        ok = m.member[t]
        got = [p["i"] for p in rider.picks(v, ok, 5, 5)]
        assert got == s.picks(t, 5, 5) and len(got) == 10
        assert [p["i"] for p in rider.picks(v, ok, 3, 2)] == s.picks(t, 3, 2)
        assert rider.crash(v, 24) == bool(s.wait(t))


@needs_history
def test_rider_waits_in_the_fund_after_a_24_month_fall(cfg):
    m = history.load("old")
    v = m.as_of("2009-03-06")
    assert rider.decide(v, m.member[v.t], cfg) == dict(wait=True, picks=[]) == short.decide(v, m.member[v.t], cfg)
    v = m.as_of("2017-03-31")
    assert not rider.decide(v, m.member[v.t], cfg)["wait"]


def test_a_company_in_trouble_is_replaced_by_the_next_in_line(cfg):
    from tests.world import small_market
    m = small_market()
    v = m.as_of(len(m.days) - 1)
    ok = np.ones(v.n, bool)
    first = rider.picks(v, ok, 3, 2)
    again = rider.picks(v, ok, 3, 2, blocked={first[0]["i"]})
    assert first[0]["i"] not in [p["i"] for p in again] and again[0]["industry"] == first[0]["industry"] and len(again) == 5


@needs_history
def test_price_analysts_match_the_starter_kit(cfg):
    """Same clues, same z-scores, on 6 dates."""
    import sys
    history.starter()
    import signals as g
    z = dict(np.load(Path(history.folder()) / "inputs.npz"))
    cut = slice(2400, 3000)
    small = {k: (z[k][cut] if z[k].ndim == 2 and z[k].shape[0] == len(z["days"]) else z[k]) for k in z}
    small["days"], small["spy"], small["vix"] = z["days"][cut], z["spy"][:, cut], z["vix"][cut]
    m = history.load("old")
    small["inn"] = m.member[cut]                                         # the right list, as above
    b = g.build(small)
    names = dict(near_high=("trend", "high"), smooth=("trend", "smooth"), r12_1=("trend", "year"), r6_1=("trend", "half"), resid=("trend", "own"),
                 rev5=("trend", "week"), idio=("stability", "swings"), maxday=("stability", "jump"), beta1=("stability", "beta"))
    for k in range(5, len(b["W"]), 12):
        v = m.as_of(int(b["W"][k]) + 2400)
        ok = v.eligible(cfg) & (v.raw[-1] > 5.5)             # the kit applies a price floor to split-adjusted prices; the engine doesn't
        assert np.array_equal(ok, b["ok"][k])
        _, zs, _ = score.analyst_scores(v, ok, only=("trend", "stability", "candles"))
        for q, (a, s) in names.items():
            assert np.allclose(zs[a][s], b["S"][b["names"].index(q), k], atol=1e-4, equal_nan=True), q
        got, want = zs["candles"]["patterns"], b["S"][9, k]
        both = np.isfinite(got)
        assert np.array_equal(both, np.isfinite(want)) and np.allclose(got[both], want[both], atol=1e-3)
        assert np.allclose(v.vol(ok, cfg)[ok], b["vol"][k][ok], atol=1e-6)


@needs_history
def test_no_peeking(cfg):
    """Scramble everything after a date. Every score and pick up to that date must stay exactly the same."""
    m = history.load("old")
    votes = config.brain()["votes"]
    r = np.random.default_rng(0)
    cut = 3600
    parts = {}
    for k in ("o", "h", "l", "c", "v", "raw", "dv", "avg"):
        x = getattr(m, k).copy()
        x[cut + 1:] *= r.uniform(.5, 2, x[cut + 1:].shape)
        parts[k] = x
    spy, spa = m.spy.copy(), m.spy_avg.copy()
    spy[cut + 1:] *= r.uniform(.5, 2, len(spy) - cut - 1)
    spa[cut + 1:] *= 3
    twin = Market(m.days, m.syms, parts["o"], parts["h"], parts["l"], parts["c"], parts["v"], parts["raw"], parts["dv"], spy, spa,
                  avg=parts["avg"], sector=m.sector, sectors=m.sectors, industry=m.industry, industries=m.industries, member=m.member, vix=m.vix, raw_known=False)
    for t in (2000, 3000, 3599, 3600):
        a, b = m.as_of(t), twin.as_of(t)
        x, y = score.score_all(a, cfg, votes), score.score_all(b, cfg, votes)
        assert np.array_equal(x.score, y.score, equal_nan=True) and np.array_equal(x.vol, y.vol, equal_nan=True)
        assert rider.decide(a, x.ok, cfg) == rider.decide(b, y.ok, cfg)
    x, y = score.score_all(m.as_of(3650), cfg, votes), score.score_all(twin.as_of(3650), cfg, votes)
    assert not np.array_equal(x.score, y.score, equal_nan=True), "the scramble did nothing, so this test proves nothing"


@needs_history
def test_the_price_floor_does_not_peek_at_later_splits(cfg):
    """Apple traded near $32 in 2004, but the free history shows $0.58 because of splits years later. It must still count."""
    v = history.load("old").as_of("2004-06-30")
    assert v.raw[-1][v.at["AAPL"]] < 1 and v.eligible(cfg)[v.at["AAPL"]]


def test_deciding_code_never_imports_the_answer_key():
    files = [ROOT / "engine" / f for f in ("market.py", "book.py", "fundamentals.py", "score.py", "rider.py", "short.py", "picks.py",
                                           "skeptic.py", "core.py", "sizing.py", "odds.py", "themes.py", "text.py")]
    files += sorted((ROOT / "engine" / "analysts").glob("*.py"))
    for f in files:
        for node in ast.walk(ast.parse(f.read_text())):
            names = [a.name for a in node.names] if isinstance(node, (ast.Import, ast.ImportFrom)) else []
            names.append(getattr(node, "module", "") or "")
            assert not any("answers" in x or "learn" in x for x in names if x), f"{f.name} can see the answer key"


def test_the_labs_rider_is_the_starter_kits_rider():
    """The search is only worth something if its yardstick is the real Rider."""
    from engine import lab
    if not history.ready():
        pytest.skip("needs the free price history")
    s, m, (_, k, a, b) = history.starter().Stocks("new"), history.load("new"), lab.ERAS[2]
    x, y = s.run(s.months(a, b, 5), 5, 5), lab.run(lab.prepare(m, 5, a, b), [lab.TODAY])[0]
    assert len(x) == len(y) and np.abs(x - y).max() < 1e-9
