"""Old prices: what people really paid, without a look at later dividends."""
import numpy as np

from engine import history
from tests.conftest import needs_history


def line(*steps, start=100.0):
    """The price people paid and the factor of the file, from (move of the price, step of the factor) for each day. The factor ends at 1, like in the file."""
    paid, factor = [start], [1.0]
    for move, step in steps:
        paid.append(paid[-1] * move)
        factor.append(factor[-1] * step)
    paid, factor = np.array(paid)[:, None], np.array(factor)[:, None]
    factor = factor / factor[-1]
    return paid, paid * factor, factor


def test_later_dividends_dont_make_the_old_price_smaller():
    paid, close, factor = line((.98, 1 / .98), (1.01, 1), (.97, 1 / .97))                    # two dividends of 2% and 3%
    assert close[0, 0] < 96 and np.allclose(history.before_dividends(close, factor), paid)


def test_a_split_does():
    paid, close, factor = line((.98, 1 / .98), (.26, 4), (1.02, 1), (8.1, .125))              # a dividend, 4 for 1, a normal day, 1 for 8
    out = history.before_dividends(close, factor)[:, 0]
    assert np.allclose(out, paid[:, 0] * [2, 2, 8, 8, 1])                                     # in today's units: 4 new ones for each old one, then 1 for 8


def test_a_spin_off_is_not_a_split_and_a_mistake_in_the_file_isnt_either():
    paid, close, factor = line((.8, 1.239), (1.01, 3.9973), (1.0, 1 / 3.9973), (1.01, 4), (.99, .25))
    assert np.allclose(history.before_dividends(close, factor), paid)                          # an odd number, and steps that the price never took


def test_days_without_a_price_stay_empty():
    paid, close, factor = line((1.01, 1), (.5, 2), (1.02, 1))
    close[0], close[2] = np.nan, np.nan
    out = history.before_dividends(close, factor)[:, 0]
    assert np.isnan(out[[0, 2]]).all() and np.allclose(out[[1, 3]], [paid[1, 0] / 2, paid[3, 0]])


@needs_history
def test_prices_that_everyone_can_look_up():
    m = history.load("new")
    t = m.index("2021-01-04")
    for s, x in (("KO", 52.76), ("MO", 40.84), ("XOM", 41.50), ("AAPL", 129.41), ("NVDA", 524.54 / 40), ("GE", 10.47 * 8)):
        assert abs(m.raw[t, m.at[s]] / x - 1) < .002, s
    last = m.raw[-1] / m.c[-1]
    assert np.nanmax(np.abs(last[np.isfinite(last)] - 1)) < .15                              # at the end both are nearly the same
