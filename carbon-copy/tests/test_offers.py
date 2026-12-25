"""Round 11: offers for small owners, with results worked out by hand."""
import numpy as np
import pytest

from engine import lab_first as N, lab_lost as Z, lab_more as M, lab_offers as L

DAYS = np.arange("2020-01-01", "2020-03-01", dtype="datetime64[D]")        # every day counts as a trading day here
FLAT = (DAYS, np.full(len(DAYS), 100.), np.full(len(DAYS), 100.))
OFFER = dict(kind="range", low=10., high=12., pct=None, nav=None, new_low=None, new_high=None, changed="", planned="", filed="2020-01-05", ended="2020-02-03", stopped="", paid=11.5)
SMALL = 1 - (1 - L.FUND) ** 2                                              # the fund's own cost, given back when the money was elsewhere


def stock(price=10.):
    return np.full(len(DAYS), price), np.full(len(DAYS), price), np.zeros(len(DAYS)), np.ones(len(DAYS))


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
    avg, close, div, one = stock()
    close[np.searchsorted(DAYS, np.datetime64("2020-01-31"))] = 12.1        # 3 days before the end
    avg[np.searchsorted(DAYS, np.datetime64("2020-02-01"))] = 13
    _, _, x, how = L.follow(OFFER, (avg, close, div, one), FLAT)
    assert how == "sold in the market" and x == pytest.approx(13 * .999 / 10.01 - 1 + SMALL)


def test_an_offer_that_is_called_off():
    avg, close, div, one = stock()
    avg[np.searchsorted(DAYS, np.datetime64("2020-01-21")):] = 8
    _, _, x, how = L.follow(OFFER | dict(stopped="2020-01-20", paid=None), (avg, close, div, one), FLAT)
    assert how == "called off" and x == pytest.approx(8 * .999 / 10.01 - 1 + SMALL)


def test_an_offer_that_was_called_off_before_the_purchase_is_not_bought():
    gone = OFFER | dict(stopped="2020-01-20", paid=None)
    assert L.follow(gone, stock(), FLAT, late=True) == "no time"
    assert L.follow(gone | dict(stopped="2020-01-28"), stock(), FLAT, late=True) == "no time"       # known the evening before
    assert L.follow(gone | dict(stopped="2020-01-29"), stock(), FLAT, late=True)[3] == "called off"


def test_a_dividend_on_the_way_counts():
    avg, close, div, one = stock()
    div[np.searchsorted(DAYS, np.datetime64("2020-01-06"))] = 5             # on the day of the purchase it's too late for that one
    div[np.searchsorted(DAYS, np.datetime64("2020-01-07"))] = .2
    assert L.follow(OFFER, (avg, close, div, one), FLAT)[2] == pytest.approx(11.7 / 10.01 - 1 + SMALL)


def test_a_fund_that_pays_a_part_of_its_value():
    o = OFFER | dict(kind="nav", low=None, high=None, pct=95., nav=20., paid=18.5)
    assert L.expected(o, DAYS[10]) == 19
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


def test_only_splits_that_are_in_the_old_prices_count():
    bars = [(f"2026-01-{d:02}", 0, 0, c) for d, c in zip(range(1, 21), [30.] * 10 + [30.1] * 10)]        # no jump on the 11th: the old prices were already divided
    assert L.real_splits([("2026-01-11", 3.)], bars) == [("2026-01-11", 3.)]
    assert L.real_splits([("2026-01-11", 3.), ("2026-01-12", 3.)], bars) == [("2026-01-11", 3.)]         # listed twice
    assert L.real_splits([("2026-01-11", 1.048)], bars) == []                                            # rights to new shares, not a split
    jump = [(d, h, l, c if d < "2026-01-11" else c / 3) for d, h, l, c in bars]
    assert L.real_splits([("2026-01-10", 3.), ("2026-01-11", 3.)], jump) == []
    assert L.real_splits([("2026-01-11", 3.)], jump) == []                                               # the file never changed the old prices


def test_the_papers_price_finds_the_right_series():
    days = np.arange("2026-01-05", "2026-01-15", dtype="datetime64[D]")
    p = np.vstack([np.full(10, 20.), np.arange(20., 30.), np.zeros(10)])
    assert L.fits(dict(seen="2026-01-08", seen_price=23.1), p, days)
    assert not L.fits(dict(seen="2026-01-08", seen_price=46.2), p, days)
    assert not L.fits(dict(seen="2025-12-01", seen_price=20.), p, days)


