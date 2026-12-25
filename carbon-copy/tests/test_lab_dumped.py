"""Round 14: stocks thrown out of the S&P 500. The arithmetic by hand, and a look at the table itself."""
import csv

import pytest

from engine import lab_dumped as L

DAYS = ["2000-06-30", "2000-12-31", "2001-06-30", "2001-12-31", "2002-06-30"]
INDEX = {"2000-06-30": 100., "2000-12-31": 110., "2001-02-15": 120., "2001-06-30": 132., "2001-12-31": 100., "2002-06-30": 125.}


def stock(prices, day=DAYS[0], end="", paid=0., **extra):
    return dict(name="Example", day=day, prices=prices, end=end, paid=paid, how="", extra={k[1:].replace("_", "-"): v for k, v in extra.items()})


def test_a_split_and_a_part_that_was_given_away_count():
    s = stock([10, 12, 7, 7, 7], d2001_06_30=(2., 1.))                      # 2 shares for 1, and a part worth $1 for each old share
    g = L.grow(s, DAYS, INDEX)
    assert g[DAYS[1]] == pytest.approx(1.2)
    assert g[DAYS[2]] == pytest.approx((7 * 2 + 1) / 10)
    assert g[DAYS[4]] == pytest.approx(1.5)


def test_when_a_stock_ends_the_money_goes_into_the_fund():
    bought = L.grow(stock([10, 12], end="2001-02-15", paid=15), DAYS, INDEX)
    assert bought[DAYS[1]] == pytest.approx(1.2)
    assert bought[DAYS[2]] == pytest.approx(1.5 * 132 / 120)
    assert bought[DAYS[4]] == pytest.approx(1.5 * 125 / 120)
    assert L.grow(stock([10, 12], end="2001-02-15", paid=0), DAYS, INDEX)[DAYS[4]] == 0          # it failed
    gone = L.grow(stock([10, 12], end=DAYS[1], paid=12), DAYS, INDEX)          # no fund owns it any more: sold at its last price
    assert gone[DAYS[2]] == pytest.approx(1.2 * 132 / 110)


def test_the_lead_is_after_two_trades():
    (day, name, lead), = L.leads([stock([10, 12, 15, 15, 15])], DAYS, INDEX, 1)
    assert lead == pytest.approx(1.5 * .999 ** 2 - 1.32)
    assert L.leads([stock([10, 12, 15], day=DAYS[2])], DAYS, INDEX, 3) == []          # its 3 years aren't over


def test_the_account_never_puts_more_than_a_tenth_into_one_stock():
    line = L.account([stock([10, 20, 20, 20, 20])], DAYS, INDEX, 1)
    first = 1 - .001                                                         # $1 is put to work, that costs 0.10%
    assert line[DAYS[1]][0] == pytest.approx(first * (.1 * 2 + .9 * 1.1))
    assert [v[2] for v in line.values()] == [1, 1, 0, 0, 0]                  # owned for one year
    assert line[DAYS[4]][1] == pytest.approx(1.25)


def test_the_account_shares_the_money_out_evenly_and_only_uses_the_past():
    many = [stock([10, 11 + i / 10, 12, 13, 14]) for i in range(20)]
    a = L.account(many, DAYS, INDEX, 3)
    assert a[DAYS[1]][0] == pytest.approx(.999 * sum(1.1 + i / 100 for i in range(20)) / 20)
    b = L.account([dict(s, prices=s["prices"][:3] + [99, 99]) for s in many], DAYS, INDEX, 3)
    assert a[DAYS[2]] == b[DAYS[2]] and a[DAYS[3]] != b[DAYS[3]]


def test_the_lead_by_calendar_year():
    line = {"2000-06-30": (1., 1., 0), "2000-12-31": (2., 1., 0), "2001-06-30": (3., 1., 0), "2001-12-31": (2.2, 1.05, 0), "2002-06-30": (2.2, 1.05, 0)}
    assert L.by_year(line) == {"2001": pytest.approx(.05), "2002": pytest.approx(0)}


@pytest.mark.parametrize("table", [L.OUT, L.IN])
def test_every_line_of_the_table_fits_together(table):
    days, index = L.levels()
    assert days == sorted(days) and len(index) > len(days)
    for s in L.load(table):
        i, n = days.index(s["day"]), len(s["prices"])
        last = days[i + n - 1]
        assert min(s["prices"][:-1] + [1]) > 0
        assert last <= L.later(s["day"], 3)
        assert set(s["extra"]) <= set(days[i + 1:i + n])
        if s["end"]:
            assert s["end"] in index and last <= s["end"] <= (days + ["9999"])[i + n]
            assert (s["paid"] == 0) == (s["how"] == "failed" or s["how"] == "not looked up" and s["prices"][-1] < 1)
        else:
            assert last == min(L.later(s["day"], 3), days[-1])          # every report in its 3 years has a price


def test_every_ending_from_the_limit_on_was_looked_up():
    rows = list(csv.DictReader(open(L.OUT)))
    big = [r for r in rows if float(r["prices"].split()[0]) >= L.LEAST]
    assert len(big) == 301 and len(rows) == 363
    assert {r["how"] for r in big} == {"", "bought", "failed", "dropped"}
    assert all(r["source"] for r in big if r["how"] or r["splits"] or r["parts"])
