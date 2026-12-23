"""`carbon research`: tries new ideas on 60 years of US stock groups that still include the companies that died, and writes down every one.

An idea passes only with a t of 4 or more, and the bar rises with the number of ideas ever tried. It also needs a written reason, and it must not
be a copy of an idea that already passed. After that it only predicts in the shadows. It gets votes when it has helped on 126 new days."""
import hashlib
import json
from functools import lru_cache

import numpy as np
from scipy.stats import norm

from . import history

BEFORE = 25500                      # versions tried on this history before this program: the starter kit's 22,000 and the lab's 3,500
# clue: (name in the starter kit, how it is measured on live stocks, why it should work)
CLUES = {
    "profit": ("Quality: most profitable", ("quality", "profit"), "very profitable companies are often priced as if their profits will fade faster than they do"),
    "cash": ("Quality: cash-backed profit", ("quality", "accruals"), "profit that arrives as cash is harder to fake than profit on paper"),
    "careful": ("Quality: careful growth", None, "companies that grow too fast often waste the money"),
    "cheap": ("Value: cheapest", ("value", None), "people overpay for exciting stories and underpay for dull ones"),
    "winners": ("Trend: 12-month winners", ("trend", "year"), "good news sinks in slowly, so winners keep going for a while"),
    "buybacks": ("Owners: buying back shares", ("owners", "shares"), "companies buy their own shares when they think the price is too low"),
    "calm": ("Stability: calm stocks", ("stability", "swings"), "many people overpay for wild stocks because they look like lottery tickets"),
    "steady": ("Stability: low market swing", ("stability", "beta"), "funds that can't borrow overpay for stocks that swing with the market"),
}
SIZES = {"all": ((2, 3, 4), "medium and large companies"), "large": ((4,), "the largest companies"), "medium": ((2, 3), "medium companies")}
GATES = {"always": "", "calm12": "only while the market is higher than 12 months ago, because trends break after a fall", "calm24": "only while the market is higher than 24 months ago, because beaten-down stocks bounce the most after a crash"}


def space():
    """Every idea it can come up with, in a fixed order."""
    from itertools import combinations
    out = [dict(kind="clues", clues=list(c), size=s, gate=g) for n in (1, 2, 3) for c in combinations(CLUES, n) for s in SIZES for g in GATES]
    out += [dict(kind="industries", top=k, back=b, skip=s, gate=g) for k in (3, 5, 8, 12) for b in (1, 3, 6, 9, 12) for s in (0, 1) for g in GATES if b > s]
    out += [dict(kind="season", top=k, back=b, skip=0, gate=g) for k in (3, 5, 8) for b in (5, 10, 20) for g in GATES]
    return out


def name(i):
    return "idea:" + hashlib.sha256(json.dumps(i, sort_keys=True).encode()).hexdigest()[:8]


def words(i):
    if i["kind"] == "clues":
        a = " and ".join(CLUES[c][0].split(": ")[1] for c in i["clues"]) + f", {SIZES[i['size']][1]}"
        why = "; ".join(CLUES[c][2] for c in i["clues"])
    elif i["kind"] == "industries":
        a, why = f"The {i['top']} hottest of 49 industries over {i['back']} months" + (", without the last one" if i["skip"] else ""), "news spreads slowly between companies in one industry"
    else:
        a, why = f"The {i['top']} industries that did best in the same month of the last {i['back']} years", "some industries have busy and slow months every year"
    return a + (f", {GATES[i['gate']].split(', because')[0]}" if GATES[i["gate"]] else ""), why[0].upper() + why[1:] + (f". {GATES[i['gate']][0].upper()}{GATES[i['gate']][1:]}" if GATES[i["gate"]] else "")


# ---- the past -----------------------------------------------------------------------------------------------
@lru_cache
def past():
    """Monthly returns of every group, as fractions: months, market, clue groups, their random pickers, industries."""
    history.starter()
    import cleandata as cd
    M = cd.market()
    days = np.array(sorted(q for q in M if q >= 196307))
    at = {d: k for k, d in enumerate(days)}

    def line(d, v):
        x = np.full((len(days),) + v.shape[1:], np.nan)
        for q, r in zip(d, v):
            if q in at:
                x[at[q]] = r / 100
        return x
    groups, cost = {}, {}
    for c, (label, _, _) in CLUES.items():
        f, copy, best, price, _ = cd.CLUES[label]
        d, v = cd.table(f, copy)
        k = v.shape[1] // 5
        groups[c] = {s: (np.nanmean(line(d, v[:, [r * k + best for r in rows]]), 1), np.nanmean(line(d, v[:, [r * k + j for r in rows for j in range(k)]]), 1)) for s, (rows, _) in SIZES.items()}
        cost[c] = price / 12
    ind = line(*cd.table("49_Industry_Portfolios", cd.A))
    return dict(days=days, market=np.array([M[d] for d in days]) / 100, groups=groups, cost=cost, industries=ind)


