"""Round 16: a company swaps its own shares for shares of a daughter company. Results worked out by hand."""
import csv
import io
import zipfile

import numpy as np
import pytest

from engine import lab_swaps as L

DAYS = np.arange("2020-01-01", "2020-03-01", dtype="datetime64[D]")        # every day counts as a trading day here
FLAT = (DAYS, np.full(len(DAYS), 100.), np.full(len(DAYS), 100.))
OFFER = dict(company="Big", daughter="Small", filed="2020-01-05", small="yes", ends="2020-02-03", morning="", moves=[], discount=7., most=5.5, raises=[], ratio=5.2, known="2020-02-01", minus=None, unit=1.)
OWN = (1 - L.COST) / (1 + L.COST)


def at(day):
    return int(np.searchsorted(DAYS, np.datetime64(day)))


def stock(price):
    return np.array([[price] * len(DAYS)] * 2 + [[0.] * len(DAYS), [1.] * len(DAYS)], float)


def test_a_swap():
    v = L.follow(OFFER, stock(100), stock(20), stock(21), FLAT)
    assert (v["bought"], v["sold"], v["how"]) == ("2020-01-29", "2020-02-10", "swapped")
    assert v["worth"] == pytest.approx(1 / .93)                             # 5.5 shares would be worth 1.10, the discount gives less
    assert v["last"] == pytest.approx(1.04)                                 # the final number of shares was known then
    assert v["gain"] == pytest.approx(5.2 * 21 / 100 * OWN - 1)
    assert v["lead"] == pytest.approx((1 + v["gain"]) * (1 - L.FUND) ** 2 - 1)


def test_the_fund_is_taken_off_for_the_same_days():
    up = np.linspace(100, 130, len(DAYS))
    v = L.follow(OFFER, stock(100), stock(20), stock(21), (DAYS, up * 2, up))
    assert v["fund"] == pytest.approx(up[at("2020-02-10")] / up[at("2020-01-29")] - 1)
    assert v["lead"] == pytest.approx((1 + v["gain"]) * (1 - L.FUND) ** 2 - 1 - v["fund"])


def test_the_highest_number_of_shares_counts():
    assert L.follow(OFFER, stock(100), stock(18.7), stock(21), FLAT) == "not worth it"          # 5.5 * 18.7 = 1.0285
    assert L.follow(OFFER, stock(100), stock(18.75), stock(21), FLAT)["worth"] == pytest.approx(1.03125)
    assert L.follow(OFFER, stock(100), stock(18.7), stock(21), FLAT, edge=None)["how"] == "sold"       # 5.2 * 18.7 is less than 100
    raised = OFFER | dict(raises=[("2020-01-28", 6.)])
    assert L.follow(raised, stock(100), stock(18.7), stock(21), FLAT)["worth"] == pytest.approx(1 / .93)
    assert L.follow(raised | dict(raises=[("2020-01-29", 6.)]), stock(100), stock(18.7), stock(21), FLAT) == "not worth it"        # raised on the day it would buy, too late to know


def test_a_dividend_that_the_new_shares_miss():
    v = L.follow(OFFER | dict(minus=1.), stock(100), stock(20), stock(19), FLAT)
    assert v["worth"] == pytest.approx(5.5 * 19 / 100) and v["last"] == pytest.approx(5.2 * 19 / 100) and v["how"] == "sold"


def test_a_fixed_number_of_shares():
    fixed = OFFER | dict(discount=None, most=None, ratio=.7, known="2020-01-05")
    assert L.follow(fixed, stock(100), stock(150), stock(150), FLAT)["worth"] == pytest.approx(1.05)
    assert L.follow(fixed, stock(100), stock(147), stock(150), FLAT) == "not worth it"


def test_nothing_is_swapped_when_the_new_shares_are_worth_less():
    old, now = stock(100), stock(20)
    now[1, at("2020-02-02"):] = 19                                          # the closing price of the day before the last day: 5.2 * 19 = 98.80
    old[0, at("2020-02-03")], old[2, at("2020-02-02")] = 97, 1.5            # sold on the last day, and a dividend on the way
    v = L.follow(OFFER, old, now, stock(30), FLAT)
    assert (v["how"], v["sold"], v["last"]) == ("sold", "2020-02-03", pytest.approx(.988))
    assert v["gain"] == pytest.approx((97 * (1 - L.COST) + 1.5) / (100 * (1 + L.COST)) - 1)


def test_dividends_of_the_old_share():
    old = stock(100)
    old[2, [at("2020-01-29"), at("2020-01-30"), at("2020-02-03"), at("2020-02-04")]] = 5, 1, 2, 7         # on the day it's bought and after the swap they belong to somebody else
    v = L.follow(OFFER, old, stock(20), stock(20), FLAT)
    assert v["gain"] == pytest.approx((5.2 * 20 * (1 - L.COST) + 3) / (100 * (1 + L.COST)) - 1)


def test_the_end_as_it_was_known():
    early, late = OFFER | dict(moves=[("2020-01-25", "2020-02-10")]), OFFER | dict(moves=[("2020-02-01", "2020-02-10")])
    assert str(DAYS[L.buying_day(early, DAYS)]) == "2020-02-05"
    assert str(DAYS[L.buying_day(late, DAYS)]) == "2020-01-29"
    assert L.follow(late, stock(100), stock(20), stock(20), FLAT)["sold"] == "2020-02-17"
    assert str(DAYS[L.buying_day(OFFER | dict(morning="yes"), DAYS)]) == "2020-01-28"        # ends before the market opens
    week = DAYS[(DAYS.astype("datetime64[D]").view("i8") - 4) % 7 < 5]
    assert str(week[L.last_day(week, "2020-02-02", "")]) == "2020-01-31" and str(week[L.last_day(week, "2020-02-03", "yes")]) == "2020-01-31"        # a Sunday, and a Monday morning


