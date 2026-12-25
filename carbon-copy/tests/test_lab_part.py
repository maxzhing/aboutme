"""Round twenty-three: funds that buy back a part of their own shares."""
from datetime import date

import numpy as np
import pytest

from engine import lab_lost as Z, lab_offers as L, lab_part as P

DAYS = np.arange("2020-01-01", "2020-06-01", dtype="datetime64[D]")
DAYS = DAYS[np.is_busday(DAYS)]
NO = 1 - L.FUND                                                        # what the S&P 500 fund keeps of a dollar in one trade


def shares(price=9., after=None, end="2020-03-31"):
    """A fund whose shares cost the same every day, and something else after the offer."""
    x = np.full(len(DAYS), price)
    x[DAYS > np.datetime64(end)] = after or price
    return x, x.copy(), np.zeros(len(DAYS)), np.ones(len(DAYS))


def offer(**more):
    return dict(accession="a", fund="A fund", symbol="AAA", series="AAA", filed="2020-03-02", planned="2020-03-31", ended="2020-03-31", stopped="", part=30., pct=98., seen="2020-02-28", nav=10., seen_price=9., taken=.5,
                paid=9.8, fee=None, changed="", name="") | more


FLAT = np.ones(len(DAYS))


def lead(price, after, taken=.5, paid=9.8):
    return (taken * paid + (1 - taken) * after * (1 - P.SIDE)) / (price * (1 + P.SIDE)) - 1 - (NO ** 2 - 1)


def test_the_guess():
    assert P.guess(60, .05) == pytest.approx(.05 - 2 * P.SIDE) and P.guess(100, .05) == P.guess(60, .05)               # more than owners hand in: everything is bought
    assert P.guess(30, .05) == pytest.approx(.5 * .05 - .5 * P.FALL - 2 * P.SIDE)
    assert P.guess(30, .05, .45) > P.guess(30, .05) > P.guess(30, .05, .80)


def test_a_part_is_bought_and_the_rest_sold():
    x = P.follow(offer(), shares(9., 8.7), DAYS, FLAT)
    end = int(np.searchsorted(DAYS, np.datetime64("2020-03-31")))
    assert x["b"] == end - L.LATE and x["back"] == end + L.BACK and x["how"] == "paid"
    assert x["more"] == pytest.approx(9.8 / 9 - 1) and x["lead"] == pytest.approx(lead(9., 8.7)) and x["rest"] == pytest.approx(8.7 / 9 - 1)
    assert P.follow(offer(taken=1.), shares(9., 5.), DAYS, FLAT)["lead"] == pytest.approx(lead(9., 5., 1.))            # everything was bought: the price afterwards doesn't matter
    assert P.follow(offer(taken=1.), shares(9., 5.), DAYS, FLAT)["rest"] is None


def test_the_fund_is_taken_off_and_a_fee_costs():
    up = np.linspace(1, 1.2, len(DAYS))
    a, b = (P.follow(offer(), shares(9., 8.7), DAYS, x) for x in (FLAT, up))
    assert a["lead"] - b["lead"] == pytest.approx((up[b["back"]] / up[b["b"]] - 1) * NO ** 2)
    assert P.follow(offer(fee=25.), shares(9., 8.7), DAYS, FLAT)["lead"] == pytest.approx(a["lead"] - .01)


def test_dividends_until_the_end_are_for_all_and_later_ones_for_the_rest():
    p = shares(9., 8.7)
    a = P.follow(offer(), p, DAYS, FLAT)
    for day, part in ((a["b"], 0), (a["b"] + 1, 1), (a["b"] + L.LATE, 1), (a["b"] + L.LATE + 1, .5), (a["back"], .5), (a["back"] + 1, 0)):
        q = tuple(x.copy() for x in p)
        q[2][day] = .09
        assert P.follow(offer(), q, DAYS, FLAT)["lead"] - a["lead"] == pytest.approx(part * .09 / (9 * (1 + P.SIDE)), abs=1e-12)


def test_the_decision_uses_nothing_that_comes_later():
    base = P.follow(offer(), shares(9.), DAYS, FLAT)
    for change in (dict(taken=.1), dict(paid=9.1), dict(ended="2020-04-07")):
        x = P.follow(offer(**change), shares(9.), DAYS, FLAT)
        assert (x["b"], x["price"], x["guess"]) == (base["b"], base["price"], base["guess"])
    q = shares(9.)
    for k in (0, 1):
        q[k][base["b"] + 1:] = 4
    x = P.follow(offer(), q, DAYS, FLAT)
    assert (x["b"], x["price"], x["guess"]) == (base["b"], base["price"], base["guess"])


def test_why_an_offer_is_not_bought():
    f = lambda o, p=None, **how: P.follow(o, p or shares(9.), DAYS, FLAT, **how)
    assert f(offer(part=10.)) == "not worth it" and isinstance(f(offer(part=10.), least=None), dict)
    assert f(offer(taken=None)) == "missing" and f(offer(filed="2020-03-30")) == "no time"
    assert f(offer(nav=5.4, seen_price=4.9), shares(4.9)) == "too cheap" and f(offer(seen_price=5.)) == "another stock"
    none = shares(9.)
    none[0][DAYS > np.datetime64("2020-03-31")] = np.nan
    assert f(offer(), none) == "missing" and isinstance(f(offer(taken=1.), none), dict)                                 # no price for the rest


