"""Round twenty-seven: funds that are sold for the tax at the end of the year. Made-up prices, results worked out by hand."""
import csv
import json

import numpy as np
import pytest

from engine import config, lab_funds as F, lab_yearend as Y
from engine.store import Store

DAYS = np.arange(np.datetime64("2000-01-03"), np.datetime64("2005-03-01"))
DAYS = DAYS[np.is_busday(DAYS)]
at = lambda d: int(np.where(DAYS == np.datetime64(d))[0][0])


def world(n=14, **drops):
    """Funds that cost $20 every day and pay nothing. f3=-.2 lets the fourth one lose a fifth in the middle of 2003, for good."""
    size = (len(DAYS), n)
    c = np.full(size, 20.)
    for k, x in drops.items():
        c[at("2003-06-02"):, int(k[1:])] *= 1 + x
    return [DAYS, [f"F{i}" for i in range(n)], c, c.copy(), np.full(size, 1e6), c / c[0], np.full(len(DAYS), 100.), np.full(len(DAYS), 100.)]


def test_the_days():
    y = {w[0]: [str(DAYS[i]) for i in w[1:]] for w in Y.windows(DAYS)}
    assert y == {2002: ["2001-12-31", "2002-12-25", "2002-12-26", "2003-01-31"], 2003: ["2002-12-31", "2003-12-25", "2003-12-26", "2004-01-30"], 2004: ["2003-12-31", "2004-12-27", "2004-12-28", "2005-01-31"]}
    real = np.array(["2025-12-31", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28", "2026-12-29", "2026-12-30", "2026-12-31", "2027-01-04", "2027-01-29"], "datetime64[D]")
    assert [str(real[i]) for i in Y.windows(real, final=2026)[0][1:]] == ["2025-12-31", "2026-12-24", "2026-12-28", "2027-01-29"]               # this year: decided on Thursday, bought on Monday
    assert [str(DAYS[i]) for i in Y.windows(DAYS, 6)[0][1:]] == ["2001-06-29", "2002-06-24", "2002-06-25", "2002-07-31"]                          # and the same at the end of another month
    assert not Y.windows(real)                                                                                                                       # a year without its January isn't there


def test_only_losers_and_at_most_ten():
    d = world(f3=-.2, f5=-.3, f7=.4)
    w = Y.windows(DAYS)[1]
    ok = F.usable(d[2], d[4], d[5], w[2])
    assert ok.all() and Y.losers(d[5], ok, w[1], w[2]) == [5, 3]                                                                                   # the one that gained and those that stood still aren't in it
    many = world(**{f"f{i}": -.01 * (i + 1) for i in range(14)})
    assert Y.losers(many[5], ok, w[1], w[2]) == [13, 12, 11, 10, 9, 8, 7, 6, 5, 4] and len(Y.losers(many[5], ok, w[1], w[2], 20)) == 14
    ok[13] = False                                                                                                                                   # not usable: too cheap, too new or hardly traded
    assert Y.losers(many[5], ok, w[1], w[2])[0] == 12 and Y.best(many[5], ok, w[1], w[2], 2) == [0, 1]
    cheap = world(f3=-.8)
    assert not F.usable(cheap[2], cheap[4], cheap[5], w[2])[3]                                                                                      # $4


def test_the_result_of_one_turn():
    d = world(f3=-.2, f5=-.3)
    w = Y.windows(DAYS)[1]
    a, avg, sold, bought = d[3], d[7], w[4], w[3]
    a[bought, 3], a[sold, 3], avg[sold] = 15.2, 16.8, 101.                                                                                          # it costs $16 at the close, 5% less in the middle of the day, and 5% more on the day of the sale
    r = Y.turn(d, Y.average_price(d[2], a, d[5]), w)
    keep = .9985 / 1.0015 * .9999 ** 2
    assert r["lead"] == pytest.approx((16.8 / 15.2 * keep - 1.01 + keep - 1.01) / 10) and r["market"] == pytest.approx(.01)
    pool = (13 + 16.8 / 15.2) / 14
    assert r["pool"] == pytest.approx(pool - 1) and r["over"] == pytest.approx(r["lead"] - .2 * (pool - 1.01))                                      # the average fund, in the same two places
    assert (r["bought"], r["sold"], r["usable"]) == ("2003-12-26", "2004-01-30", 14) and [p[:2] for p in r["picks"]] == [("F5", -.3), ("F3", -.2)]
    none = Y.turn(world(), Y.average_price(*(world()[i] for i in (2, 3, 5))), w)
    assert none["lead"] == 0 == none["over"] and none["picks"] == []                                                                                # nobody lost: everything stays in the S&P 500 fund


def test_no_look_into_the_future():
    d, w = world(f3=-.2, f5=-.3), Y.windows(DAYS)[1]
    before = Y.turn(d, Y.average_price(d[2], d[3], d[5]), w)["picks"]
    for x in (d[2], d[3], d[4], d[5]):
        x[w[2] + 1:] *= np.random.default_rng(1).uniform(.2, 3, x[w[2] + 1:].shape)                                                                # everything after the decision is different
    after = Y.turn(d, Y.average_price(d[2], d[3], d[5]), w)["picks"]
    assert [p[:2] for p in before] == [p[:2] for p in after] and before != after


def rows(lead, over=.01):
    return [dict(year=2002 + i, lead=x, over=over if np.isscalar(over) else over[i]) for i, x in enumerate(lead)]


def test_the_rule():
    good = [.03, .02, .01, -.01] * 6
    v = Y.verdict(rows(good))
    assert v["passed"] and v["parts"] == [True] * 5 and v["n"] == 24 and v["ahead"] == 18 and v["lead"] == pytest.approx(.0125)
    assert v["t"] == pytest.approx(np.mean(good) / np.std(good, ddof=1) * 24 ** .5) and v["without"] == pytest.approx((sum(good) - .06) / 22)
    assert Y.verdict(rows([x / 2 for x in good]))["parts"] == [False, True, True, True, True]                                                      # half as much is less than 1%
    assert Y.verdict(rows([.2, -.15] * 12))["parts"] == [False, True, False, True, True]                                                            # a lot on average, but it's a coin toss
    assert Y.verdict(rows([.04] * 16 + [-.001] * 8))["parts"] == [True, False, False, True, True]                                                  # it's over since 2018
    assert Y.verdict(rows([.9, .9] + [-.001] * 6 + [.001] * 16))["parts"][3] is True and not Y.verdict(rows([.9, .9] + [-.01] * 22))["parts"][3]     # two lucky years
    assert Y.verdict(rows(good, [.01] * 16 + [-.001] * 8))["parts"] == [True, True, True, True, False]                                             # the other funds did as well


def test_the_whole_program_on_made_up_numbers(monkeypatch, tmp_path, capsys):
    days = np.arange(np.datetime64("2000-01-03"), np.datetime64("2026-03-01"))
    days = days[np.is_busday(days)]
    r = np.random.default_rng(5)
    c = 20 * np.exp(np.cumsum(r.normal(0, .004, (len(days), 30)), 0) * .5)
    spy = 100 * np.exp(np.cumsum(r.normal(0, .004, len(days))) * .5)
    monkeypatch.setattr(F, "load", lambda: (days, [f"F{i}" for i in range(30)], c, c, np.full(c.shape, 1e6), c / c[0], spy, spy))
    monkeypatch.setattr(config, "data_dir", lambda *a: tmp_path)
    Y.main()
    text, out = capsys.readouterr().out, json.load(open(tmp_path / "yearend.json"))
    assert out["rule"]["n"] == 24 == len(out["rows"]) and "the same rule at the end of month 11" in text and len(out["information"]) == 15
    assert out["rule"]["lead"] == pytest.approx(np.mean([x["lead"] for x in out["rows"]])) and abs(out["rule"]["lead"]) < .02


def test_the_fresh_exam(home, capsys):
    """The two lists that were written down on December 25, 2026, and the sum that will judge them."""
    lists = {k: [r["symbol"] for r in csv.DictReader(open(Y.LIST)) if r["form"] == k] for k in ("losers", "alike")}
    known = {r["symbol"] for r in csv.DictReader(open(F.LIST))}
    assert all(len(set(x)) == 10 and set(x) <= known for x in lists.values())
    s, days = Store(), ["2026-12-28", "2026-12-29", "2027-01-15", "2027-01-29"]
    price = lambda sym, day, c, vw=None: dict(sym=sym, day=day, c=c, vw=vw, src="massive")
    s.put("prices", [price("SPY", d, c, c) for d, c in zip(days, (700., 710., 705., 707.))] + [price(x, d, 10., 10.) for x in lists["losers"][1:] for d in days])
    a = lists["losers"][0]
    s.put("prices", [price(a, d, c, vw) for d, c, vw in zip(days, (10., 10.2, 5.2, 5.5), (9.8, 10.2, 5.2, 5.4))])
    s.put("actions", [dict(sym=a, day="2027-01-15", kind="split", value=2., src="massive"), dict(sym=a, day="2027-01-20", kind="dividend", value=.1, src="massive"), dict(sym=a, day="2026-12-28", kind="dividend", value=5., src="massive")])
    x = Y.exam(s)
    gain = 10 / 9.8 * (10.2 / 10) * (5.2 * 2 / 10.2) * (5.6 / 5.2) * (5.4 / 5.5)                                                                     # the payout of the first day belongs to whoever owned it the evening before
    keep = .9985 / 1.0015 * .9999 ** 2
    assert x["losers"]["funds"][a] == pytest.approx(gain) and x["losers"]["lead"] == pytest.approx((gain * keep + 9 * keep) / 10 - 1.01)
    assert x["alike"]["lead"] is None                                                                                                                # no prices, no result
    Y.tell(s)
    said = capsys.readouterr().out
    assert "alike: no result, because a price is missing" in said and f"losers: {x['losers']['lead']:+.2%} over the S&P 500 fund, which made +1.00%" in said and "ADX missing" in said
