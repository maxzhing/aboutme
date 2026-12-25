"""Round twenty-one: the guess of what a company will pay."""
import numpy as np
import pytest

from engine import lab_guess as G, lab_offers as L

DAY = np.datetime64("2020-06-01")


def offer(low, high, kind="range", **more):
    return dict(kind=kind, low=low, high=high, pct=None, nav=None, new_low=None, new_high=None, changed="") | more


@pytest.mark.parametrize("price,want", [(58, 59), (52, 56), (45, 56), (60, 60), (63, 61.5)])
def test_the_guess_lies_between_the_price_and_the_top(price, want):
    assert G.guess(offer(52, 60), DAY, price) == want


def test_a_changed_range_counts_from_the_day_after():
    o = offer(52, 60, new_low=60, new_high=66, changed="2020-06-01")
    assert G.guess(o, DAY, 58) == 59 and G.guess(o, DAY + np.timedelta64(1, "D"), 58) == 63


def test_one_fixed_price_and_funds_stay_as_they_were():
    for o in (offer(20, 20, "fixed"), offer(None, None, "nav", pct=98, nav=20.)):
        for price in np.linspace(15, 25, 101):
            assert G.who(o, DAY, price) == ("old" if price * (1 + L.COST) <= L.expected(o, DAY) * (1 - L.EDGE) else None)


def test_it_buys_everything_that_the_old_rule_buys_and_never_above_the_top():
    seen = set()
    for low, high in ((52, 60), (9.9, 10), (10, 20)):
        o = offer(low, high)
        for price in np.linspace(low * .8, high * 1.1, 400):
            w, cost = G.who(o, DAY, price), price * (1 + L.COST)
            seen.add(w)
            assert (w == "old") == (cost <= (low + high) / 2 * (1 - L.EDGE))
            if w == "new":
                assert low <= price < high * (1 - 2 * L.EDGE + .001) and cost <= G.guess(o, DAY, price) * (1 - L.EDGE)
    assert seen == {"old", "new", None} and G.who(offer(None, None), DAY, 5) is None


def test_the_verdict_needs_all_three_parts():
    years = np.full(22, .02)
    old, both = ({(s, p): years + more for s in G.SIZES for p in G.PARTS} for more in (0, .01))
    good = [.02, .01, .03, -.01, .02] * 12
    assert G.verdict(good, old, both)["passed"]
    assert G.verdict(good[:39], old, both)["parts"] == (False, True, True)
    assert G.verdict([-x for x in good], old, both)["parts"] == (False, True, True)
    assert G.verdict(good, both, old)["parts"] == (True, False, True)
    bumpy = {k: np.where(np.arange(22) % 4 == 0, -.01, .06) for k in both}
    assert G.verdict(good, old, bumpy)["parts"] == (True, True, False)