def test_an_offer_that_is_called_off():
    o = offer(stopped="2020-04-03", taken=0., paid=None)
    x = P.follow(o, shares(9., 8.7), DAYS, FLAT)
    assert x["how"] == "called off" and DAYS[x["back"]] == np.datetime64("2020-04-06") and x["lead"] == pytest.approx(lead(9., 8.7, 0, 0))
    assert P.follow(offer(stopped="2020-03-10", taken=0., paid=None), shares(9.), DAYS, FLAT) == "no time"


def test_without_a_named_price_our_own_counts():
    p = shares(9.)
    p[1][:] = 9.1                                                      # the closing price
    assert P.follow(offer(seen_price=None), p, DAYS, FLAT)["more"] == pytest.approx(9.8 / 9.1 - 1)
    p[1][:] = np.nan
    assert P.follow(offer(seen_price=None), p, DAYS, FLAT) == "missing"


def test_the_nearest_day_of_a_list():
    p = shares(9., 8.7)
    b = P.follow(offer(), p, DAYS, FLAT)["b"]
    for gone, day in (((0,), -1), ((0, -1), 1), ((0, -1, 1), -2)):
        q = tuple(x.copy() for x in p)
        for g in gone:
            q[0][b + g] = q[1][b + g] = np.nan
        assert P.follow(offer(), q, DAYS, FLAT)["b"] == b + day


def test_the_account_is_the_one_of_round_seventeen_plus_offers_without_a_limit():
    r = [(3, 9, 20., .05, 2001), (5, 12, 40., .02, 2001), (30, 40, 90., -.03, 2002)]
    old = [(b, L.SHARES, back, price, x, year) for b, back, price, x, year in r]
    for start in (5000, 20000):
        for part in (.25, .5):
            assert P.account(old, start, part, range(2001, 2004)) == pytest.approx(Z.account(r, start, part, range(2001, 2004)))
    a = P.account([(3, P.ANY, 9, 10., .05, 2001)], 20000, .5, [2001])[0]
    assert a == pytest.approx(int(10000 / 10.01) * 10.01 * .05 / 20000)                                                  # half of the money, not 99 shares
    both = P.account([(3, P.ANY, 9, 10., .05, 2001), (3, L.SHARES, 9, 50., .10, 2001)], 5000, 1., [2001])[0]
    assert both == pytest.approx((99 * 50.05 * .10 + int((5000 - 99 * 50.05) / 10.01) * 10.01 * .05) / 5000)              # the offer for small owners goes first


def test_the_verdict_needs_all_three_parts():
    years = np.full(26, .02)
    old, new = ({(s, p): years + more for s in P.SIZES for p in P.PARTS} for more in (0, .01))
    good = [(f"{2003 + k // 2}-{1 + k % 2 * 6:02}", x) for k, x in enumerate([.02, .03, .01, -.01, .04] * 9)]
    assert P.verdict(good, old, new)["passed"]
    assert P.verdict(good[:34], old, new)["parts"][0] is False
    assert P.verdict([(m, x / 3) for m, x in good], old, new)["parts"][0] is False                                       # above 0, but less than 1%
    assert P.verdict([(m, x if m < "2014" else -.001) for m, x in good], old, new)["parts"][1] is False
    assert P.verdict([(m, x) for m, x in good if not "2014" <= m < "2020"] * 2, old, new)["parts"][1] is False            # a period without an offer proves nothing
    assert P.verdict(good, old, {k: x - .006 for k, x in new.items()})["parts"][2] is False                              # +0.4% a year is too little
    assert P.verdict(good, old, {k: np.where(np.arange(26) % 4 == 0, -.01, .06) for k in new})["parts"][2] is False
    same = [("2010-01", x) for _, x in good[:20]] + good[20:]
    assert P.verdict(same, old, new)["months"] == 26


def test_the_table():
    t = P.table()
    assert len(t) == 137 and len({o["accession"] for o in t}) == 137 and sum(bool(o["series"]) for o in t) == 99 and sum(bool(o["name"]) for o in t) == 28
    for o in t:
        assert o["seen"] <= o["filed"] <= o["planned"] <= o["ended"] and 0 <= (date.fromisoformat(o["filed"]) - date.fromisoformat(o["seen"])).days <= 45, o
        assert 10 <= o["part"] <= 100 and 90 <= o["pct"] <= 100 and not (o["series"] and o["name"])
        assert 15 <= (date.fromisoformat(o["planned"]) - date.fromisoformat(o["filed"])).days <= 65, o
        if o["seen_price"]:
            assert -.05 < o["pct"] / 100 * o["nav"] / o["seen_price"] - 1 < .30, o
        if o["taken"]:
            assert o["part"] / o["taken"] <= 100.5 or o["taken"] == 1, o                                                 # nobody hands in more shares than there are
            assert abs(o["paid"] / (o["pct"] / 100 * o["nav"]) - 1) < .18, o                                             # the value moves by a few percent in a month
