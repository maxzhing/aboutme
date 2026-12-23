"""The Rider: half of long term. It buys what is already winning, once a month. Same rules as starter/timemachine/rider.py."""
import numpy as np


def size_traded(v, t):
    """Dollars traded a day over the 63 days that end on day t."""
    w = v.dv[t - 62:t + 1]
    n = np.isfinite(w).sum(0)
    with np.errstate(all="ignore"):
        return np.where(n > 0, np.nansum(w, 0) / n, np.nan)


def crash(v, months):
    """True when the S&P 500 fund is lower than it was `months` ago. Then the money waits in the fund."""
    return bool(v.spy[-1] < v.spy[max(0, v.t - 21 * months)])


def rank(v, ok, min_industry=3, strongest=0.10):
    """All industries from hottest to coldest, each with its companies from biggest to smallest, and the strongest stocks, biggest first."""
    t = v.t
    now, then = size_traded(v, t), size_traded(v, t - 252) if t >= 314 else np.full(v.n, np.nan)
    ok = ok & v.live[t] & v.live[t - 252] & np.isfinite(now)
    with np.errstate(all="ignore"):
        year = v.f[t] / v.f[t - 252] - 1
        skip_month = v.f[t - 21] / v.f[t - 252] - 1
    heat = {}
    for i in range(len(v.industries)):
        q = np.where(ok & (v.industry == i) & np.isfinite(then))[0]
        if len(q) >= min_industry:
            heat[i] = float(np.average(year[q], weights=then[q]))

    def big(q):
        return [int(x) for x in q[np.argsort(-now[q], kind="stable")]]
    hot = [(i, heat[i], big(np.where(ok & (v.industry == i))[0])) for i in sorted(heat, key=heat.get, reverse=True)]
    q = np.where(ok)[0]
    strong = big(q[skip_month[q] >= np.quantile(skip_month[q], 1 - strongest)]) if len(q) else []
    return hot, strong, year, skip_month


def picks(v, ok, industries, winners, blocked=(), min_industry=3, strongest=0.10):
    """The list to hold, with a reason for each. `blocked` holds companies in real trouble; the next in line steps in."""
    hot, strong, year, skip_month = rank(v, ok, min_industry, strongest)
    out = []
    for place, (i, heat, line) in enumerate(hot[:industries], 1):
        for n in line:
            if n not in blocked:
                out.append(dict(i=n, why="industry", industry=v.industries[i], heat=heat, place=place, year=float(year[n])))
                break
    taken = {p["i"] for p in out}
    for n in [n for n in strong if n not in taken and n not in blocked][:winners]:
        out.append(dict(i=n, why="winner", industry=v.industries[v.industry[n]] if v.industry[n] >= 0 else "", year=float(year[n]),
                        strength=float(skip_month[n])))
    return out


def decide(v, ok, cfg, blocked=()):
    """The Rider's 10, or nothing if the crash check says wait."""
    r = cfg["rider"]
    if crash(v, r["wait_months"]):
        return dict(wait=True, picks=[])
    return dict(wait=False, picks=picks(v, ok, r["industries"], r["winners"], blocked, r["min_industry"], r["strongest"]))
