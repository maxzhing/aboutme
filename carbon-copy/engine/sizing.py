"""How sure, and how much. Plain wrappers around core.py for one stock at a time and for whole lists."""
import numpy as np

from .core import raw_size


def size(trust, score, vol, cfg, horizon=None):
    a = cfg["account"]
    raw = raw_size(float(trust), float(score), float(vol), a["kelly_fraction"], horizon or cfg["decisions"]["main_horizon"])
    return min(raw, a["max_position"])


def how_sure(trust, score, vol, cfg):
    """0 to 10. Ten means the size hit the most the rules allow in one stock."""
    a = cfg["account"]
    raw = raw_size(float(trust), float(score), float(vol), a["kelly_fraction"], cfg["decisions"]["main_horizon"])
    return int(np.floor(10 * min(1.0, raw / a["max_position"]) + 0.5))


def my_copy(share, budget):
    return round(share * budget + 1e-9, 2)
