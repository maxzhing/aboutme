"""The lab: does it matter at what time of the day a stock is bought? `carbon times`

THE PLAN, written down and committed before the first result was seen (December 23, 2026).

1. 40 stocks drawn at random (seed 0) from the ones the AI scores, and the S&P 500 fund. Real prices for every 15 minutes, the 2 years that the free plan gives.
2. 121 recipes. 25 are a fixed time, every quarter of an hour from 9:45 AM to 3:45 PM. 96 wait for something: the first look at which the price is far enough
   below (or above) yesterday's close, today's opening price, the middle of today's range, or yesterday's close with the fund's own move taken out.
   Far enough is 0, 1/4, 1/2 or 1 of the stock's usual daily move. They look every 15, 30 or 60 minutes. If it never happens, they buy at 3:45 PM.
   A look only knows what had already happened, and pays the first price after it.
3. The score is how much cheaper the buy was than the stock's average price that day, less the same for the fund, because the money comes out of the fund.
   The stocks of one day count as one number, because they move together.
4. The best recipe is picked on the FIRST year only, by its t-value. It gets one look at the SECOND year.
5. It passes if its t is at least 3 in the first year, and in the second year it is at least 0.02% cheaper than the average with a t of at least 2.
6. Luck check: the same search with the days' signs flipped at random, 500 times. It shows how good "the best of 121" looks when there is nothing to find.
7. If nothing passes, the app makes no claim to know a better time. The AI then buys at the first look from 10:45 AM on at which the price isn't above its skip
   price: the first hour has the widest gaps between buying and selling prices, and waiting for longer than that has no proven use."""
import os
from datetime import datetime, timedelta, timezone

import numpy as np

from . import cal, config
from .daytime import first, moved

BARS = 26                                                              # 9:30 to 3:45, one every 15 minutes
REFS = ("yesterday's close", "today's open", "the middle of today's range", "the fund's move")
FIXED = [("at", k) for k in range(1, BARS)]
WAITS = [("wait", ref, side, x, every) for ref in range(4) for side in (-1, 1) for x in (0, .25, .5, 1.) for every in (1, 2, 4)]
RECIPES = FIXED + WAITS


def clock(k):
    t = datetime(2000, 1, 1, 9, 30) + timedelta(minutes=15 * k)
    return f"{t.hour % 12 or 12}:{t:%M} {t:%p}"


def words(r):
    if r[0] == "at":
        return f"always at {clock(r[1])}"
    return f"look every {15 * r[4]} minutes and buy once it is {'below' if r[2] < 0 else 'above'} {REFS[r[1]]} by {r[3]:g} of its usual daily move, or else at 3:45 PM"


def grid(rows):
    """One stock's bars as {day: 26 rows of open, high, low, close, volume, average}."""
    out = {}
    for r in rows:
        t = datetime.fromtimestamp(r["t"] / 1000, timezone.utc).astimezone(cal.ET)
        k = (t.hour * 60 + t.minute - 570) // 15
        if 0 <= k < BARS:
            out.setdefault(str(t.date()), np.full((BARS, 6), np.nan))[k] = [r["o"], r["h"], r["l"], r["c"], r["v"], r.get("vw") or r["c"]]
    return out


def load(source, syms, since, until, say=print):
    """Bars of every stock on the days the fund has whole. Shape: stock, day, bar, field."""
    got = {}
    for i, q in enumerate(["SPY", *syms]):
        try:
            got[q] = grid(source.pages(f"/v2/aggs/ticker/{q}/range/15/minute/{since}/{until}", {"adjusted": "true", "sort": "asc", "limit": 50000}))
        except Exception as e:
            if q == "SPY":
                raise
            say(f"{q}: {e}")
        if i % 5 == 0:
            say(f"{i} of {len(syms)} stocks loaded")
    days = sorted(d for d, x in got["SPY"].items() if np.isfinite(x[:, 3]).all())
    names = [q for q in got if len(got[q]) > .9 * len(days)]
    none = np.full((BARS, 6), np.nan)
    return names, days, np.stack([np.stack([got[q].get(d, none) for d in days]) for q in names])


def facts(x):
    """What a look at each quarter of an hour could know, and the day's real average price."""
    o, h, l, c, v, w = (x[..., i] for i in range(6))
    S, D, B = o.shape
    now = o.copy()                                                     # the first price after the look. If nothing traded, the last one before it
    for k in range(1, B):
        now[..., k] = np.where(np.isfinite(o[..., k]), o[..., k], np.where(np.isfinite(c[..., k - 1]), c[..., k - 1], now[..., k - 1]))
    with np.errstate(all="ignore"):
        hi, lo = np.fmax.accumulate(h, -1), np.fmin.accumulate(l, -1)
        hi, lo = np.fmax(np.concatenate([o[..., :1], hi[..., :-1]], -1), now), np.fmin(np.concatenate([o[..., :1], lo[..., :-1]], -1), now)
        avg = np.nansum(w * v, -1) / np.nansum(np.where(np.isfinite(w), v, np.nan), -1)
        last = np.fmax.reduce(np.where(np.arange(B) == np.where(np.isfinite(c), np.arange(B), -1).max(-1, keepdims=True), c, np.nan), -1)
        prev = np.full((S, D), np.nan)
        prev[:, 1:] = last[:, :-1]
        r = last / prev - 1
        usual = np.full((S, D), np.nan)
        for d in range(64, D):
            usual[:, d] = np.minimum(np.nanstd(r[:, d - 63:d], 1), .04)      # the 63 days before, as in the skip price
    return dict(now=now, open=o[..., 0], hi=hi, lo=lo, prev=prev, usual=usual, avg=avg)


