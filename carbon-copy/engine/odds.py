"""The buy, hold and sell ratio."""
import numpy as np
from scipy.stats import norm


def odds(signal, normal_buy, normal_sell):
    """Chance of beating the S&P 500 by over half a wiggle, of trailing it by that much, and of anything between."""
    a, b = -norm.ppf(normal_buy), -norm.ppf(normal_sell)
    buy, sell = norm.cdf(np.asarray(signal) - a), norm.cdf(-np.asarray(signal) - b)
    return buy, 1 - buy - sell, sell


class TooGoodToBeTrue(RuntimeError):
    """An honest ratio only leans a few points. Anything near this level means a bug."""


def check(buy, alarm):
    top = float(np.nanmax(buy)) if np.size(buy) else 0.0
    if top >= alarm:
        raise TooGoodToBeTrue(f"A stock shows a {top:.0%} buy chance. That is a bug, so the run stopped.")