def pick_top(R, score, k):
    """Each month hold the k groups with the best score. 0.10% for every change."""
    out, w = np.full(len(R), np.nan), np.zeros(R.shape[1])
    for t in range(len(R)):
        s = np.where(np.isfinite(score[t]) & np.isfinite(R[t]), score[t], -np.inf)
        if np.isfinite(s).sum() < 20:
            continue
        new = np.zeros(len(w))
        new[np.argsort(-s, kind="stable")[:k]] = 1 / k
        out[t] = new @ np.nan_to_num(R[t]) - .001 * np.abs(new - w).sum()
        w = new * (1 + np.nan_to_num(R[t]))
        w /= w.sum()
    return out


def before(x, n, skip=0):
    """Total return over the n months before each month, leaving out the last `skip`. Nothing from the month itself."""
    c = np.vstack([np.zeros((1,) + x.shape[1:]), np.cumsum(np.log1p(x), 0)])
    out = np.full(x.shape, np.nan)
    for t in range(n, len(x)):
        out[t] = c[t - skip] - c[t - n]
    return out


def returns(i, p):
    """(monthly returns of the idea after costs, of a random picker from the same stocks)."""
    M, R = p["market"], p["industries"]
    if i["kind"] == "clues":
        x = np.mean([p["groups"][c][i["size"]][0] - p["cost"][c] for c in i["clues"]], 0)
        a = np.mean([p["groups"][c][i["size"]][1] for c in i["clues"]], 0)
    else:
        if i["kind"] == "industries":
            score = before(R, i["back"], i["skip"])
        else:
            score = np.full(R.shape, np.nan)
            for t in range(12 * i["back"], len(R)):
                score[t] = np.mean([R[t - 12 * y] for y in range(1, i["back"] + 1)], 0)
        x, a = pick_top(R, score, i["top"]), np.nanmean(R, 1)
    if i["gate"] != "always":
        on = before(np.nan_to_num(M[:, None]), 24 if i["gate"] == "calm24" else 12)[:, 0] > 0
        swap = np.r_[0, on[1:] != on[:-1]] * .002
        x, a = np.where(on, x, M) - swap, np.where(on, a, M)
    return x, a


def t_of(x):
    x = x[np.isfinite(x)]
    return float(x.mean() / x.std(ddof=1) * np.sqrt(len(x))) if len(x) > 60 and x.std() > 0 else 0.0


def bar(tried, least):
    """High enough that luck alone gets one idea through in 20 searches of this size."""
    return round(max(least, float(norm.ppf(1 - .05 / max(1, tried)))), 2)


def judge(i, tried, cfg, others=()):
    """One idea, one look."""
    p = past()
    x, a = returns(i, p)
    use = np.isfinite(x) & np.isfinite(p["market"])
    lead, new = (x - p["market"])[use], p["days"][use] >= 201301
    t, against = t_of(lead), t_of((x - a)[use])
    late = 12 * float(lead[new].mean())
    need = bar(tried, cfg["learning"]["research_t"])
    copy = any(np.corrcoef(lead, (y - p["market"])[use])[0, 1] > .9 for y in others if np.isfinite(y[use]).all())
    status = "failed" if min(t, against) < need or late <= 0 else "copy" if copy else "shadow"
    return dict(t=round(min(t, against), 2), bar=need, status=status, detail=dict(idea=i, t_market=round(t, 2), t_random=round(against, 2), lead_a_year=round(12 * float(lead.mean()), 4), since_2013=round(late, 4), months=int(use.sum())))


def tried(store):
    return store.rows("SELECT COUNT(*) FROM research WHERE status!='skeptic'")[0][0]