def test_the_most_money_in_offers_on_one_day():
    assert L.crowd([(0, 5, 2000), (3, 8, 1500), (5, 9, 1000)], range(10)) == 3500


def test_new_terms_count_only_after_the_company_said_so():
    new = OFFER | dict(new_low=8., new_high=10., changed="2020-01-25")
    assert L.expected(new, np.datetime64("2020-01-25")) == 11               # on that morning nobody had read it yet
    assert L.expected(new, np.datetime64("2020-01-26")) == 9
    assert L.follow(new, stock(), FLAT)[1] == 10                            # early: the old price range was the one that people knew
    assert L.follow(new, stock(), FLAT, late=True) == "too expensive"


def test_a_split_during_the_offer():
    """Herbalife, 2018: one share became two, and the company then named half the price."""
    at = np.searchsorted(DAYS, np.datetime64("2020-01-20"))
    avg, close, div, shares = stock()
    avg[at:], close[at:], shares[:at], div[at - 1], div[at + 1] = 5, 5, 2, .2, .1
    o = OFFER | dict(new_low=5., new_high=6., changed="2020-01-19", paid=5.75)
    assert L.follow(o, (avg, close, div, shares), FLAT)[2] == pytest.approx((2 * 5.75 + .2 + 2 * .1) / 10.01 - 1 + SMALL)
    assert L.follow(o | dict(new_low=6., new_high=7., paid=6.5), (avg + 1, close, div, shares), FLAT, late=True)[2] == pytest.approx((6.5) / 6.006 - 1 + SMALL)


def test_an_extension_is_not_known_before():
    longer = OFFER | dict(planned="2020-01-25")                             # five days before the end it was still planned to end on the 25th
    b, *_ = L.follow(longer, stock(), FLAT, late=True)
    assert str(DAYS[b]) == "2020-01-20"


# ---- round 17: the same rule with closing prices that are not there every day ----
OLD = OFFER | dict(planned="2020-02-03", seen="", seen_price=None)


def listed(price=10., **other):
    """Closing prices with holes: only the days that are named, or every day."""
    x = np.full(len(DAYS), np.nan if other else price)
    for day, p in other.items():
        x[np.searchsorted(DAYS, np.datetime64("2020-" + day[1:].replace("_", "-")))] = p
    return x


def test_old_offers_follow_the_same_rule():
    b, back, price, x, how = Z.follow(OLD, listed(), FLAT)
    assert (str(DAYS[b]), str(DAYS[back]), price, how) == ("2020-01-29", "2020-02-08", 10, "paid")
    assert x == pytest.approx(L.follow(OLD, stock(), FLAT, late=True)[2])    # no holes: the same result as round eleven
    assert Z.follow(OLD, listed(10.9), FLAT) == "too expensive" and Z.follow(OLD, listed(5.4), FLAT) == "too cheap"
    assert Z.follow(OLD, listed(10.9), FLAT, None)[4] == "paid"


def test_old_offers_take_the_nearest_day_on_the_list():
    day = lambda x: str(DAYS[x[0]])
    assert day(Z.follow(OLD, listed(d01_28=10, d01_30=9), FLAT)) == "2020-01-28"         # equally near: the earlier one
    assert day(Z.follow(OLD, listed(d01_27=10, d01_30=9), FLAT)) == "2020-01-30"
    assert day(Z.follow(OLD, listed(d01_26=10), FLAT)) == "2020-01-26"
    assert Z.follow(OLD, listed(d01_25=10, d02_01=10), FLAT) == "missing"                # 9 and 2 days before the end


def test_old_offers_that_end_another_way():
    x = Z.follow(OLD, listed(d01_29=10, d01_31=12.5, d02_03=13), FLAT)                    # above the most it can pay: sold at the next price on the list
    assert x[4] == "sold in the market" and str(DAYS[x[1]]) == "2020-02-03" and x[3] == pytest.approx(13 * .999 / 10.01 - 1 + SMALL)
    off = OLD | dict(stopped="2020-02-01", paid=None)
    x = Z.follow(off, listed(d01_29=10, d02_04=8), FLAT)
    assert x[4] == "called off" and x[3] == pytest.approx(8 * .999 / 10.01 - 1 + SMALL)
    assert Z.follow(off, listed(d01_29=10), FLAT) == "missing"                            # nobody knows what it sold for
    assert Z.follow(OLD | dict(stopped="2020-01-20", paid=None), listed(), FLAT) == "no time"


