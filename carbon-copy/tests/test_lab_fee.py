"""Round twenty-six: what the broker takes. Made-up offers, results worked out by hand."""
import json

import numpy as np
import pytest

from engine import config, lab_fee as B, lab_lost as Z

LEAST = 1 / .99


def offer(b=10, back=20, price=50 / 1.001, lead=.04, year=2020, should=1.05, least=LEAST, handed=True):
    return b, back, price, lead, year, should, least, handed


def test_the_fee_is_a_part_of_the_price():
    x = offer(should=1.05)                                                                                     # 50 dollars should become 52.50, and at least 1% of that has to be left
    lead = lambda start, fee, **k: B.account([x], start, .5, fee, **k)[0][19]
    assert lead(5000, 38) == pytest.approx((50 * 50 * .04 - 38) / 5000)                                         # 50 shares: 76 cents each, 50.76 is still under 51.975
    assert lead(5000, 98) == pytest.approx((100 - 98) / 5000) and lead(5000, 99) == 0                           # 50 + 98 / 50 = 51.96, 50 + 99 / 50 = 51.98
    assert lead(1000, 19) == pytest.approx((10 * 50 * .04 - 19) / 1000) and lead(1000, 20) == 0                 # 10 shares: it's too much from 19.75 on
    assert lead(1000, 38, look=False) == pytest.approx((20 - 38) / 1000)                                        # the old rule doesn't look
    assert B.account([x], 90, .5, 0)[1].sum() == 0                                                              # not even one share fits


def test_a_swap_has_to_give_103_for_every_100():
    x = offer(should=1.08, least=1.03)
    n = lambda fee: B.account([x], 5000, .5, fee)[1].sum()
    assert n(121) == 1 and n(122) == 0                                                                          # 2,500 dollars: 1.08 / (1 + 121 / 2500) = 1.0301


def test_only_whoever_hands_in_pays():
    assert B.account([offer(handed=False)], 5000, .5, 38)[0][19] == pytest.approx(.02)
    a = B.account([offer(), offer(b=12, back=22, year=2020), offer(b=13, back=30, year=2020), offer(b=25, back=40, year=2021)], 5000, .5, 38)
    assert a[1][19:21].tolist() == [2, 1]                                                                       # the third one finds no money. In 2021 it's free again
    assert B.ahead(*a) == (2, 2) and B.ahead(np.array([.1, 0, -.1]), np.array([1, 0, 2])) == (1, 2)


def test_without_a_fee_nothing_changes():
    rng = np.random.default_rng(1)
    r = sorted(offer(int(b), int(b) + int(rng.integers(5, 15)), float(rng.uniform(6, 300)), float(rng.normal(.03, .05)), 2001 + int(b) // 250, float(rng.uniform(LEAST, 1.3))) for b in rng.choice(6500, 200, replace=False))
    for start in (1000, 5000, 20000):
        for part in B.PARTS:
            assert np.allclose(B.account(r, start, part, 0)[0], Z.account([x[:5] for x in r], start, part, B.SPAN))


def test_the_pass_rule():
    good = [offer(b=100 * i, back=100 * i + 10, year=2001 + i // 4, should=1.12 if i % 2 else 1.02, lead=.10 if i % 2 else .01) for i in range(104)]
    assert B.verdict(good) == dict(parts=[True, True, True], passed=True)                                       # it leaves out the ones that bring less than the fee
    bad = [x[:3] + (-x[3],) + x[4:] for x in good]
    assert B.verdict(bad)["parts"][1:] == [False, False]


@pytest.mark.skipif(not (config.data_dir("lab") / "guess.json").exists(), reason="needs the files of the lab")
def test_the_real_offers():
    r, want = B.rows(), json.load(open(config.ROOT / "engine" / "exams.json"))["offers"]
    assert (len(r), sum(x[3] > 0 for x in r)) == tuple(want["both"]) and all(x[5] >= x[6] - 1e-9 for x in r)     # every one of them was a buy
    for start, table in want["sizes"]:
        for part, *numbers in table:
            v = B.account(r, start, part, 0)[0]
            assert np.allclose([v.mean(), v[-10:].mean(), v[-4:].mean()], numbers[:3], atol=.0006)
    assert list(want["fees"]) == [str(f) for f in B.FEES[1:]] and all([s for s, _ in t] == [s for s, _ in want["sizes"]] for t in want["fees"].values())
    for fee, sizes in want["fees"].items():                                                                     # what the app shows with a fee is the rule that takes part in everything
        for start, table in sizes:
            for part, a, b, c, won, worst in table:
                v = B.account(r, start, part, int(fee), look=False)[0]
                assert np.allclose([v.mean(), v[-10:].mean(), v[-4:].mean(), v.min()], [a, b, c, worst], atol=.0006) and (v > 0).sum() == won
    usd = lambda swaps: [99 * x[2] * x[3] for x in r if (x[6] > 1.02) == swaps]
    assert want["dollars"] == {k: [round(np.mean(usd(s))), round(np.median(usd(s)))] for k, s in (("money", False), ("swaps", True))}
