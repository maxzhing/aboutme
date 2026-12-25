"""Round twenty-five: companies that split their shares. Made-up prices, results worked out by hand."""
import math

import numpy as np
import pytest

from engine import lab_fair as Y, lab_splits as S

SIZE, D = S.EARLY + S.FAR + 1, S.EARLY


def split(at=100, sym="AAA", day="2010-06-01", f=2., price=50., usd=1e7, seed=0, **moves):
    """A stock whose price only moves in small random steps, and by `moves` on some days: dayM2=.05 is 5% two days before the split, day0 the day itself."""
    r = np.random.default_rng(seed).normal(0, .001, SIZE)
    for k, v in moves.items():
        r[D + (-int(k[4:]) if k[3] == "M" else int(k[3:]))] = v
    c = price * np.exp(np.cumsum(r) - r[0])
    return dict(sym=sym, day=day, at=at, ratio=f, a=c.copy(), c=c, usd=np.full(SIZE, usd), fa=np.full(SIZE, 100.), fc=np.full(SIZE, 100.), later=1.)


def test_which_numbers_are_splits():
    assert [S.ratio(x) for x in ("2:1", "3:2", "5:4", "125:100", "1.5:1", "4:3", "20:1", "5:2")] == [2, 1.5, 1.25, 1.25, 1.5, pytest.approx(4 / 3), 20, 2.5]
    assert not any(S.ratio(x) for x in ("1:10", "11:10", "6:5", "1253:1000", "1998:1000", "105:100", "129:100", "0:1", "1:1"))      # turned around, too small, or a part that was given away


def test_the_days_and_the_costs():
    x = split()
    x["a"][:] = 50.
    x["a"][D - 5], x["a"][D + 1], x["fa"][D - 5], x["fa"][D + 1] = 40., 44., 100., 102.
    assert S.lead(x) == pytest.approx(1.1 * .999 / 1.001 - 1 - (1.02 * .9999 ** 2 - 1))
    x["a"][D], x["a"][D + 2], x["a"][D - 6] = 1., 1., 1.                                                                           # no other day matters
    assert S.lead(x) == pytest.approx(1.1 * .999 / 1.001 - 1 - (1.02 * .9999 ** 2 - 1))


def test_which_splits_count():
    assert S.why_not(split()) is None
    assert S.why_not(split(price=5.)) == "too cheap" and S.why_not(split(price=5.) | dict(later=3.)) is None                        # what it cost then, and not today's price after later splits
    assert S.why_not(split(usd=4e6)) == "too little trading"
    x = split(usd=4e6)
    x["usd"][D - 5:] = 1e9                                                                                                         # the rush at the split itself doesn't count, nobody knew it when buying
    assert S.why_not(x) == "too little trading"
    assert S.why_not(split(dayM2=-math.log(2))) == "the price jumps" == S.why_not(split(day0=math.log(2))) and S.why_not(split(dayM2=.2)) is None
    x = split()
    x["c"][D + 1] = np.nan
    assert S.why_not(x) == "no prices"


def test_two_kinds_of_shares_count_once():
    a, b, other, later = split(sym="GOOG"), split(sym="GOOGL", usd=2e7), split(sym="ZZZ", seed=1), split(sym="GOOG", at=900)
    assert [(x["sym"], x["at"]) for x in S.once([a, b, other, later])] == [("GOOGL", 100), ("ZZZ", 100), ("GOOG", 900)]


def test_a_good_stock_alone_is_not_enough():
    """A stock that always beats the fund by 0.1% a day isn't special around its split."""
    x = split()
    x["c"] = 50 * np.exp(.001 * np.arange(SIZE))
    x["a"] = x["c"].copy()
    assert S.extra(x) == pytest.approx(0, abs=1e-12) and S.lead(x) > .003
    x["a"][D + 1:] *= 1.02
    assert S.extra(x) == pytest.approx(math.log(1.02))
    x["c"][D + 60] = np.nan
    assert np.isnan(S.extra(x))


