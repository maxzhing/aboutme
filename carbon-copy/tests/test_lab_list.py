"""Round thirty-two: which companies should long term's analysts choose from? Only the parts that can be worked out by hand."""
from datetime import date

import numpy as np
import pytest

from engine import backtest, cal, config, lab_list as T
from engine.score import Scores


def test_a_period_starts_with_its_first_month():
    assert [T.begin(date(2015, 6, 30), k) for k in (1, 2, 3, 4)] == ["2015-04-01", "2015-01-01", "2014-10-01", "2014-07-01"]
    assert T.begin(date(2014, 12, 31), 4) == "2014-01-01" and T.begin(date(2015, 1, 31), 1) == "2014-11-01" and T.begin(date(2012, 2, 29), 1) == "2011-12-01"


def test_several_periods_in_a_row():
    assert np.allclose(T.chain([[1.1, 1.2], [.5, 2.0]]), [1, 1.1, 1.2, .6, 2.4])
    half, fund = np.array([1, 1.2, 1.2, 1.3]), np.array([1, 1, 1.5, 1.3])
    assert T.behind(half, fund) == pytest.approx(1 - (1.2 / 1.5) / 1.2) and T.behind(fund, fund) == 0


def result(end, best, low=1.0):
    return dict(half=[low, end], fund=[1.0, 1.1], all=[1.0, end], best=[best], every=[0.0])


def runs(*pairs):
    """{period: {late: {version: result}}} from (long, index) for each period: how much the half became, its best ideas, and how low it fell"""
    return {f"p{i}": {k: dict(long=result(*a), index=result(*b)) for k in T.LATE} for i, (a, b) in enumerate(pairs)}


def test_the_rule_needs_all_four():
    good = T.judge(runs(((1.1, .01), (1.3, .02)), ((1.2, .01), (1.3, .02)), ((1.2, .01), (1.1, .02))))
    assert good["passed"] and all(good["rule"].values())
    less = T.judge(runs(((1.1, .01), (1.2, .02)), ((1.2, .01), (1.3, .02)), ((1.9, .01), (1.1, .02))))
    assert not less["passed"] and not less["rule"]["grows more a year"] and less["rule"]["ahead in 2 of 3 periods"]
    once = T.judge(runs(((1.1, .01), (2.0, .02)), ((1.2, .01), (1.1, .02)), ((1.2, .01), (1.1, .02))))
    assert not once["passed"] and once["rule"]["grows more a year"] and not once["rule"]["ahead in 2 of 3 periods"]
    ideas = T.judge(runs(*[((1.1, .02), (1.3, .02))] * 3))
    assert not ideas["passed"] and [k for k, x in ideas["rule"].items() if not x] == ["better best ideas"]                  # a tie is no win
    deep = T.judge(runs(*[((1.1, .01), (1.3, .02, .7))] * 3))
    assert not deep["passed"] and [k for k, x in deep["rule"].items() if not x] == ["never further behind the fund"]


def test_the_middle_of_four_runs_counts():
    got = runs(*[((1.1, .01), (1.3, .02))] * 3)
    for p in got.values():
        p[0]["index"] = result(9.0, 9.0)                                      # one lucky run out of four
        p[1]["index"] = p[2]["index"] = p[3]["index"] = result(1.05, .0)
    assert not T.judge(got)["passed"]


class Days:
    """Just enough of a market for the calendar"""
    days = np.array([str(d) for d in cal.range_days(date(2015, 3, 2), date(2015, 6, 1))])

    def index(self, day):
        return int(np.searchsorted(self.days, day, "right")) - 1


def decisions(late, last="2015-04-24"):
    m = Days()
    r, seen = T.Weeks.__new__(T.Weeks), []
    r.m, r.late, r.may, r.known = m, late, None, {}
    r.day = lambda t: None
    r.decide = lambda t, monthly: seen.append((str(m.days[t]), monthly))
    r.run("2015-03-05", last)
    return seen


