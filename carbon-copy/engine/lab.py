"""The lab: a big, honest search for a better way to ride winners. `python -m engine.lab`

THE PLAN, written down and committed before the first result was seen (December 23, 2026).

1. 3,456 recipes: every mix of the choices in GRID below. They run on S&P 500 members as they were on each date, once a month, with the same
   costs as the live engine. Each one is run from 4 start days in the month (0, 5, 10 and 15 trading days after it ends), so one lucky day can't win.
2. Recipes are ranked on the PRACTICE years only, 2001 to 2012, by how steadily they beat a random picker from the same stock list (a t-value).
   The random picker matters because companies that died are missing from old prices, which makes every recipe look good against the fund.
3. Three things then get one look at the LATER years, 2013 to November 2020 and 2021 to November 2026:
      A. the one best recipe       B. the 50 best in equal parts       C. today's Rider, for comparison
4. A change goes into the app only if, in BOTH later periods, it ends ahead of today's Rider and of the fund on at least 3 of 4 start days.
5. Luck check: the same search on shuffled stocks, where no recipe can have any skill. It shows how good "the best of 3,456" looks by luck alone.

These later years have been looked at before with other recipes, so a pass here is still only a past-data test. The live record is the real exam."""
import itertools
import json
import sys
import time

import numba as nb
import numpy as np

from . import config, history

GRID = dict(
    signal=("year skipping a month", "full year", "half year skipping a month", "3, 6 and 12 months", "year against its own wiggle", "year without the market's part",
            "close to its 1-year high", "smooth climb", "year plus hot industry"),
    pick=("strongest", "biggest of the strongest 10%", "half hot industries"),
    n=(5, 10, 15, 20), weight=("equal", "calmer gets more"), keep=("no", "while in the top 25%"), cap=("no", "40% in a sector"),
    wait=("never", "below 24 months ago", "below 12 months ago", "below its 10-month average"))
RECIPES = list(itertools.product(*(range(len(x)) for x in GRID.values())))
TODAY = (0, 2, 1, 0, 0, 0, 1)                     # today's Rider: 5 industries plus 5 of the strongest 10%, waits after a 24-month fall
LATE = (0, 5, 10, 15)
ERAS = (("2001 to 2012", "old", "2001-01-01", "2012-12-31"), ("2013 to Nov 2020", "old", "2012-12-28", "2020-11-05"), ("2021 to Nov 2026", "new", "2020-12-28", "2026-11-19"))
SIDE = 0.001


def words(r):
    return ", ".join(f"{k}: {GRID[k][i]}" for k, i in zip(GRID, r))


