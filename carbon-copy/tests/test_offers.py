"""Round 11: offers for small owners, with results worked out by hand."""
import numpy as np
import pytest

from engine import lab_offers as L

DAYS = np.arange("2020-01-01", "2020-03-01", dtype="datetime64[D]")        # every day counts as a trading day here
FLAT = (DAYS, np.full(len(DAYS), 100.), np.full(len(DAYS), 100.))
OFFER = dict(kind="range", low=10., high=12., pct=None, nav=None, filed="2020-01-05", ended="2020-02-03", stopped="", paid=11.5)
SMALL = 1 - (1 - L.FUND) ** 2                                              # the fund's own cost, given back when the money was elsewhere


def stock(price=10., **at):
    avg, close, div = np.full(len(DAYS), price), np.full(len(DAYS), price), np.zeros(len(DAYS))
    return avg, close, div


def test_a_paid_offer():
    b, price, x, how = L.follow(OFFER, stock(), FLAT)
    assert (str(DAYS[b]), price, how) == ("2020-01-06", 10, "paid")
    assert x == pytest.approx(11.5 / 10.01 - 1 + SMALL)


def test_the_fund_is_taken_off_until_the_money_is_back():
    up = np.full(len(DAYS), 100.)
    up[np.searchsorted(DAYS, np.datetime64("2020-02-08")):] = 110           # 5 days after the end the fund jumps by 10%
    _, _, x, _ = L.follow(OFFER, stock(), (DAYS, up, np.full(len(DAYS), 100.)))
    assert x == pytest.approx(11.5 / 10.01 - 1 - (1.1 * (1 - L.FUND) ** 2 - 1))


def test_it_only_buys_below_the_expected_price():
    assert L.follow(OFFER, stock(10.8), FLAT)[3] == "paid"                  # 10.81 is under 99% of 11
    assert L.follow(OFFER, stock(10.9), FLAT) == "too expensive"
    assert L.follow(OFFER, stock(5.4), FLAT) == "too cheap"
    assert L.follow(OFFER, stock(np.nan), FLAT) == "missing"
    assert L.follow(OFFER | dict(paid=None), stock(), FLAT) == "missing"


def test_late_buys_five_days_before_the_end():
    b, *_ = L.follow(OFFER, stock(), FLAT, late=True)
    assert str(DAYS[b]) == "2020-01-29"


def test_a_price_above_the_offer_is_taken_in_the_market():
    avg, close, div = stock()
    close[np.searchsorted(DAYS, np.datetime64("2020-01-31"))] = 12.1        # 3 days before the end
    avg[np.searchsorted(DAYS, np.datetime64("2020-02-01"))] = 13
    _, _, x, how = L.follow(OFFER, (avg, close, div), FLAT)
    assert how == "sold in the market" and x == pytest.approx(13 * .999 / 10.01 - 1 + SMALL)


def test_an_offer_that_is_called_off():
    avg, close, div = stock()
    avg[np.searchsorted(DAYS, np.datetime64("2020-01-21")):] = 8
    _, _, x, how = L.follow(OFFER | dict(stopped="2020-01-20", paid=None), (avg, close, div), FLAT)
    assert how == "called off" and x == pytest.approx(8 * .999 / 10.01 - 1 + SMALL)


def test_a_dividend_on_the_way_counts():
    avg, close, div = stock()
    div[np.searchsorted(DAYS, np.datetime64("2020-01-06"))] = 5             # on the day of the purchase it's too late for that one
    div[np.searchsorted(DAYS, np.datetime64("2020-01-07"))] = .2
    assert L.follow(OFFER, (avg, close, div), FLAT)[2] == pytest.approx(11.7 / 10.01 - 1 + SMALL)


def test_a_fund_that_pays_a_part_of_its_value():
    o = OFFER | dict(kind="nav", low=None, high=None, pct=95., nav=20., paid=18.5)
    assert L.expected(o) == 19
    assert L.follow(o, stock(17.), FLAT)[2] == pytest.approx(18.5 / 17.017 - 1 + SMALL)


def test_never_more_than_a_tenth_and_never_more_than_99_shares():
    assert L.money(10) == pytest.approx(99 * 10.01)
    assert L.money(50) == pytest.approx(39 * 50.05)                         # 39 shares, because 40 cost more than $2,000
    assert L.money(50, None) == pytest.approx(99 * 50.05)


def test_what_a_stock_really_cost_before_its_splits():
    assert L.later([("2020-01-03", 2.), ("2021-01-03", 3.)], "2020-01-02") == 6
    assert L.later([("2020-01-03", 2.), ("2021-01-03", 3.)], "2020-01-03") == 3


def test_the_pass_rule():
    good = [(y, 1000, .03 + .001 * (i % 7)) for i, y in enumerate(y for y in range(2001, 2027) for _ in range(8))]
    v = L.verdict(good)
    assert v["passed"] and v["ahead"] == 1 and v["often"] == 8 and v["lead"] == pytest.approx(8 * 1000 * .033 / 20000, rel=.02)
    assert not L.verdict([(y, u, x if y < 2018 else -.01) for y, u, x in good])["passed"]     # nothing left in the last years
    assert not L.verdict([r for r in good if r[0] < 2017 or r[0] % 4 == 0])["passed"]         # too rare lately
    lucky = [(y, 1000, 2. if y == 2005 else -.001) for y, _, _ in good]
    assert not L.verdict(lucky)["passed"]