def test_the_day_of_the_week_moves_but_the_month_doesnt():
    friday, tuesday = decisions(0), decisions(3)
    assert friday[0] == ("2015-03-05", True)                                  # it starts right away
    assert [d for d, _ in friday[1:4]] == ["2015-03-06", "2015-03-13", "2015-03-20"]
    assert [d for d, _ in tuesday[1:4]] == ["2015-03-10", "2015-03-17", "2015-03-24"]
    monthly = lambda x: [d for d, first in x[1:] if first]
    assert monthly(friday) == ["2015-03-06", "2015-04-02"]                    # April 3 was Good Friday: the last trading day of that week is Thursday
    assert monthly(tuesday) == ["2015-03-30"]                                 # three trading days before that Thursday


def test_the_shorter_list_only_takes_choices_away():
    n = 6
    sc = Scores("2020-01-01", np.array([1, 1, 1, 1, 0, 1], bool), np.arange(n, dtype=float), np.ones(n), np.ones(n), {})
    r = T.Weeks.__new__(T.Weeks)
    r.may = None
    assert r.choice(0, sc) is sc
    r.may = np.array([[1, 0, 1, 0, 1, 0]], bool)
    x = r.choice(0, sc)
    assert x.ok.tolist() == [True, False, True, False, False, False] and x.score is sc.score and sc.ok.sum() == 5


def test_scores_are_worked_out_once_and_shared(monkeypatch):
    asked, known = [], {}
    monkeypatch.setattr(backtest.Replay, "scores", lambda self, t, v, ok: asked.append(t) or f"scores of {t}")
    a, b = T.Weeks.__new__(T.Weeks), T.Weeks.__new__(T.Weeks)
    a.known = b.known = known
    assert [a.scores(1, None, None), b.scores(1, None, None), b.scores(2, None, None)] == ["scores of 1", "scores of 1", "scores of 2"] and asked == [1, 2]


def test_nothing_of_the_plan_moved():
    assert T.SIZE == 1750 and T.LATE == (0, 1, 2, 3) and T.BEST == 20 and T.AHEAD == 63 and T.VERSIONS == ("long", "index")
    assert [e[2:] for e in T.ERAS] == [("2012-04-02", "2016-12-30"), ("2017-01-03", "2020-11-10"), ("2021-01-04", "2026-11-20")]
    assert config.load()["rider"]["share"] == .5                               # the analysts' half is half


def test_a_split_that_the_price_file_forgot_is_put_right():
    days = Days.days
    part = np.where(np.arange(len(days)) < 30, 2.02, 1.0)                     # people paid $100, then $50 after a 2 for 1 split, and the price without dividends never moved
    T.forgotten(part, days, days[33], 2.0)                                    # the first report with twice as many shares came three days later
    assert np.allclose(part, np.where(np.arange(len(days)) < 30, 1.01, 1.0))
    back = np.where(np.arange(len(days)) < 30, .07, 1.0)
    T.forgotten(back, days, days[29], 1 / 12)                                 # one new share for 12 old ones, on a day when the stock also moved
    assert np.allclose(back[:30], .07 * 12) and np.allclose(back[30:], 1)
    for step, r in ((1.0, 2.0), (.8, 2.0), (.5, 2.0), (1.02, 1.5)):          # the file knew the split, or the step is something else, like a part of the company that went to its owners
        same = np.where(np.arange(len(days)) < 30, step, 1.0)
        T.forgotten(same, days, days[31], r)
        assert np.allclose(same, np.where(np.arange(len(days)) < 30, step, 1.0))


def test_the_price_on_the_screen_was_the_one_before_later_splits(monkeypatch):
    days = np.array(["2020-01-02", "2020-01-03", "2020-01-06"])
    monkeypatch.setattr(T, "price_splits", lambda names: ({"a": [("2020-01-03", 4.0), ("2025-01-01", 10.0)], "b": [("2020-01-06", .1)]}, {}))
    x = T.seen(["a", "b"], days, np.array([[25., 30.], [26., 31.], [27., 32.]]))
    assert np.allclose(x, [[100, 3], [26, 3.1], [27, 32]])                     # a split after the last day of the file isn't in its prices