def test_no_peeking():
    old, now = stock(100), stock(20)
    base, b = L.follow(OFFER, old, now, stock(20), FLAT), at("2020-01-29")
    for p in (old, now):
        x = p.copy()
        x[1, b:] *= .5                                                      # the closing price of the day it buys, and everything after it
        v = L.follow(OFFER, x if p is old else old, x if p is now else now, stock(20), FLAT)
        assert v["worth"] == base["worth"] and v["bought"] == base["bought"]
    x = now.copy()
    x[:, at("2020-02-03"):] = 1                                             # the last day itself
    assert L.follow(OFFER, old, x, stock(20), FLAT)["how"] == "swapped"
    late = OFFER | dict(known="2020-02-03", ratio=1.)                       # the final number came out on the last day: the decision before it can't use it
    assert L.follow(late, old, now, stock(20), FLAT)["last"] == pytest.approx(1 / .93)


def test_missing_prices():
    old, now = stock(100), stock(20)
    now[:, at("2020-01-26"):at("2020-01-29")] = np.nan
    assert L.pair(old, now, at("2020-01-29")) == (100, 20)                  # the 25th is 3 days older than the 28th
    now[:, at("2020-01-25")] = np.nan
    assert L.pair(old, now, at("2020-01-29")) is None and L.follow(OFFER, old, now, stock(20), FLAT) == "missing"
    p = stock(20)
    p[:, at("2020-02-10"):at("2020-02-13")] = np.nan
    p[0, at("2020-02-13")] = np.nan
    assert L.trade(p, at("2020-02-10"), FLAT)[:2] == (at("2020-02-13"), 20)        # only a closing price
    p[:, at("2020-02-13")] = np.nan
    assert L.trade(p, at("2020-02-10"), FLAT) is None and L.follow(OFFER, old, stock(20), p, FLAT) == "missing"
    assert L.follow(OFFER, stock(5.4), stock(1.08), stock(1), FLAT) == "too cheap"


def test_the_price_series_has_to_fit_the_papers():
    p = stock(50)
    assert L.fitted(p, "2020-01-10", 50.5, DAYS)[1, 0] == 50
    assert L.fitted(p, "2020-01-10", 51.5, DAYS) is None
    assert L.fitted(p, "2020-01-10", 52, DAYS, [("2021-05-01", 1.04)])[1, 0] == pytest.approx(52)       # a small later spin-off is mixed into the old prices
    assert L.fitted(p, "2020-01-10", 52, DAYS, [("2019-05-01", 1.04)]) is None


def one(year, lead, price=100.):
    return dict(bought=f"{year}-05-05", lead=lead, price=price)


def test_the_pass_rule():
    good = [one(y, .05 + .01 * (y % 3)) for y in range(2001, 2027)]
    assert L.verdict(good)["passed"] and L.verdict(good)["often"] == 1
    assert not L.verdict([v for v in good if v["bought"][:4] != "2020"])["parts"][3]
    assert not L.verdict([v | dict(lead=-.01) if v["bought"] < "2010" else v for v in good])["parts"][0]
    assert not L.verdict([v | dict(lead=-.01) if i % 3 == 0 else v for i, v in enumerate(good)])["parts"][1]
    assert not L.verdict([one(y, 1. if y > 2023 else 0.) for y in range(2001, 2027)])["parts"][2]


def test_an_account():
    a = L.account([one(2010, .1), one(2020, .05, 10.)], 20000, .1)
    assert a["leads"][9] == pytest.approx(19 * 100.1 * .1 / 20000)          # 19 shares are the most that $2,000 buy
    assert a["leads"][19] == pytest.approx(99 * 10.01 * .05 / 20000)        # 99 shares are the most that are served first
    assert (a["ahead"], a["behind"]) == (2, 0)


def test_the_table():
    rows = L.table()
    good = [o for o in rows if o["small"] == "yes"]
    assert (len(rows), len(good)) == (36, 33)
    for o in good:
        end = L.known(o["ends"], o["moves"], np.datetime64("2030-01-01"))
        assert o["filed"] < o["ends"] <= end and o["known"] <= end and all(a[0] < b[0] and a[1] < b[1] for a, b in zip(o["moves"], o["moves"][1:]))
        if o["discount"]:
            assert o["ratio"] <= L.known(o["most"], o["raises"], np.datetime64("2030-01-01")) and 5 < o["discount"] < 13
        else:
            assert o["most"] is None and o["known"] == o["filed"]
    assert all(len(r["source"]) > 10 and (r["close"] or r["average"]) for r in csv.DictReader(open(L.EXTRA)))


def test_the_secs_lists():
    class Site:
        def get(self, url, raw=False):
            if url == L.PAGE:
                return b'<a href="/files/x/cnsfails201605b.zip">b</a> <a href="/files/x/cnsp_sec_fails_2008q3.zip">q</a> <a href="/files/x/cnsfails202401a.zip">a</a>'
            b = io.BytesIO()
            with zipfile.ZipFile(b, "w") as z:
                z.writestr("a.txt", "SETTLEMENT DATE|CUSIP|SYMBOL|QUANTITY (FAILS)|DESCRIPTION|PRICE\n20160520|07177M103|BXLT|1234|BAXALTA INC COM|42.50\n20160520|1|ZZ|1|OTHER|1\n")
            return b.getvalue()
    assert set(L.lists(Site())) == {("2016-05-16", "2016-05-31"), ("2008-07-01", "2008-09-31"), ("2024-01-01", "2024-01-15")}
