"""Learning: a simulated year against the formula written out by hand, the shadow brain, found ideas, and themes."""
import json
import math

import numpy as np
import pytest

from engine import challenger, config, history, learn, research, themes
from engine.store import Store
from tests.conftest import needs_history


def by_hand(ics, prior=.02, sd0=.03, h=63):
    n = len(ics) / h
    p0, p1 = 1 / sd0 ** 2, n / max(np.std(ics), .10) ** 2
    t, s = (prior * p0 + np.mean(ics) * p1) / (p0 + p1), math.sqrt(1 / (p0 + p1))
    return t, .5 * (1 + math.erf(t / s / math.sqrt(2)))


def grades(days, skill, seed=0):
    """One made-up year of graded days. skill: {analyst: true score}."""
    r = np.random.default_rng(seed)
    out = []
    for d in range(days):
        by = {a: float(x + r.normal(0, .11)) for a, x in skill.items()}
        out.append(dict(day=f"d{d:04d}", horizon=63, late=0, ic=float(np.mean(list(by.values()))), by_analyst=json.dumps(by), challenger=None))
    return out


def test_a_simulated_year_matches_the_trust_formula(cfg):
    start = {k: float(x) for k, x in config.kit()["votes"].items()}
    g = grades(252, {a: .15 if a == "crowd" else -.15 if a == "value" else .03 for a in start})
    votes = dict(start)
    for month in range(1, 13):
        seen = g[:21 * month]
        t = learn.trust(seen, cfg)[63]
        want = by_hand([x["ic"] for x in seen])
        assert abs(t["trust"] - want[0]) < 1e-9 and abs(t["chance"] - want[1]) < 1e-6 and t["days"] == len(seen)
        new, post = learn.votes(seen, votes, start, cfg)
        assert abs(sum(new.values()) - 100) < 1e-3 and all(0 <= x <= 30 for x in new.values())
        assert max(abs(new[a] - votes[a]) for a in new) <= 2 + 1e-6
        x = [json.loads(q["by_analyst"])["value"] for q in seen]
        assert abs(post["value"] - by_hand(x, prior=.07 * start["value"] / 100)[0]) < 1e-9
        votes = new
    assert votes["crowd"] > start["crowd"] + 8 and votes["value"] < start["value"] - 8                      # skill earns votes, slowly


def test_late_predictions_never_count(cfg):
    g = grades(100, {"trend": .5})
    for x in g:
        x["late"] = 1
    assert learn.trust(g, cfg)[63]["trust"] == pytest.approx(cfg["trust"]["prior_mean"])


def test_the_better_half_grows_within_limits(cfg):
    s = .5
    assert learn.new_share(s, dict(rider=120, analysts=100), 105, 100, cfg) == s                 # too early
    for _ in range(9):
        s = learn.new_share(s, dict(rider=120, analysts=100), 105, 200, cfg)
    assert s == .70


def test_the_shadow_brain_needs_126_days_and_a_clear_lead(cfg):
    r = np.random.default_rng(1)
    g = [dict(day=f"d{k:04d}", horizon=63, late=0, ic=.02, challenger=.02 + float(r.normal(.05, .02)), by_analyst="{}") for k in range(200)]
    assert not learn.challenger_wins(g[:125], "", cfg)["ready"]
    assert learn.challenger_wins(g, "", cfg)["wins"]
    for x in g:
        x["challenger"] = .02 + float(r.normal(.0, .05))
    assert not learn.challenger_wins(g, "", cfg)["wins"]


def test_the_engine_hands_over_to_a_shadow_brain_that_won(cfg, home):
    from engine import demo
    from engine.run import Engine
    m = demo.small_market()
    s = Store()
    g = [dict(day=f"d{k:04d}", horizon=63, late=0, ic=.02, challenger=.09, by_analyst="{}") for k in range(130)]
    e = Engine(s, cfg, demo.mornings("2026-10-01", "2026-10-13")[-1], demo.DemoGather(s), say=lambda *a: None, market=m)
    v = m.as_of(len(m.days) - 1)
    a = e.rate(v)
    e.shadow(m, g, "2026-11-07")
    assert s.get("in_charge") == "trained" and "takes over" in e.events[-1]["text"]
    b = e.rate(v)
    assert np.allclose(b.score, a.other, equal_nan=True) and np.allclose(b.other, a.score, equal_nan=True)
    e.shadow(m, g, "2026-12-05")                                                                  # one switch a quarter at most
    assert s.get("in_charge") == "trained"


def test_a_shadow_brain_gets_to_finish_its_trial(cfg, home, monkeypatch):
    from engine import demo
    from engine.run import Engine
    m, s = demo.small_market(), Store()
    s.set("challenger_since", "d0100")
    e = Engine(s, cfg, demo.mornings("2026-10-01", "2026-10-13")[-1], demo.DemoGather(s), say=lambda *a: None, market=m)
    monkeypatch.setattr(learn, "train_trees", lambda *a: pytest.fail("trained too early"))
    g = [dict(day=f"d{k:04d}", horizon=63, late=0, ic=.02, challenger=.02, by_analyst="{}") for k in range(190)]
    e.shadow(m, g, "2026-10-03")
    assert s.get("challenger")["days"] == 90 and s.get("challenger_since") == "d0100"


# ---- found ideas ----------------------------------------------------------------------------------------------
def test_the_bar_rises_with_every_idea():
    assert research.bar(1, 4.0) == 4.0 and 4.0 < research.bar(23000, 4.0) < research.bar(10 ** 6, 4.0)
    ids = [research.name(i) for i in research.space()]
    assert len(ids) == len(set(ids)) and all(len(research.words(i)[1]) > 20 for i in research.space())


