"""Short-term mode: the same riding rules with 5 stocks. Checked once a month on purpose, because checking more often did worse."""
from . import rider


def decide(v, ok, cfg, blocked=()):
    s, r = cfg["short"], cfg["rider"]
    if rider.crash(v, s["wait_months"]):
        return dict(wait=True, picks=[])
    return dict(wait=False, picks=rider.picks(v, ok, s["industries"], s["winners"], blocked, r["min_industry"], r["strongest"]))