def prepare(m, late, first, last):
    """Everything a recipe may look at on each decision day, and what each stock did until the next one."""
    k = np.array([str(d)[:7] for d in m.days])
    e = np.where(k[1:] != k[:-1])[0] + late
    T = len(m.days)
    e = e[(e >= 273) & (e + 1 < T)]
    d = np.array([str(m.days[t]) for t in e])
    e = e[(d >= first) & (d <= last)]
    M, N = len(e) - 1, len(m.syms)
    mid = np.where(np.isfinite(m.avg), m.avg, m.f)
    live, f, spy = m.live, m.f, m.spy
    ns = len(GRID["signal"])
    sig, size, vol = np.full((ns, M, N), np.nan), np.zeros((M, N)), np.full((M, N), np.nan)
    hot = np.full((M, 12), -1)
    ret, fund, gate = np.zeros((M, N)), np.zeros(M), np.zeros((4, M), bool)

    def rank(x, ok):
        out = np.full(N, np.nan)
        q = np.where(ok & np.isfinite(x))[0]
        out[q[np.argsort(x[q], kind="stable")]] = np.arange(len(q)) / max(1, len(q) - 1)
        return out
    with np.errstate(all="ignore"):
        for g in range(M):
            t, u = e[g], e[g + 1]
            now, then = np.nanmean(m.dv[t - 62:t + 1], 0), np.nanmean(m.dv[t - 314:t - 251], 0) if t >= 314 else np.full(N, np.nan)
            ok = m.member[t] & live[t] & live[t - 252] & np.isfinite(now)
            r = f[t - 251:t + 1] / f[t - 252:t] - 1
            s = spy[t - 251:t + 1] / spy[t - 252:t] - 1
            b = ((s - s.mean())[:, None] * (r - r.mean(0))).sum(0) / ((s - s.mean()) ** 2).sum()
            rest = r - b * s[:, None]
            y, y1 = f[t] / f[t - 252] - 1, f[t - 21] / f[t - 252] - 1
            v = r[-126:].std(0) * np.sqrt(252)
            heat = np.full(N, np.nan)
            h = {}
            for i in range(len(m.industries)):
                q = np.where(ok & (m.industry == i) & np.isfinite(then))[0]
                if len(q) >= 3 and then[q].sum() > 0:
                    h[i] = np.average(y[q], weights=then[q])
                    heat[ok & (m.industry == i)] = h[i]
            path = r[:-21]
            x = [y1, y, f[t - 21] / f[t - 126] - 1, rank(f[t] / f[t - 63], ok) + rank(f[t] / f[t - 126], ok) + rank(y, ok), y1 / v,
                 rest[:-21].sum(0) / (rest[:-21].std(0) * np.sqrt(231)), f[t] / f[t - 252:t + 1].max(0),
                 np.sign(y1) * ((path > 0).mean(0) - (path < 0).mean(0)) + rank(y1, ok), rank(y1, ok) + rank(np.where(np.isfinite(heat), heat, np.nanmedian(heat[ok])), ok)]
            for j, a in enumerate(x):
                sig[j, g] = np.where(ok & np.isfinite(a), a, np.nan)
            size[g], vol[g] = np.where(ok, now, 0), np.clip(v, .1, 1.5)
            for j, i in enumerate(sorted(h, key=h.get, reverse=True)[:12]):
                q = np.where(ok & (m.industry == i))[0]
                hot[g, j] = q[np.argmax(now[q])]
            ret[g] = np.nan_to_num(mid[u + 1] / mid[t + 1] - 1)
            fund[g] = m.spy_avg[u + 1] / m.spy_avg[t + 1] - 1
            gate[1, g], gate[2, g] = spy[t] < spy[max(0, t - 504)], spy[t] < spy[t - 252]
            gate[3, g] = spy[t] < spy[t - 209:t + 1].mean()
    return dict(sig=sig, size=size, vol=vol, hot=hot, ret=ret, fund=fund, gate=gate, sector=np.asarray(m.sector), days=[str(m.days[t]) for t in e])


@nb.njit(cache=True)
def one(sig, order, count, size, vol, hot, ret, fund, wait, sector, pick, n, calm, keep, cap):
    """One recipe over all months. Returns its monthly result after costs."""
    M, N = ret.shape
    out, w, fw = np.zeros(M), np.zeros(N), 0.0
    most = max(1, int(np.ceil(.4 * n)))
    for g in range(M):
        new, chosen, used = np.zeros(N), np.zeros(N, nb.boolean), np.zeros(64, nb.int64)
        k = 0
        if not wait[g]:
            c = count[g]
            place = np.full(N, 9.0)
            for j in range(c):
                place[order[g, j]] = j / max(1, c - 1)

            def fits(i):
                return not chosen[i] and (cap == 0 or sector[i] < 0 or used[sector[i]] < most)
            if pick == 2:
                for j in range(hot.shape[1]):
                    i = hot[g, j]
                    if i >= 0 and k < n // 2 + n % 2 and fits(i):
                        chosen[i] = True; used[sector[i]] += 1; k += 1
            if keep:
                for j in range(c):
                    i = order[g, j]
                    if k < n and w[i] > 0 and place[i] <= .25 and fits(i):
                        chosen[i] = True; used[sector[i]] += 1; k += 1
            if pick == 0:
                for j in range(c):
                    i = order[g, j]
                    if k < n and fits(i):
                        chosen[i] = True; used[sector[i]] += 1; k += 1
            else:
                top = max(n, int(np.ceil(.1 * c)))
                line = order[g, :min(top, c)]
                for i in line[np.argsort(-size[g][line], kind="mergesort")]:
                    if k < n and fits(i):
                        chosen[i] = True; used[sector[i]] += 1; k += 1
            tot = 0.0
            for i in range(N):
                if chosen[i]:
                    new[i] = 1 / vol[g, i] if calm else 1.0
                    tot += new[i]
            for i in range(N):
                new[i] = new[i] / tot if tot > 0 else 0.0
        nf = 0.0 if k else 1.0
        turn, r = abs(nf - fw) if g else nf, nf * (1 + fund[g])
        for i in range(N):
            turn += abs(new[i] - w[i])
            w[i] = new[i] * (1 + ret[g, i])
            r += w[i]
        fw = nf * (1 + fund[g])
        out[g] = r - 1 - SIDE * turn
        for i in range(N):
            w[i] /= r
        fw /= r
    return out


