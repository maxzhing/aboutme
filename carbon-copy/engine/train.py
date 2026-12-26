"""`carbon train`: the final training on all past prices. It runs after the exams, because a period that was trained on can never be a fair test again.

Votes move by the same formula as live, with past days at half weight. Early years count less, because more failed companies are missing from them.
Clues that old prices can't test keep the votes they had."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy.stats import norm, rankdata

from . import answers, backtest, cal, challenger, config, core, history, learn, pastfacts, research
from .score import score_all

H = 63
RIDGE = 2e4                              # the starter kit's setting
PARTS = [("old", "2001-01-02", "2007-06-30"), ("old", "2007-07-01", "2014-02-28"), ("old", "2014-03-01", "2020-11-10"), ("new", "2020-11-11", "2026-11-20")]


def weight(year):
    """(share of the index with prices − 0.6) / 0.4"""
    return max(0.0, (backtest.COVER[int(year)] - .6) / .4)


def part(args):
    """One stretch of history: the sums for the regression, the weekly scores of each price analyst, and the odds."""
    which, first, last, filed = args
    m, cfg, brain = history.load(which), config.load(), config.kit()
    only = backtest.PRICE_ONLY
    if filed:
        m.book, only = pastfacts.book(m)[0], backtest.WITH_FILINGS
    names = list(brain["challenger"]["weights"])
    G, b, n = np.zeros((len(names),) * 2), np.zeros(len(names)), 0
    ics, odds = [], []
    days = [str(d) for d in m.days]
    a, z = np.searchsorted(days, first), np.searchsorted(days, last, "right")
    for t in range(max(a, 273), z):
        if t + 1 < len(days) and cal.as_date(days[t + 1]).isocalendar()[1] == cal.as_date(days[t]).isocalendar()[1]:
            continue                                              # the last trading day of each week
        v = m.as_of(t)
        ok = v.eligible(cfg)
        sc = score_all(v, cfg, brain["votes"], ok, only)
        w = weight(days[t][:4])
        for h in (21, 63, 252):
            y = answers.forward(m, t, h)
            if y is None or not w:
                continue
            r = y / (sc.vol * np.sqrt(h / 252))
            q = ok & np.isfinite(r)
            if q.sum() < 30:
                continue
            odds.append((h, w, float((r[q] > .5).mean()), float((r[q] < -.5).mean())))
            if h == H:
                ics.append((w, {k: answers.ic(x, r, ok) for k, x in sc.by.items() if k in backtest.PRICE_ONLY or days[t] >= "2010-07-01"}))
                c = challenger.clues(v, ok, sc.z)
                X = np.nan_to_num(np.stack([c[k][q] for k in names], 1))
                Y = norm.ppf((rankdata(r[q]) - .5) / q.sum())
                G += w * X.T @ X
                b += w * X.T @ Y
                n += int(q.sum())
    return G, b, n, ics, odds


def fit(brain, cfg, filed=False, jobs=4):
    with ProcessPoolExecutor(jobs) as pool:
        got = list(pool.map(part, [(*p, filed) for p in PARTS]))
    G, b, n = sum(g[0] for g in got), sum(g[1] for g in got), sum(g[2] for g in got)
    names = list(brain["challenger"]["weights"])
    coef = np.linalg.solve(G + RIDGE * np.eye(len(G)), b)
    ics, odds = [x for g in got for x in g[3]], [x for g in got for x in g[4]]
    w = np.array([x[0] for x in ics])
    votes, seen, t, half = {k: float(x) for k, x in brain["votes"].items()}, {}, cfg["trust"], cfg["learning"]["past_weight"]
    share = {}
    for a, x in votes.items():
        prior = cfg["learning"]["vote_prior"] * x / 100
        share[a] = prior
        if a in backtest.PRICE_ONLY or filed and a in backtest.WITH_FILINGS:
            y = np.array([q[1].get(a, np.nan) for q in ics])
            k = np.isfinite(y)
            mean = float(np.average(y[k], weights=w[k]))
            sd = float(np.sqrt(np.average((y[k] - mean) ** 2, weights=w[k])))
            days = float(w[k].sum()) * 5
            seen[a] = dict(ic=round(mean, 4), swing=round(sd, 3), weeks=int(k.sum()), t=round(mean / sd * np.sqrt(days / H), 1))
            share[a] = max(0.0, core.trust_of(mean, sd, days * half, H, prior, t["prior_sd"], t["ic_sd_floor"])[0])
    total = sum(share.values())
    new = learn.share_out({a: 100 * x / total for a, x in share.items()}, votes, 100, cfg["learning"]["max_vote"])
    rate = lambda h, k: round(float(np.average([o[k] for o in odds if o[0] == h], weights=[o[1] for o in odds if o[0] == h])), 4)
    normal = {str(h): dict(buy=rate(h, 2), hold=round(1 - rate(h, 2) - rate(h, 3), 4), sell=rate(h, 3)) for h in (21, 63, 252)}
    return dict(votes={k: round(x, 3) for k, x in new.items()}, seen=seen, normal=normal, weights={k: round(float(x), 5) for k, x in zip(names, coef)}, snapshots=n)


def main(path=None):
    from .store import Store
    history.prepare()
    done = [e for e in backtest.exams() if "result" in e]
    if len({tuple(e["period"]) for e in done}) < len(backtest.ERAS):
        print("The exams come first, because nothing trained on these years can be tested on them. Running carbon backtest.")
        backtest.main()
        done = [e for e in backtest.exams() if "result" in e]
    cfg, brain = config.load(), config.kit()
    filed = pastfacts.here([history.load("old"), history.load("new")])
    r = fit(brain, cfg, filed)
    keep = ("ai", "fund", "random", "beats", "drop", "fund_drop", "behind", "ic", "dead_shown")
    odds = json.loads((config.ROOT / "engine" / "starter_brain.json").read_text())["odds_by_time"]       # from lab_odds.py. The starter kit's own odds come from its wrong list of S&P 500 companies
    ideas, began = research.tried(Store()), {e["key"]: e["at"] for e in backtest.exams() if "at" in e}
    new = dict(brain, made_from=f"carbon train on {cal.now().date()}: {r['snapshots']:,} weekly snapshots of S&P 500 companies as they were in the index on each day, 2001 to November 2026, on top of the starter kit's votes from 63 years of stock groups",
               votes=r["votes"], votes_start=brain["votes"], votes_note=("Every analyst that old data can test" if filed else "Trend, stability and candles") + " moved by its own past scores, with past days at half weight. For the others, only their share changed.",
               price_analysts=r["seen"], normal_odds=brain["normal_odds"], normal_odds_measured=r["normal"],
               challenger=dict(brain["challenger"], weights=r["weights"], trained_on=r["snapshots"]), odds_by_time=odds,
               exams=dict(recipes_tried=research.BEFORE + len({e["key"] for e in done}) + ideas, results=[dict(name=e["name"], sealed=e["sealed"], right_list=began[e["key"]] >= backtest.RIGHT_LIST, **{m: {k: e["result"][m][k] for k in keep} for m in ("long", "short")}) for e in done]))
    out = path or config.data_dir("models", "starter_brain.json")
    out.write_text(json.dumps(new, indent=1))
    print(f"PAST-DATA TRAINING on {r['snapshots']:,} weekly snapshots.")
    for a, x in r["seen"].items():
        print(f"  {a:<10} average score {x['ic']:+.4f}, swing {x['swing']:.2f}, t {x['t']:+.1f} over {x['weeks']} weeks")
    print("  votes      " + ", ".join(f"{a} {brain['votes'][a]} to {x:.1f}" for a, x in r["votes"].items()))
    print("  normal odds " + ", ".join(f"{h} days {100 * x['buy']:.1f}/{100 * x['hold']:.1f}/{100 * x['sell']:.1f}" for h, x in r["normal"].items()))
    print(f"  recipes tried so far: {new['exams']['recipes_tried']:,}\n  saved in {out}")
    return new
