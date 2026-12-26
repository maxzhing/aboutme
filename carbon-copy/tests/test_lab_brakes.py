"""Round thirty-six: the program with and without the analysts' two brakes."""
import numpy as np
import pytest

from engine import backtest, config, demo, lab_brakes as X, lab_keep as K, lab_where as W


def test_only_the_two_brakes_of_the_analysts_are_off():
    for size in X.SIZES:
        a, b = X.versions(size)["with"], X.versions(size)["without"]
        assert a == K.settings("today", size)
        assert b["brakes"] == {**a["brakes"], "drop_from_peak": X.OFF, "behind_sp500": X.OFF}
        assert {k: v for k, v in a.items() if k != "brakes"} == {k: v for k, v in b.items() if k != "brakes"}


def test_off_means_off_and_the_rider_keeps_its_brake():
    m = demo.small_market(n=90, years=3.4)
    votes = config.kit()["votes"]
    tight, off = K.settings("today", "slices"), X.versions("slices")["without"]
    tight["brakes"].update(drop_from_peak=.001, behind_sp500=.001)
    tight["rider"]["behind_sp500"] = off["rider"]["behind_sp500"] = .001
    a, b = (W.Without(m, cfg, votes, backtest.PRICE_ONLY, pickers=1).run(m.days[300], m.days[-2]) for cfg in (tight, off))
    who = lambda r: {("Rider" in text, "behind" in text) for _, text in r.events if "Short" not in text}
    assert who(a) == {(True, True), (False, True), (False, False)} and who(b) == {(True, True)}
    assert not any(x["out"] or x["slowed"] for x in b.looked)


def test_the_eight_lists():
    x = X.lists(101)
    assert len(x) == 8 and [late for _, late in x] == [0, 1, 2, 3, 0, 0, 0, 0] and all(may.all() for may, _ in x[:4])
    for a, b in ((4, 5), (6, 7)):                                             # two halves without a company in both, and nothing is missing
        assert (x[a][0] ^ x[b][0]).all() and abs(int(x[a][0].sum()) - int(x[b][0].sum())) <= 1
    assert (x[4][0] != x[6][0]).any() and all((p[0] == q[0]).all() for p, q in zip(x, X.lists(101)))


def test_the_lines():
    assert X.row([[1, 1.1, 1.2], [1, .5]]).tolist() == pytest.approx([1, 1.1, 1.2, .6])
    n = X.numbers([1] * 252 + [1.2], [1] * 252 + [1.1])
    assert n["a_year"] == pytest.approx(.2) and n["fund"] == pytest.approx(.1) and n["fall"] == n["behind"] == 0
    n = X.numbers([1, 2, 1], [1, 1, 2])
    assert n["fall"] == pytest.approx(.5) and n["behind"] == pytest.approx(.75)


def test_what_came_after_a_stop():
    a, b = [1, 1, 1, 2, 2], [1, 2, 2, 5, 6]                                   # with the brake, and without it
    assert X.after(a, b, [("stop", 2), ("slow", 1)]) == [pytest.approx(6 / 2 / (2 / 1) - 1)]
    assert X.after(a, b, [("stop", 2)], far=1) == [pytest.approx(5 / 2 / 2 - 1)] and X.after(a, b, [("stop", 4)]) == []


def runs(a_with, a_without, dip_with=.9, dip_without=.9):
    """One set: 8 runs alike. The half ends at those values after a year, with a dip on the way."""
    line = lambda end, dip: [1.0] * 100 + [dip] * 100 + [end] * 53
    one = {f"{size} {v}": dict(half=line(end, dip), fund=[1.0] * 200 + [1.1] * 53, events=[("slow", 100)] if v == "with" else [])
           for size in X.SIZES for v, end, dip in (("with", a_with, dip_with), ("without", a_without, dip_without))}
    return {i: one for i in range(8)}


def test_the_pass_rule():
    good = {"a": runs(1.1, 1.2), "b": runs(1.1, 1.2), "c": runs(1.1, 1.09)}
    out = X.compare(good)
    assert out["slices"]["a"]["a_year with"] == pytest.approx(.1) and out["slices"]["a"]["more a_year"] == pytest.approx(.1) and out["real"]["a"]["fund with"] == pytest.approx(.1)
    assert out["slices"]["a"]["slow"] == 8 and out["slices"]["a"]["stop"] == 0 and out["slices"]["a"]["after"] == []
    assert out["slices"]["all"]["more a_year"] == pytest.approx((1.2 * 1.2 * 1.09) ** (1 / 3) - (1.1 ** 3) ** (1 / 3), abs=1e-6)
    assert all(X.judge(out).values())
    one = X.judge(X.compare({"a": runs(1.1, 1.3), "b": runs(1.1, 1.09), "c": runs(1.1, 1.09)}))
    assert [k[0] for k, v in one.items() if not v] == ["1"]                    # one good set isn't enough
    little = X.judge(X.compare({"a": runs(1.1, 1.103), "b": runs(1.1, 1.103), "c": runs(1.1, 1.1)}))
    assert [k[0] for k, v in little.items() if not v] == ["2"]
    deep = X.judge(X.compare({"a": runs(1.1, 1.2, .9, .8), "b": runs(1.1, 1.2), "c": runs(1.1, 1.2)}))
    assert [k[0] for k, v in deep.items() if not v] == ["4", "5"]
    out = X.compare(good)
    out["real"]["all"]["more a_year"] = -.001
    assert [k[0] for k, v in X.judge(out).items() if not v] == ["3"]
