"""Stability: does the price move calmly? It holds 0 votes at the start, because calm stocks didn't beat random pickers."""
import numpy as np


def signals(v, ok):
    beta, _ = v.beta_and_rest
    return {"swings": (-v.own_vol, 1), "jump": (-v.ret[-21:].max(0), 1), "beta": (-np.abs(beta - 1), 1)}
