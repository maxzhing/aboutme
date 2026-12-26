"""Short-term mode: the same riding rules with 5 stocks, all from the S&P 500. Checked once a month on purpose, because checking more often did worse.
Only S&P 500 companies, because their deepest falls were smaller in 3 of 4 periods (lab_fresh.py). No test has shown that this list makes more money: one did at first, but it used a wrong list of members."""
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