def test_splits_of_one_month_are_one_bet():
    v = [.02, .01, .03, -.01] * 10
    alone = S.t_by_month(v, range(40))
    assert alone == pytest.approx(np.mean(v) / np.std(v) * 40 ** .5) and S.t_by_month(v * 4, [*range(40)] * 4) == pytest.approx(alone)    # four times the same news is no more news


def test_the_account():
    one, two = split(at=100, day="2010-06-01"), split(at=400, day="2011-08-01")
    y = S.years([one, two], [.05, -.02])
    assert y[2010] == pytest.approx(.005) and y[2011] == pytest.approx(-.002) and y[2012] == 0 and len(y) == 31
    many = [split(at=100 + i % 2) for i in range(20)]
    assert S.years(many, [.05] * 20)[2010] == pytest.approx(.05)                                                                   # twenty at once: a twentieth of the money in each


def test_the_first_rule():
    rng = np.random.default_rng(3)
    def world(lead, n=600):
        out = []
        for i in range(n):
            y, m = 1996 + i % 31, i // 31 % 12 + 1
            x = split(at=1000 + 20 * i, day=f"{y}-{m:02d}-10", seed=i)
            x["a"][D + 1] *= math.exp(lead + rng.normal(0, .02))
            out.append(x)
        return out
    good = S.first_verdict(world(.012))
    assert good["passed"] and good["splits"] == 600 and good["mean"] == pytest.approx(.0102, abs=.003)
    none = S.first_verdict(world(.002))
    assert not none["passed"] and not none["parts"]["always"] and none["parts"]["enough"]
    assert not S.first_verdict(world(.012, 480))["parts"]["enough"]


def row(i, price, nxt, year=1.1, weight=.01, second=False, name=""):
    return dict(id=i, name=name or str(i), weight=weight, price=price, year=year, next=nxt, how="", known=True, second=second)


DAYS = ["2010-03-31", "2010-06-30", "2010-09-30", "2010-12-31", "2011-03-31", "2011-06-30", "2011-09-30"]


def test_the_reports_show_the_splits():
    t = {d: [row(1, 100., 1.1), row(2, 50., 1.05)] for d in DAYS[:-1]}
    for d in DAYS[1:-1]:
        t[d][0] = row(1, 55., 1.0)                                       # 100 grew by 10% and was split: 55
        t[d][1] = row(2, 52.5, 1.0)                                      # only grew
    assert S.seen(t, DAYS) == {"2010-06-30": {1}}
    own = {d: [r["id"] for r in S.split_lately(t, DAYS, S.seen(t, DAYS), d)[1]] for d in DAYS[:-1]}
    assert own == {"2010-03-31": [], "2010-06-30": [1], "2010-09-30": [1], "2010-12-31": [1], "2011-03-31": [1], "2011-06-30": []}  # for a year, and nobody could know it before
    t["2010-06-30"][0] = row(1, 52., 1.0)                                # 100 * 1.1 / 52 = 2.115: a part of the company was given away, that's no split
    assert S.seen(t, DAYS) == {}


def test_the_twins():
    t = {d: [row(1, 100., 1.1, 1.5)] + [row(i, 50., 1.0 + i / 1000, 1.5 + i / 100) for i in range(2, 40)] for d in DAYS[:-1]}
    for d in DAYS[1:-1]:
        t[d][0] = row(1, 55., 1.2, 1.5)
    when, index = S.seen(t, DAYS), dict.fromkeys(DAYS, 100.)
    got = S.against_twins(t, DAYS, index, when)
    assert [y for y, _ in got] == [2010, 2010, 2011, 2011] and got[0][1] == pytest.approx(1.2 - np.mean([1 + i / 1000 for i in range(2, 12)]))      # the ten that grew the most alike


def test_at_most_a_tenth_in_one_stock():
    r, days = row(1, 50., 1.2), DAYS[:2]
    index = {days[0]: 100., days[1]: 100.}
    v = Y.account({days[0]: [r]}, days, index, 0, most=.1)[days[1]][0]
    assert v == pytest.approx((1 - .001 * 1) * (.1 * 1.2 + .9)) and Y.account({days[0]: [r]}, days, index, 0)[days[1]][0] == pytest.approx(.999 * 1.2)
