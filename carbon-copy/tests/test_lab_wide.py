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