@needs_history
def test_every_idea_is_tried_once_and_kept(cfg, home):
    from datetime import datetime
    if not (history.ready() and any((config.ROOT / "starter/timemachine/data/clean").glob("*.csv"))):
        pytest.skip("run `carbon setup` first")
    s = Store()
    for _ in range(3):
        research.search(s, cfg, datetime(2026, 12, 5), 10)
    rows = s.dicts("SELECT * FROM research")
    assert len({r["idea"] for r in rows}) == len(rows) == 30 and all(r["reason"] and r["bar"] >= 4 for r in rows)
    assert [r["bar"] for r in rows] == sorted(r["bar"] for r in rows)


@needs_history
def test_ideas_only_use_the_months_before():
    p = research.past()
    for i in (dict(kind="industries", top=5, back=6, skip=1, gate="calm12"), dict(kind="season", top=5, back=5, skip=0, gate="calm24"), dict(kind="clues", clues=["cheap"], size="all", gate="calm24")):
        x = research.returns(i, p)[0]
        k = len(p["days"]) - 100
        q = dict(p, market=p["market"].copy(), industries=p["industries"].copy(), groups={c: {s: (a.copy(), b.copy()) for s, (a, b) in g.items()} for c, g in p["groups"].items()})
        r = np.random.default_rng(0)
        q["market"][k:] = r.normal(0, .1, 100)
        q["industries"][k:] = r.normal(0, .1, q["industries"][k:].shape)
        for g in q["groups"].values():
            for a, b in g.values():
                a[k:], b[k:] = r.normal(0, .1, 100), r.normal(0, .1, 100)
        assert np.allclose(research.returns(i, q)[0][:k], x[:k], equal_nan=True)


def test_a_found_idea_gets_votes_only_after_126_days_that_helped(cfg, home):
    s = Store()
    i = dict(kind="clues", clues=["winners"], size="all", gate="always")
    q = research.name(i)
    s.put("research", [dict(at="", idea=q, reason="r", t=5, bar=4, status="shadow", detail=json.dumps(dict(idea=i, words="w")))])
    r = np.random.default_rng(0)
    g = lambda n, up: [dict(day=f"d{k}", horizon=63, late=0, ic=.02, by_analyst=json.dumps({"lift:" + q: float(r.normal(up, .002))})) for k in range(n)]
    assert research.votes(s, g(125, .01), {}, cfg) == ({}, [])
    assert research.votes(s, g(130, -.01), {}, cfg)[0] == {}
    v, news = research.votes(s, g(130, .01), {}, cfg)
    assert v == {q: 2} and len(news) == 1
    assert research.votes(s, g(130, .01), v, cfg)[0] == {q: 4}
    assert research.votes(s, g(130, -.01), v, cfg)[0] == {}


@needs_history
def test_the_shadow_brains_clues_match_the_starter_kit(cfg):
    """The same 23 clues as starter/timemachine, on one day. They can only differ where the kit has no industry-neutral version."""
    m = history.load("old")
    history.starter()
    import clues
    import signals
    z = dict(np.load(history.folder() + "/inputs.npz"))
    cut = slice(2000, 3000)
    z = {k: (z[k][cut] if z[k].ndim == 2 and z[k].shape[0] == len(z["days"]) else z[k][:, cut] if k == "spy" else z[k][cut] if k in ("days", "vix") else z[k]) for k in z}
    b = signals.build(z)
    k = 130
    t = int(b["W"][k])
    v = m.as_of(t + 2000)
    names, X = clues.more(z, dict(b, W=b["W"][k:k + 1], ok=b["ok"][k:k + 1]))
    mine = challenger.clues(v, b["ok"][k])
    for n, x in zip(names, X[:, 0]):
        if n in ("rev3y", "season") or n not in mine:                 # these look back further than this slice does
            continue
        q = np.isfinite(x) & np.isfinite(mine[n])
        assert q.sum() > 250 and np.corrcoef(x[q], mine[n][q])[0, 1] > .97, n


# ---- the boom radar ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("g, before, below, want", [
    (dict(hype=1.2, build=2, early=0, supply=0), (), False, "Crowded"), (dict(hype=0, build=2, early=0, supply=1.0), (), False, "Crowded"),
    (dict(hype=-.5, build=.9, early=0, supply=0), (0, .5), True, "Fading"), (dict(hype=.2, build=.9, early=2, supply=0), (), False, "Building"),
    (dict(hype=.2, build=.1, early=.9, supply=0), (), False, "Early"), (dict(hype=.2, build=.1, early=.1, supply=0), (), False, "Quiet"), (dict(hype=None, build=None, early=None, supply=None), (), False, "Quiet")])
def test_stages(g, before, below, want):
    assert themes.stage(g, before, below) == want


def test_every_theme_gets_a_stage_with_evidence(cfg, home):
    from datetime import date

    from engine import radar
    s, r = Store(), np.random.default_rng(3)
    raw = {t["name"]: {k: float(r.normal(0, .3)) for k in ("papers", "developers", "contracts", "filings", "news", "wikipedia")} for t in themes.load()}
    radar.save(s, raw, {}, date(2026, 12, 5))
    rows = s.dicts("SELECT * FROM themes")
    assert len(rows) == 12 and all(x["stage"] in themes.STAGE_SCORE and len(json.loads(x["evidence"])["text"]) == 6 for x in rows)