def scores(f, recipes=RECIPES):
    """How much cheaper than the average each recipe bought, one number a day. Row 0 of every array is the fund."""
    ok = np.isfinite(f["usual"][1:]) & (f["usual"][1:] > 0) & np.isfinite(f["now"][1:, :, 1:]).all(-1) & np.isfinite(f["avg"][1:]) & np.isfinite(f["prev"][1:])
    spy = {k: x[:1] for k, x in f.items()}
    me = {k: x[1:] for k, x in f.items()}
    fund = spy["now"] / spy["prev"][..., None] - 1
    how = [moved(ref, me["now"], me["prev"][..., None], me["open"][..., None], me["hi"], me["lo"], fund) / me["usual"][..., None] for ref in range(4)]
    edge = (me["avg"][..., None] / me["now"]) / (spy["avg"][..., None] / spy["now"]) - 1
    out = []
    for r in recipes:
        if r[0] == "at":
            k = np.full(ok.shape, r[1])
        else:
            looks = np.arange(1, BARS, r[4])                          # 9:45, and then every 15, 30 or 60 minutes. All three end at 3:45
            k = looks[first(how[r[1]][..., looks], r[2], r[3])]
        e = np.where(ok, np.take_along_axis(edge, k[..., None], -1)[..., 0], np.nan)
        with np.errstate(all="ignore"):
            out.append(np.nanmean(np.where(ok.sum(0) >= 10, e, np.nan), 0))
    return np.array(out)


def t_of(x):
    x = x[..., np.isfinite(x).all(tuple(range(x.ndim - 1)))] if x.ndim > 1 else x[np.isfinite(x)]
    return x.mean(-1) / (x.std(-1, ddof=1) / np.sqrt(x.shape[-1]))


def judge(E, recipes=RECIPES, tries=500):
    """Pick on the first half, look once at the second. E: recipe, day."""
    E = E[:, np.isfinite(E).all(0)]
    n = E.shape[1] // 2
    a, b = E[:, :n], E[:, n:]
    ta = t_of(a)
    best = int(np.argmax(ta))
    rng = np.random.default_rng(0)
    luck = np.array([t_of(a * rng.choice([-1., 1.], n)).max() for _ in range(tries)])
    out = dict(recipe=recipes[best], first=(float(a[best].mean()), float(ta[best])), second=(float(b[best].mean()), float(t_of(b[best]))), luck=float(np.quantile(luck, .95)), days=(n, E.shape[1] - n))
    out["passed"] = out["first"][1] >= 3 and out["second"][0] >= .0002 and out["second"][1] >= 2
    return out


def data(store, cfg, now, say=print):
    """The prices, loaded once and kept next to the memory."""
    from . import cloud, learn
    from .sources import Massive
    path = config.data_dir("cache") / "times.npz"
    on_github = "GITHUB_REPOSITORY" in os.environ
    if on_github and not path.exists():
        cloud.gh("release", "download", cloud.TAG, "--repo", cloud.repo(), "--pattern", path.name, "--dir", str(path.parent))
    if not path.exists():
        blob = store.rows("SELECT blob FROM predictions ORDER BY day DESC LIMIT 1")
        pool = sorted(q for q in learn.unpack(blob[0][0])["syms"] if q != "SPY")
        syms = sorted(np.random.default_rng(0).choice(pool, 40, replace=False).tolist())
        say(f"{len(syms)} of {len(pool)} stocks: {', '.join(syms)}")
        until = cal.last_unlocked(now)
        names, days, x = load(Massive(cfg), syms, until - timedelta(728), until, say)
        np.savez_compressed(path, names=names, days=days, x=x.astype(np.float32))
        if on_github:
            cloud.gh("release", "upload", cloud.TAG, str(path), "--repo", cloud.repo(), "--clobber")
    z = np.load(path)
    x = z["x"].astype(float)
    say(f"{len(z['names']) - 1} stocks, {len(z['days'])} whole trading days, {z['days'][0]} to {z['days'][-1]}, {int(np.isfinite(x[1:, :, :, 3]).sum()):,} real prices")
    return x


def main(store, cfg, now, say=print):
    x = data(store, cfg, now, say)
    E = scores(facts(x))
    J = judge(E)
    good = E[:, np.isfinite(E).all(0)]
    n = J["days"][0]
    say("Past-data test. Cheaper than the day's average price, in the first year and the second:")
    show = lambda i: f"  {good[i, :n].mean():+.3%} (t {t_of(good[i, :n]):+.1f})   {good[i, n:].mean():+.3%} (t {t_of(good[i, n:]):+.1f})   {words(RECIPES[i])}"
    for i in range(0, len(FIXED), 4):
        say(show(i))
    say("The 8 best of the first year:")
    for i in np.argsort(-t_of(good[:, :n]))[:8]:
        say(show(i))
    for every in (1, 2, 4):
        q = [i for i, r in enumerate(RECIPES) if r[0] == "wait" and r[4] == every]
        say(f"All {len(q)} recipes that look every {15 * every} minutes, on average: {good[q, :n].mean():+.3%} and {good[q, n:].mean():+.3%}")
    say(f"Best by luck alone (95 of 100 searches stay under it): t {J['luck']:.1f}")
    say(f"{'PASSED' if J['passed'] else 'NOTHING PASSED'}: {len(RECIPES)} recipes tried. The best was: {words(J['recipe'])}")
    return J
