"""Learning from finished results only: trust, votes, the split between the halves, the shadow challenger, and the mistakes list.
Nothing here can change a risk limit: those live in config.toml, and this file never writes to it."""
import io
import json

import numpy as np

from . import answers, core

ANALYSTS = ("trend", "growth", "quality", "value", "owners", "ripple", "stability", "news", "boom", "crowd", "candles")


# ---- predictions and grades --------------------------------------------------------------------------------
def pack(**arrays):
    f = io.BytesIO()
    np.savez_compressed(f, **arrays)
    return f.getvalue()


def unpack(blob):
    return dict(np.load(io.BytesIO(blob), allow_pickle=False))


def grade(m, p, h, normal):
    """Compare one day's predictions with what happened. Returns a row for the grades table, or None if it is too early."""
    t = m.index(p["day"])
    if t < 0 or str(m.days[t]) != p["day"]:
        return None
    y = answers.forward(m, t, h)
    if y is None:
        return None
    x = unpack(p["blob"])
    at = np.array([m.at.get(str(s), -1) for s in x["syms"]])
    ok = x["ok"] & (at >= 0)
    r = np.where(at >= 0, y[at], np.nan) / (x["vol"] * np.sqrt(h / 252))
    by = {str(a): answers.ic(x["by"][i], r, ok) for i, a in enumerate(x["analysts"])}
    for q, z in zip(x.get("ideas", ()), x.get("found", ())):       # did mixing in a found idea make the score better?
        a = np.where(np.isfinite(z), z, 0)
        by["lift:" + str(q)] = answers.ic(x["score"] + .1 * a, r, ok) - answers.ic(x["score"], r, ok)
    k = list(x["horizons"]).index(h)
    buy = x["buy"][k]
    cal = []
    use = ok & np.isfinite(r) & np.isfinite(buy)
    edges = np.array([0, .24, .27, .30, .33, 1.0])
    for a, b in zip(edges[:-1], edges[1:]):
        q = use & (buy >= a) & (buy < b)
        if q.any():
            cal.append([float(a), int(q.sum()), float(buy[q].sum()), int((r[q] > .5).sum())])
    return dict(day=p["day"], horizon=h, n=int(use.sum()), late=p["late"], ic=answers.ic(x["score"], r, ok), by_analyst=json.dumps(by),
                challenger=answers.ic(x["challenger"], r, ok), calibration=json.dumps(cal))


def checked(m, p, h, top):
    """The same check in plain numbers: how many of that day's `top` best ideas ended ahead of the fund, and how many of all stocks that were scored."""
    y, x = answers.forward(m, m.index(p["day"]), h), unpack(p["blob"])
    at = np.array([m.at.get(str(s), -1) for s in x["syms"]])
    y = np.where(at >= 0, y[at], np.nan)
    use = np.where(x["ok"] & np.isfinite(y) & np.isfinite(x["score"]))[0]
    best = use[np.argsort(-x["score"][use], kind="stable")[:top]]
    return dict(day=p["day"], h=h, n=len(best), won=int((y[best] > 0).sum()), all=len(use), all_won=int((y[use] > 0).sum()))


def _live(grades, h):
    return [g for g in grades if g["horizon"] == h and not g["late"] and np.isfinite(g["ic"])]


# ---- trust and votes ---------------------------------------------------------------------------------------
def priors(cfg):
    t = cfg["trust"]
    return {21: t["start_21"], cfg["decisions"]["main_horizon"]: t["prior_mean"], 252: t["start_252"]}


def trust(grades, cfg, past=None):
    """{horizon: dict(trust, sd, chance, days, ic, swing)}. past: optional {horizon: (average IC, swing, days)}, counted as half."""
    t = cfg["trust"]
    out = {}
    for h, start in priors(cfg).items():
        x = np.array([g["ic"] for g in _live(grades, h)])
        mean, sd, days = (float(x.mean()), float(x.std()), len(x)) if len(x) else (0.0, 0.0, 0)
        if past and h in past:
            pm, ps, pd = past[h]
            pd = pd * cfg["learning"]["past_weight"]
            mean = (mean * days + pm * pd) / (days + pd)
            sd, days = max(sd, ps), days + pd
        a, b, c = core.trust_of(mean, sd, float(days), h, start, t["prior_sd"] * start / t["prior_mean"], t["ic_sd_floor"])
        out[h] = dict(trust=a, sd=b, chance=c, days=len(x), ic=float(x.mean()) if len(x) else None, swing=float(x.std()) if len(x) else None)
    return out


def share_out(want, now, step, top):
    """The vote totals closest to `want` that add to 100, move at most `step` from `now`, and stay between 0 and `top`."""
    names = list(now)
    w, n = np.array([want[k] for k in names], float), np.array([now[k] for k in names], float)
    lo, hi = np.maximum(n - step, 0), np.minimum(n + step, np.maximum(top, n - step))
    a, b = -200.0, 200.0
    for _ in range(80):
        c = (a + b) / 2
        if np.clip(w + c, lo, hi).sum() > 100:
            b = c
        else:
            a = c
    v = np.clip(w + a, lo, hi)
    return {k: round(float(x), 6) for k, x in zip(names, v)}


