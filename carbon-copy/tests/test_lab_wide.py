"""The wide lists are built from what was known on each day, and bad prints are repaired by fixed rules."""
import numpy as np

from engine import demo, lab, lab_wide as W


def test_bad_prints_are_repaired_and_real_crashes_stay():
    usd = np.full(100, 1e6)
    r = np.zeros(100)
    r[70] = -.6                                                     # no extra trading: a bad print
    assert W.repair(r, usd)[0][70] == 0
    busy = usd.copy(); busy[70] = 9e6
    assert W.repair(r, busy)[0][70] == -.6 and W.repair(r, busy)[1] == 0      # heavy trading: a real crash
    r[71] = 1.5                                                     # back the next day
    a, n = W.repair(r, busy)
    assert n == 1 and abs(np.prod(1 + a) - 1) < .01 and np.abs(a).max() < .12


def test_the_list_only_looks_back():
    m = demo.small_market(n=90, years=3.4)
    a = W.places(m)
    m.dv = m.dv.copy()
    m.dv[500:] = m.dv[500:, ::-1]
    b = W.places(m)
    assert (a[:500] == b[:500]).all() and (a[560] != b[560]).any() and sorted(a[499][a[499] < 10 ** 6]) == list(range(1, (a[499] < 10 ** 6).sum() + 1))


def test_todays_two_rules_are_in_the_search():
    assert lab.words(lab.TODAY).startswith("signal: year skipping a month, pick: half hot industries, n: 10") and "n: 5" in lab.words(W.SHORT)
    m = demo.small_market(n=90, years=3.4)
    one, luck = W.one_list(m, W.places(m), 60, [lab.TODAY, W.SHORT], str(m.days[300]), str(m.days[700]), (1,))
    assert len(one) == 4 and one[0][0].shape[0] == 2 and len(luck[0]) == 4 and (m.member.sum(1)[300:] <= 60).all()


def test_dividends_written_before_a_split_are_put_right():
    rows = [("2023-09-12", 2.0), ("2023-12-12", .2), ("2024-03-12", 2.0), ("2024-12-11", .23)]
    assert [round(a, 3) for _, a in W.split_dividends(rows, [("2024-10-03", 10.)])] == [.2, .2, .2, .23]
    rows = [("2023-11-17", 35.), ("2024-10-04", 75.), ("2025-09-02", 90.)]
    assert W.split_dividends(rows, []) == rows                      # special dividends stay


def test_a_ticker_given_to_another_company_starts_again():
    T = 700
    rng = np.random.default_rng(0)
    c = 10 * np.cumprod(1 + rng.normal(0, .01, (T, 3)), 0)
    c[300:330, 0] = np.nan
    c[330:, 0] *= 12
    P = dict(open=c, high=c, low=c, close=c, volume=np.full(c.shape, 1e6))
    moves = np.zeros(c.shape)
    moves[1:] = np.nan_to_num(c[1:] / c[:-1] - 1)
    out = W.clean(np.arange(T).astype(str), ["a", "b", "c"], P, moves)
    assert not np.isfinite(out["c"][:330, 0]).any() and np.isfinite(out["c"][330:, 0]).all() and np.isfinite(out["c"][:, 1]).all()


def test_a_price_ten_times_higher_overnight_is_no_gain():
    c = np.array([[10., 10, 10, np.nan], [10, 11, 10, np.nan], [10, 120, 95, 5], [11, 121, 94, 6]])
    out = W.another_company(c)
    assert np.isnan(out[:2, 1]).all() and out[2:, 1].tolist() == [120, 121]        # BNY was a bond fund for $10 one day and a bank for $109 the next
    assert (out[:, 2] == c[:, 2]).all() and (out[:, 0] == c[:, 0]).all() and out[2:, 3].tolist() == [5, 6] and np.isnan(c[0, 3])


def test_a_company_with_two_tickers_counts_once():
    T = 900
    rng = np.random.default_rng(1)
    c = 10 * np.cumprod(1 + rng.normal(0, .02, (T, 5)), 0)
    c[:, 1] = c[:, 0] * 3                                           # new ticker with the whole history, and an old one that ends
    c[700:, 0] = np.nan
    c[:400, 3] = c[:400, 2]                                         # a spin-off: the same past, then its own life
    c[:, 4] = 10 * np.cumprod(1 + (c[:, 2] / np.r_[c[:1, 2], c[:-1, 2]] - 1) + rng.normal(0, .001, T))      # another share class
    P = dict(open=c, high=c, low=c, close=c.copy(), volume=np.full(c.shape, 1e6))
    moves = np.zeros(c.shape)
    moves[1:] = np.nan_to_num(c[1:] / c[:-1] - 1)
    out = W.clean(np.arange(T).astype(str), list("abcde"), P, moves)          # the whole cleaning step
    assert out["names"].tolist() == ["b", "c", "d", "e"] and not np.isfinite(out["c"][:250, 2]).any() and np.isfinite(out["c"][420:, 2]).all() and (out["dv"][:250, 2] == 0).all()
    gone = W.one_company(c)
    assert gone.tolist() == [True, False, False, False, False]
    assert np.isfinite(c[:, 1]).all() and np.isfinite(c[:, 2]).all() and np.isfinite(c[:, 4]).all()
    left = np.isfinite(c[:, 3])
    assert not left[:250].any() and left[420:].all()


def test_a_split_the_file_forgot_30_years_ago_is_no_crash():
    assert W.forgotten_split("1996-06-13", 1.3062 / 13, [("2000-01-19", 2.), ("2026-06-12", 10.)])
    assert W.forgotten_split("1996-08-22", 9.846 / 27.125, [("2026-08-17", 2.793)])
    assert not W.forgotten_split("2000-09-29", .48, [("2005-02-28", 2.), ("2014-06-09", 7.), ("2020-08-31", 4.)])          # a real crash of half stays
    assert not W.forgotten_split("1997-03-24", .375, [("2007-11-27", 2.), ("2026-06-12", 10.)])
