"""The shadow brain: 23 price clues with trained weights. It predicts next to the real one and never trades.
The clues are the ones in starter/timemachine/signals.py and clues.py, worked out for a single day."""
import numpy as np

from .score import standard, zrank


def clues(v, ok, zs=None):
    """{clue: z-score}. zs may pass in the z-scores that the trend, stability and candle analysts already made."""
    from .score import analyst_scores
    if zs is None:
        zs = analyst_scores(v, ok, only=("trend", "stability", "candles"))[1]
    t, f, R, M = v.t, v.f, v.ret, v.spy_ret
    a, b = zs["trend"], zs["stability"]
    z = dict(r12_1=a["year"], r6_1=a["half"], resid=a["own"], near_high=a["high"], smooth=a["smooth"], rev5=a["week"], idio=b["swings"],
             maxday=b["jump"], beta1=b["beta"], candle=zs["candles"]["patterns"])
    n, nan = v.n, np.full(v.n, np.nan)
    with np.errstate(all="ignore"):
        x = {"r1m": -(f[t] / f[t - 21] - 1), "r3m": f[t] / f[t - 63] - 1, "rev3y": -(f[t - 252] / f[t - 756] - 1) if t >= 757 else nan}
        month = np.array([d[:7] for d in map(str, v.days)])
        ends = np.where(month[1:] != month[:-1])[0]
        got = {str(month[e]): f[e] / f[p] - 1 for p, e in zip(ends[:-1], ends[1:])}
        y, m = int(month[-1][:4]), int(month[-1][5:7])
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        past = [got[f"{ny - q}-{nm:02d}"] for q in range(1, 6) if f"{ny - q}-{nm:02d}" in got]
        x["season"] = np.nanmean(np.stack(past), 0) if len(past) >= 2 else nan
        year = R[-252:]
        x["volchg"] = -R[-21:].std(0) / year.std(0)
        dv = np.nan_to_num(v.dv)
        mean = lambda k: dv[t - k + 1:t + 1].sum(0) / k
        x["trade_up"] = mean(21) / mean(252)
        q = year - year.mean(0)
        x["skew"] = -(q ** 3).mean(0) / year.std(0) ** 3
        over, during = v.o[-21:] / f[t - 21:t] - 1, f[t - 20:t + 1] / v.o[-21:] - 1
        x["overnight"] = np.where(np.abs(over) < .5, over, 0).sum(0)
        x["intraday"] = -np.where(np.abs(during) < .5, during, 0).sum(0)
        x["low52"] = -(f[t] / f[t - 251:t + 1].min(0) - 1)
        half, week, d63 = f[t - 21] / f[t - 126] - 1, f[t] / f[t - 5] - 1, mean(63)
        sm, lead = nan.copy(), nan.copy()
        for s in np.unique(v.sector[ok]) if ok.any() else []:
            i = np.where(ok & (v.sector == s))[0]
            if s >= 0 and len(i) >= 8:
                sm[i] = half[i].mean()
                top = i[np.argsort(-d63[i])[:max(2, len(i) // 5)]]
                lead[i] = week[top].mean() - week[i]
        x["sector_mom"], x["leaders"] = sm, lead
        rest, vol = R[-63:] - M[-63:, None], v.v[-63:]
        big = vol > 2.5 * np.nanmean(v.v[-252:], 0)
        x["bigday"] = np.where(big, rest, 0).sum(0)
    for k, val in x.items():
        z[k] = zrank(np.asarray(val, float), ok, np.full(n, -1) if k == "sector_mom" else v.sector)
    return z


def predict(z, brain, ok):
    """Score from the trained weights, or from a newer set of boosted trees if one was made."""
    names = list(brain["weights"])
    X = np.stack([np.nan_to_num(z[k]) for k in names], 1)
    if brain.get("model") is not None:
        s = brain["model"].predict(X)
    else:
        s = X @ np.array([brain["weights"][k] for k in names])
    return standard(np.where(ok, s, np.nan))