@nb.njit(parallel=True, cache=True)
def every(R, ns, sig, order, count, size, vol, hot, ret, fund, gate, sector):
    out = np.zeros((len(R), len(fund)))
    for j in nb.prange(len(R)):
        a, p, n, c, k, s, g = R[j]
        out[j] = one(sig[a], order[a], count[a], size, vol, hot, ret, fund, gate[g], sector, p, ns[n], c, k, s)
    return out


def run(p, recipes, shuffle=None):
    """recipes x months. `shuffle` hands every stock another stock's future, so nothing can have skill."""
    ret = p["ret"]
    if shuffle is not None:
        ret = ret.copy()
        for g in range(len(ret)):
            q = np.where(p["size"][g] > 0)[0]
            ret[g, q] = ret[g, shuffle.permutation(q)]
    s = p["sig"]
    order = np.argsort(np.where(np.isfinite(s), -s, np.inf), axis=2, kind="stable")
    return every(np.array(recipes), np.array(GRID["n"]), s, order, np.isfinite(s).sum(2), p["size"], p["vol"], p["hot"], ret, p["fund"], p["gate"], p["sector"].astype(np.int64))


def pool(p):
    """What a random picker makes on average: every stock on the list in equal parts."""
    on = p["size"] > 0
    return np.where(on, p["ret"], 0).sum(1) / on.sum(1)


def t_of(x):
    return x.mean(-1) / x.std(-1, ddof=1) * np.sqrt(x.shape[-1])


def steady(results, base):
    """t of the monthly lead over the random picker, averaged over the 4 start days."""
    return np.mean([t_of(np.log1p(r) - np.log1p(b)) for r, b in zip(results, base)], 0)


def main():
    t0 = time.time()
    mk = {k: history.load(k) for k in ("old", "new")}
    P = {name: [prepare(mk[k], late, a, b) for late in LATE] for name, k, a, b in ERAS}
    print(f"PAST-DATA TEST. {len(RECIPES):,} recipes. Data ready after {time.time() - t0:.0f} s", flush=True)
    practice = P[ERAS[0][0]]
    res = [run(p, RECIPES) for p in practice]
    score = steady(res, [pool(p) for p in practice])
    best = np.argsort(-score, kind="stable")
    rng = np.random.default_rng(20261223)
    luck = [float(steady([run(p, RECIPES, rng) for p in practice], [pool(p) for p in practice]).max()) for _ in range(int(sys.argv[1]) if len(sys.argv) > 1 else 20)]
    here = RECIPES.index(TODAY)
    print(f"Practice years. Best t {score[best[0]]:.2f}; today's Rider {score[here]:.2f}, place {int(np.where(best == here)[0][0]) + 1}; best by luck alone: middle {np.median(luck):.2f}, highest {max(luck):.2f}")
    for j in best[:5]:
        print(f"   {score[j]:.2f}  {words(RECIPES[j])}")
    out = dict(recipes=len(RECIPES), practice=dict(best=round(float(score[best[0]]), 2), today=round(float(score[here]), 2), luck=[round(x, 2) for x in luck]), A=words(RECIPES[best[0]]), eras={})
    for name, *_ in ERAS:
        rows = {}
        later = [run(p, RECIPES) for p in P[name]]
        lines = {"A best": [r[best[0]] for r in later], "B 50 best": [r[best[:50]].mean(0) for r in later], "C today": [r[here] for r in later], "fund": [p["fund"] for p in P[name]], "random": [pool(p) for p in P[name]]}
        for k, x in lines.items():
            rows[k] = [round(float(20000 * np.prod(1 + a))) for a in x]
        s = steady(later, [pool(p) for p in P[name]])
        rows["does the practice ranking hold"] = round(float(np.corrcoef(np.argsort(np.argsort(score)), np.argsort(np.argsort(s)))[0, 1]), 2)
        fund = np.array(rows["fund"])[:, None]
        rows["part of all recipes ahead of the fund"] = round(float(np.mean([20000 * np.prod(1 + r, 1) > f for r, f in zip(later, fund)])), 2)
        out["eras"][name] = rows
        print(name)
        for k, x in rows.items():
            print(f"   {k:<40} {x}")
    ok = {k: all(sum(a > max(b, c) for a, b, c in zip(out["eras"][n][k], out["eras"][n]["C today"], out["eras"][n]["fund"])) >= 3 for n in (ERAS[1][0], ERAS[2][0])) for k in ("A best", "B 50 best")}
    out["passes"] = ok
    print("Allowed into the app:", ok, f"({time.time() - t0:.0f} s)")
    f = config.data_dir("lab.json")
    f.write_text(json.dumps(out, indent=1))