def test_a_later_end_and_a_raised_price_only_count_once_they_are_known():
    later = OLD | dict(ended="2020-02-10", changed="2020-02-01", new_low=14., new_high=14., paid=14.)
    assert Z.follow(later, listed(10.9), FLAT) == "too expensive"                         # on January 29 it was still 10 to 12
    b, back, _, x, _ = Z.follow(later, listed(), FLAT)
    assert (str(DAYS[b]), str(DAYS[back])) == ("2020-01-29", "2020-02-15") and x == pytest.approx(14 / 10.01 - 1 + SMALL)
    early = later | dict(changed="2020-01-20")
    assert Z.follow(early, listed(12.), FLAT)[4] == "paid"                                # now the 14 was known


def test_the_right_stock():
    named = OLD | dict(seen="2020-01-03", seen_price=10.)
    assert Z.fits(named, listed(10.2), DAYS) and not Z.fits(named, listed(10.5), DAYS)
    assert Z.fits(named, listed(d01_29=20), DAYS) and Z.fits(OLD, listed(99.), DAYS)      # nothing to compare


def test_the_pass_rule_of_round_seventeen():
    good = [.05, .03, .04, .06, -.01, .02, .05, .01, .03, .04] * 3
    assert Z.verdict(good)["passed"] and not Z.verdict(good[:19])["parts"][0]
    assert not Z.verdict([.5, .5, .5] + [-.001] * 27)["parts"][2] and not Z.verdict([.05, -.05] * 15)["parts"][1]


def test_one_account_for_all_offers():
    r = [(0, 10, 20., .10, 2020), (5, 12, 50., .10, 2020), (11, 20, 10., -.10, 2021)]
    lead = Z.account(r, 2000, 1., [2020, 2021])
    a = 99 * 20 * 1.001                                                                   # 99 shares, $1,982: only $18 are left for the second one
    assert lead[0] == pytest.approx(a * .10 / 2000) and lead[1] == pytest.approx(-99 * 10.01 * .10 / 2000)
    half = Z.account(r, 2000, .5, [2020, 2021])
    assert half[0] == pytest.approx((49 * 20.02 + 19 * 50.05) * .10 / 2000)


def test_the_prices_from_the_lists_belong_to_the_offers():
    import csv
    who = {r["accession"]: r["ticker"] for r in csv.DictReader(open(Z.TABLE))}
    rows = list(csv.DictReader(open(Z.PRICES)))
    assert len(rows) > 2000 and all(who[r["accession"]] == r["ticker"] and r["day"] < r["list"] and float(r["close"]) > 0 for r in rows)
    assert len({(r["accession"], r["day"]) for r in rows}) == len(rows)
    assert len({r["accession"] for r in rows}) == 92


# ---- round 19: the first good day --------------------------------------------------------------------------------
def at(day):
    return int(np.searchsorted(DAYS, np.datetime64(day)))


def test_the_first_good_day_is_bought():
    p = stock(10.8)                                                         # 11 is expected: 10.81 is 1.7% below, not enough before the last day
    p[0][at("2020-01-15"):] = 10.6                                          # 10.61 is 3.5% below
    b, back, price, x, how = N.files(OFFER, p, FLAT)
    assert (str(DAYS[b]), str(DAYS[back]), price, how) == ("2020-01-15", "2020-02-08", 10.6, "paid") and x == pytest.approx(11.5 / (10.6 * 1.001) - 1 + SMALL)


def test_on_the_last_day_1_percent_is_enough():
    assert [str(DAYS[N.files(OFFER, stock(10.8), FLAT, first)[0]]) for first in (True, False)] == ["2020-01-29"] * 2
    assert N.files(OFFER, stock(10.9), FLAT) == "too expensive"
    late = stock(10.9)
    late[0][at("2020-01-30"):] = 9                                          # cheap only after the last day: nobody would get the shares in time
    assert N.files(OFFER, late, FLAT) == "too expensive"


def test_the_day_uses_only_what_was_known():
    raised = OFFER | dict(new_low=12., new_high=14., changed="2020-01-14")
    assert str(DAYS[N.files(raised, stock(11.), FLAT)[0]]) == "2020-01-15"  # the higher price was said on the 14th, so it counts from the next morning
    assert N.day(OFFER, np.full(len(DAYS), 5.4), FLAT) is None              # under $5.50
    gone = OFFER | dict(stopped="2020-01-14", paid=None)
    p = stock(10.8)
    p[0][at("2020-01-15"):] = 9
    assert N.day(gone, p[0], FLAT) is None and N.files(gone, p, FLAT) == "no time"
    p[0][at("2020-01-10"):] = 10.
    p[0][at("2020-01-15"):] = 8.
    b, _, _, x, how = N.files(gone, p, FLAT)
    assert (str(DAYS[b]), how) == ("2020-01-10", "called off") and x == pytest.approx(8 * .999 / 10.01 - 1 + SMALL)


