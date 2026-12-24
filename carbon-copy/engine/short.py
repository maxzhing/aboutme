"""Short-term mode: the same riding rules with 5 stocks, all from the S&P 500. Checked once a month on purpose, because checking more often did worse.
The S&P 500 part comes from the lab's seventh round (lab_fresh.py): it was the only change that passed a test whose pass rule was written down first."""
from . import rider


def decide(v, ok, cfg, blocked=()):
    s, r = cfg["short"], cfg["rider"]
    if rider.crash(v, s["wait_months"]):
        return dict(wait=True, picks=[])
    if s["only_sp500"]:
        if v.sp500 is None:
            return dict(wait=False, picks=[], missing=True)
        ok = ok & v.sp500
    got = rider.picks(v, ok, s["industries"], s["winners"], blocked, r["min_industry"], r["strongest"])
    return dict(wait=False, picks=[dict(p, sp500=s["only_sp500"]) for p in got])