def search(store, cfg, now, n=12):
    """Try the next n ideas. Every idea is tried once, ever, and every result is kept. Returns the new rows."""
    done = {r[0] for r in store.rows("SELECT idea FROM research WHERE status!='skeptic'")}
    todo = space()
    order = np.random.default_rng(20261223).permutation(len(todo))
    others = [returns(json.loads(r[0])["idea"], past())[0] for r in store.rows("SELECT detail FROM research WHERE status IN ('shadow','votes')")]
    out = []
    for k in order:
        i = todo[k]
        if name(i) in done:
            continue
        if len(out) == n:
            break
        r = judge(i, BEFORE + len(done) + len(out) + 1, cfg, others)
        if r["status"] == "shadow":
            others.append(returns(i, past())[0])
        out.append(dict(at=now.isoformat(timespec="seconds"), idea=name(i), reason=words(i)[1], t=r["t"], bar=r["bar"], status=r["status"], detail=json.dumps(dict(r["detail"], words=words(i)[0]))))
    store.put("research", out)
    store.commit()
    return out


# ---- live -----------------------------------------------------------------------------------------------------
def live(i, v, sc):
    """The same idea for single stocks, as a score with mean 0 and spread 1. None if it can't be measured, or if its gate is closed."""
    from .score import standard, zrank
    f, n = v.f, len(v.f)
    if i["gate"] in ("calm12", "calm24"):
        back = 252 if i["gate"] == "calm12" else 504
        if n <= back or v.spy[-1] < v.spy[-1 - back]:
            return None
    if i["kind"] == "clues":
        parts = []
        for c in i["clues"]:
            if CLUES[c][1] is None:
                return None
            a, sig = CLUES[c][1]
            parts.append(sc.by[a] if sig is None else sc.z[a][sig])
        x = np.mean(parts, 0)
    else:
        if i["kind"] == "season" or n <= 21 * i["back"]:
            return None                                             # it would need more years of prices than the live store keeps
        with np.errstate(all="ignore"):
            r = f[-1 - 21 * i["skip"]] / f[-1 - 21 * i["back"]] - 1
        x = np.full(v.n, np.nan)
        for q in np.unique(v.industry[sc.ok]):
            g = sc.ok & (v.industry == q) & np.isfinite(r)
            if q >= 0 and g.sum() >= 3:
                x[g] = r[g].mean()
        x = zrank(x, sc.ok, np.full(v.n, -1))
    return np.clip(standard(np.where(sc.ok, x, np.nan)), -3, 3)


def watched(store):
    """{idea: (what it is, 'shadow' or 'votes')}."""
    return {r["idea"]: (json.loads(r["detail"])["idea"], r["status"]) for r in store.dicts("SELECT * FROM research WHERE status IN ('shadow','votes') ORDER BY id")}


def votes(store, grades, now, cfg):
    """Once a month: give votes to ideas that helped on 126 new days, and move them slowly after that. Returns {idea: votes} and what changed."""
    from .learn import _live, bootstrap
    out, news = dict(now), []
    live_days = _live(grades, cfg["decisions"]["main_horizon"])
    for q, (i, status) in watched(store).items():
        lift = [x for x in (json.loads(g["by_analyst"]).get("lift:" + q) for g in live_days) if x is not None and np.isfinite(x)]
        if len(lift) < cfg["learning"]["challenger_days"]:
            continue
        helps = float(np.mean(lift)) > 0 and bootstrap(lift)[0] > 0
        step = cfg["learning"]["max_vote_move"]
        if status == "shadow" and helps:
            store.db.execute("UPDATE research SET status='votes' WHERE idea=? AND status='shadow'", (q,))
            out[q] = step
            news.append(f"An idea that the machine found helped on {len(lift)} new days, so it gets its first {step} votes: {words(i)[0]}.")
        elif status == "votes":
            out[q] = min(cfg["learning"]["max_vote"], max(0, out.get(q, 0) + (step if helps else -step)))
        elif status == "shadow" and len(lift) >= 504:
            store.db.execute("UPDATE research SET status='retired' WHERE idea=? AND status='shadow'", (q,))
    return {q: x for q, x in out.items() if x > 0}, news


def main(store, cfg, now, n=12):
    history.prepare()
    rows = search(store, cfg, now, n)
    print(f"PAST-DATA TEST. {len(rows)} new ideas on US stock groups from July 1963 on, failed companies included.")
    for r in rows:
        d = json.loads(r["detail"])
        print(f"  {r['status']:<7} t {r['t']:+5.2f} (needs {r['bar']:.2f})  {100 * d['lead_a_year']:+5.1f} points a year, {100 * d['since_2013']:+5.1f} since 2013  {d['words']}")
    n = tried(store)
    print(f"Tried here so far: {n} of {len(space())}, after more than {BEFORE:,} in the starter kit and the lab. Passed on to shadow tests: {len(watched(store))}.")
    print("Every idea here has seen all the past there is, so only new days can prove one.")