def test_the_first_good_day_on_the_lists():
    c = np.full(len(DAYS), np.nan)
    c[at("2020-01-17")] = 10.5                                              # the only day with a price
    b, back, price, x, how = N.lists(OFFER, c, FLAT)
    assert (str(DAYS[b]), str(DAYS[back]), price, how) == ("2020-01-17", "2020-02-08", 10.5, "paid") and x == pytest.approx(11.5 / (10.5 * 1.001) - 1 + SMALL)
    assert N.lists(OFFER, c, FLAT, first=False) == "missing"


def test_when_the_first_good_day_counts_as_better():
    years, new = 26, [.05] * 60
    old = {(s, p): np.full(years, .02) for s in N.SIZES for p in N.PARTS}
    more = {k: v + .01 for k, v in old.items()}
    assert N.verdict(new, new[:5], old, more)["passed"]
    assert not N.verdict(new[:39], new[:5], old, more)["passed"] and not N.verdict(new, [-.01], old, more)["passed"] and not N.verdict(new, [], old, more)["passed"]
    assert not N.verdict(new, new[:5], old, more | {(5000, .10): np.full(years, .019)})["passed"]                   # one account earned less since 2001
    lately = {k: np.r_[v[:16] + .03, v[16:] - .001] for k, v in old.items()}
    assert not N.verdict(new, new[:5], old, lately)["passed"]
    assert not N.verdict(new, new[:5], old, more | {(5000, .10): np.r_[np.full(6, -.01), np.full(20, .1)]})["passed"]    # behind the fund in 6 of 26 years


# ---- round 20: more than 99 shares -------------------------------------------------------------------------------
def test_a_share_that_does_not_go_first():
    first = 11.5 / 10.01 - 1                                                # one that is bought for $11.50
    assert M.second(first, 11.5, 9., 10.01, 1.) == first
    assert M.second(first, 11.5, 9., 10.01, .6) == pytest.approx((.6 * 11.5 + .4 * 9 * .999) / 10.01 - 1)


def test_more_shares_only_if_at_least_200_fit():
    r = [(0, 10, 20., .10, 2020, .06), (20, 30, 20., .10, 2021, None)]
    one = 20 * 1.001
    assert M.account(r, 20000, .25, [2020, 2021])[0] == pytest.approx(249 * one * .06 / 20000)          # $5,000 buy 249 shares, and none of them goes first
    assert M.account(r, 20000, .25, [2020, 2021])[1] == pytest.approx(99 * one * .10 / 20000)           # not a range, or not known: 99
    assert M.account(r, 20000, .10, [2020, 2021])[0] == pytest.approx(99 * one * .10 / 20000)           # $2,000 buy 99
    assert M.account(r, 15000, .25, [2020, 2021])[0] == pytest.approx(99 * one * .10 / 15000)           # $3,750 would buy 187: not worth losing the first place
    assert M.account(r, 20000, .25, [2020, 2021], more=False)[0] == pytest.approx(99 * one * .10 / 20000)


def test_the_old_account_is_the_one_of_round_seventeen():
    r = [(i, i + 10, 10. + i, .01 * (i % 5 - 1), 2020 + i // 30) for i in range(60)]
    years = [2020, 2021]
    assert M.account([(*x, .02) for x in r], 20000, .25, years, more=False) == pytest.approx(Z.account(r, 20000, .25, years))


def test_the_pass_rule_of_round_twenty():
    years, first, other = 26, [.05] * 60, [.03, .04, .02] * 20
    old = {(s, p): np.full(years, .02) for s in M.SIZES for p in M.PARTS}
    more = {k: v + .01 for k, v in old.items()}
    assert M.verdict(first, other, old, more)["passed"]
    assert not M.verdict(first, [x - .01 for x in other], old, more)["passed"]                          # less than half of a share that goes first
    assert not M.verdict(first[:39], other[:39], old, more)["passed"]
    assert not M.verdict(first, other, old, more | {(20000, .10): old[20000, .10]})["passed"]