# ---- second question: how should long term split its money? ------------------------------------------------------
"""THE PLAN, written down and committed before the first result was seen (December 23, 2026). `python -m engine.lab mix`

The first search hinted that the analysts' half holds long term back. Old prices of single stocks can't settle that, because the dead companies
are missing, so this uses Kenneth French's groups of US stocks, which include them.
1. 56 recipes: the Rider's part of the money (0, 25, 40, 50, 60, 75 or 100%), waiting after a 24-month fall or never, and whether the Rider holds less
   when its own last 6 months were wilder than its usual (the rest goes to the fund). Also whether the other part goes to the analysts' tested
   clues (profit, cash profit, buybacks, cheap and calm, in equal parts) or simply to the fund.
2. Pick the best on July 1963 to December 2012 by t of the monthly lead over the market. One look at January 2013 on.
3. The split changes only if the pick beats today's split (50%, waits, never less, analysts) in lead a year in BOTH 2013 to 2019 and 2020 on,
   AND the real engine with the new split ends ahead of today's on real stocks in both later periods."""
CLUES = ("Quality: most profitable", "Quality: cash-backed profit", "Owners: buying back shares", "Value: cheapest", "Stability: calm stocks")


def mix():
    history.starter()
    import cleandata as cd
    import rider as groups
    d, mk, _, _ = groups.groups(quiet=True)
    _, ind = cd.table("49_Industry_Portfolios", cd.A)
    dw, win = cd.table("10_Portfolios_Prior_12_2", cd.A)
    top = dict(zip(dw, win[:, 9] / 100 - SIDE))
    ride = (groups.hottest(ind / 100, 5, 12, SIDE) + np.array([top.get(q, np.nan) for q in d])) / 2
    clue = [dict(zip(*cd.clue(n)[:2])) for n in CLUES]
    rest = np.mean([[c.get(q, np.nan) / 100 for q in d] for c in clue], 0)
    c = np.r_[0, np.cumsum(np.log1p(np.nan_to_num(mk)))]
    T = len(d)
    wait = np.array([t >= 24 and c[t] < c[t - 24] for t in range(T)])
    wild = np.array([np.nanstd(ride[t - 6:t]) if t >= 6 else np.nan for t in range(T)])
    usual = np.array([np.nanmedian(wild[:t + 1]) if t >= 60 else np.nan for t in range(T)])
    part = np.where(np.isfinite(usual), np.minimum(1, usual / wild), 1)
    R = []
    for share, waits, less, other in itertools.product((0, .25, .4, .5, .6, .75, 1.0), (True, False), (False, True), ("analysts", "fund")):
        r = ride * part + mk * (1 - part) - np.r_[0, np.abs(np.diff(part))] * 2 * SIDE if less else ride
        r = np.where(wait, mk, r) - np.r_[0, wait[1:] != wait[:-1]] * 2 * SIDE if waits else r
        R.append(((share, waits, less, other), share * r + (1 - share) * (rest if other == "analysts" else mk)))
    good = np.isfinite(rest) & np.isfinite(mk) & np.isfinite(ride)
    span = {"1963 to 2012": (d >= 196307) & (d <= 201212) & good, "2013 to 2019": (d >= 201301) & (d <= 201912) & good, "2020 on": (d >= 202001) & good, "2013 on": (d >= 201301) & good}

    def lead(x, o):
        a, b = np.log1p(x[o]), np.log1p(mk[o])
        y = o.sum() / 12
        return 100 * (np.exp(a.sum() / y) - np.exp(b.sum() / y)), float(t_of(a - b)) if np.abs(a - b).max() > 0 else 0.0
    print(f"PAST-DATA TEST. {len(R)} ways to split the money, failed companies included, to {d[good][-1]}. Points a year ahead of the market (t)")
    for k, x in sorted(R, key=lambda q: -lead(q[1], span["1963 to 2012"])[1]):
        print(f"  {str(k):<36}" + "".join(f"  {n} {lead(x, o)[0]:+5.1f} ({lead(x, o)[1]:+.1f})" for n, o in span.items()))


if __name__ == "__main__":
    mix() if "mix" in sys.argv else main()