def votes(grades, now, start, cfg):
    """Each analyst earns or loses votes by its own record, slowly."""
    t, c, h = cfg["trust"], cfg["learning"], cfg["decisions"]["main_horizon"]
    post = {}
    for a in now:
        x = np.array([v for v in (json.loads(g["by_analyst"]).get(a) for g in _live(grades, h)) if v is not None and np.isfinite(v)])
        prior = c["vote_prior"] * start.get(a, 0) / 100
        post[a] = core.trust_of(float(x.mean()) if len(x) else 0.0, float(x.std()) if len(x) else 0.0, float(len(x)), h, prior, t["prior_sd"], t["ic_sd_floor"])[0]
    good = {a: max(p, 0.0) for a, p in post.items()}
    total = sum(good.values())
    if total <= 0:
        return dict(now), post
    want = {a: 100 * p / total for a, p in good.items()}
    return share_out(want, now, c["max_vote_move"], c["max_vote"]), post


def new_share(share, sides, fund, days, cfg):
    """Every 3 months after 126 trading days, 5 points of the account move to the half that is further ahead."""
    c = cfg["learning"]
    if days < c["share_after"] or abs(sides["rider"] - sides["analysts"]) < 1e-9:
        return share
    s = share + (c["share_step"] if sides["rider"] / fund > sides["analysts"] / fund else -c["share_step"])
    return round(min(1 - c["share_floor"], max(c["share_floor"], s)), 4)


# ---- challenger --------------------------------------------------------------------------------------------
def bootstrap(diff, block=63, times=2000, seed=0):
    """90% range of the average difference, drawn in blocks because days next to each other aren't separate evidence."""
    d = np.asarray(diff, float)
    n = len(d)
    block = min(block, max(1, n // 2))
    r = np.random.default_rng(seed)
    k = int(np.ceil(n / block))
    start = r.integers(0, n - block + 1, (times, k))
    means = np.array([np.concatenate([d[s:s + block] for s in row])[:n].mean() for row in start])
    return float(np.quantile(means, .05)), float(np.quantile(means, .95))


def challenger_wins(grades, since, cfg):
    """It takes over only with a better average on 126 new days and a range that stays above zero."""
    g = [x for x in _live(grades, cfg["decisions"]["main_horizon"]) if x["day"] >= since and x["challenger"] is not None and np.isfinite(x["challenger"])]
    d = [x["challenger"] - x["ic"] for x in g]
    if len(d) < cfg["learning"]["challenger_days"]:
        return dict(ready=False, days=len(d), wins=False, average=float(np.mean(d)) if d else None)
    lo, hi = bootstrap(d)
    return dict(ready=True, days=len(d), wins=bool(np.mean(d) > 0 and lo > 0), average=float(np.mean(d)), low=lo, high=hi)


def train_trees(rows, results):
    """Gradient-boosted trees on every clue. rows: [(z matrix, ok)], results: [(target, ok)], finished days only."""
    from scipy.stats import norm, rankdata
    from sklearn.ensemble import HistGradientBoostingRegressor
    X, Y = [], []
    for (z, ok), y in zip(rows, results):
        i = np.where(ok & np.isfinite(y))[0]
        if len(i) >= 30:
            X.append(np.nan_to_num(z[i]))
            Y.append(norm.ppf((rankdata(y[i]) - .5) / len(i)))
    if not X:
        return None
    X, Y = np.concatenate(X), np.concatenate(Y)
    return HistGradientBoostingRegressor(max_iter=150, learning_rate=.03, max_leaf_nodes=12, min_samples_leaf=min(800, max(20, len(X) // 50)),
                                         l2_regularization=50, max_features=.5, random_state=0).fit(X, Y)


# ---- mistakes ----------------------------------------------------------------------------------------------
TAGS = {"whole": "Whole market or sector fell", "news": "News shock", "priced": "Already priced in", "misread": "Misread", "early": "Too early", "luck": "Normal bad luck",
        "other": "None of the usual reasons"}


def tag_trade(t):
    """The first rule that fits a losing trade. t holds plain numbers worked out by review.py."""
    if t["loss"] >= 0:
        return None
    if t["shared"] / t["loss"] > .60:
        return "whole"
    if t.get("news_shock"):
        return "news"
    if t["run_up"] > 1.5:
        return "priced"
    if t.get("changed_mind"):
        return "misread"
    if t.get("after_3m") is not None and t.get("after_12m") is not None and t["after_3m"] < 0 < t["after_12m"]:
        return "early"
    return "luck" if abs(t["loss"]) <= t["wiggle"] else "other"
