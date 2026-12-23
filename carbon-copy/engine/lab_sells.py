"""The lab: at what hour should it sell, and should it ever sell in the middle of a day by itself? `carbon sells`

THE PLAN, written down and committed before the first result was seen (December 23, 2026).

Prices: the same ones as lab_times.py. 38 stocks drawn at random and the S&P 500 fund, every 15 minutes, 500 days. That test already showed how a few of these
recipes did for BUYING in both years, so the second year isn't completely unseen here. That makes a pass easier than it should be, never harder.

A. A sale that is already ordered: which hour?
1. The 121 recipes of lab_times.py, turned around. The score is how much more than the stock's average price that day the sale brought, less the same for the fund.
2. Pass: a t of at least 3 in the first year, and in the second year at least 0.02% with a t of at least 2. The best is picked on the first year only.

B. A stock it holds, with no order: sell it in the middle of the day after a big move?
3. 24 recipes. It looks once an hour (9:45, 10:45 ... 3:45) and sells at the first look at which the stock has moved 1, 1.5, 2 or 3 of its usual daily moves,
   down (stop the loss) or up (take the profit), with the fund's own move taken out. The money goes into the fund for the rest of the day, 5 days or 21 days.
4. The score is one number a day: how much better the fund did than the stocks that were sold and are still out, less 0.1% for each new sale.
   The day of the sale counts from the sale to the close. A stock that is already out isn't sold again.
5. Pass: a t of at least 3 in the first year and at least 2 in the second, with at least 60 days that count in each. The best is picked on the first year only.

Both: the luck check of lab_times.py (days' signs flipped at random, 500 times).
If A doesn't pass, sales happen at the same moment as buys, the first look from 10:45 AM on, so the money moves over in one go.
If B doesn't pass, the only sale that a daytime visit decides by itself is the emergency rule that was already in config.toml."""
import numpy as np

from . import lab_times as lab
from .daytime import first, moved

HOURS = np.arange(1, lab.BARS, 4)                                       # 9:45, 10:45 ... 3:45
STOPS = [(side, x, days) for side in (-1, 1) for x in (1., 1.5, 2., 3.) for days in (1, 5, 21)]
COST = .001


def words(r):
    side, x, days = r
    return f"sell once it is {'down' if side < 0 else 'up'} {x:g} of its usual daily moves, and stay out for {'the rest of the day' if days == 1 else f'{days} days'}"


def closes(x):
    """The last price of every day. Shape: stock, day."""
    c = x[..., 3]
    at = np.where(np.isfinite(c), np.arange(lab.BARS), -1).max(-1)
    return np.where(at >= 0, np.take_along_axis(c, np.maximum(at, 0)[..., None], -1)[..., 0], np.nan)


def stops(f, close, recipes=STOPS):
    """How much better the fund did than what each recipe sold, one number a day. Row 0 of every array is the fund."""
    now, prev, usual = f["now"][..., HOURS], f["prev"], f["usual"][1:]
    fund = now[:1] / prev[:1][..., None] - 1
    how = moved(3, now[1:], prev[1:][..., None], None, None, None, fund) / usual[..., None]
    ok = np.isfinite(how).all(-1) & np.isfinite(close[1:]) & (usual > 0)
    with np.errstate(all="ignore"):
        whole = (close[1:] / prev[1:]) - (close[:1] / prev[:1])          # the whole day, against the fund
        rest = close[1:][..., None] / now[1:] - close[:1][..., None] / now[:1]        # from each look to the close
    out = []
    for side, x, days in recipes:
        hit = ok & (how * side >= x).any(-1)
        part = np.take_along_axis(rest, np.argmax(how * side >= x, -1)[..., None], -1)[..., 0]
        left, line = np.zeros(hit.shape[0], int), np.full(hit.shape[1], np.nan)
        for d in range(hit.shape[1]):
            new = hit[:, d] & (left == 0)
            got = np.where(new, part[:, d], np.where(left > 0, whole[:, d], np.nan))
            left = np.where(new, days, left)
            if np.isfinite(got).any():
                line[d] = -np.nanmean(got) - COST * new.sum() / np.isfinite(got).sum()
            left = np.maximum(left - 1, 0)
        out.append(line)
    return np.array(out)


def judge(E, recipes=STOPS, tries=500, least=60):
    """Pick on the first half of the days, look once at the second. Every recipe has its own days, because it doesn't sell every day."""
    n = E.shape[1] // 2
    a, b = E[:, :n], E[:, n:]
    fit = [i for i in range(len(E)) if min(np.isfinite(a[i]).sum(), np.isfinite(b[i]).sum()) >= least]
    t = lambda x: lab.t_of(np.asarray(x))
    best = max(fit, key=lambda i: t(a[i]))
    rng = np.random.default_rng(0)
    luck = [max(t(a[i] * s) for i in fit) for s in rng.choice([-1., 1.], (tries, n))]
    out = dict(recipe=recipes[best], first=(float(np.nanmean(a[best])), float(t(a[best]))), second=(float(np.nanmean(b[best])), float(t(b[best]))), luck=float(np.quantile(luck, .95)), fit=fit)
    out["passed"] = out["first"][1] >= 3 and out["second"][1] >= 2
    return out


def main(store, cfg, now, say=print):
    x = lab.data(store, cfg, now, say)
    f = lab.facts(x)
    A = -lab.scores(f)
    J = lab.judge(A)
    say("Past-data test. A: a sale that is ordered. Better than the day's average price, in the first year and the second:")
    good = A[:, np.isfinite(A).all(0)]
    n, t = good.shape[1] // 2, lab.t_of
    for i in np.argsort(-t(good[:, :n]))[:6]:
        say(f"  {good[i, :n].mean():+.3%} (t {t(good[i, :n]):+.1f})   {good[i, n:].mean():+.3%} (t {t(good[i, n:]):+.1f})   {lab.words(lab.RECIPES[i]).replace('buy', 'sell')}")
    say(f"Best by luck alone: t {J['luck']:.1f}. {'PASSED' if J['passed'] else 'NOTHING PASSED'}: {len(A)} recipes tried.")
    B = stops(f, closes(x))
    K = judge(B)
    say("Past-data test. B: a sale that nobody ordered. Better than keeping the stock, a day:")
    n = B.shape[1] // 2
    for i in sorted(K["fit"], key=lambda i: -t(B[i, :n])):
        say(f"  {np.nanmean(B[i, :n]):+.3%} (t {t(B[i, :n]):+.1f})   {np.nanmean(B[i, n:]):+.3%} (t {t(B[i, n:]):+.1f})   {words(STOPS[i])}")
    say(f"Best by luck alone: t {K['luck']:.1f}. {'PASSED' if K['passed'] else 'NOTHING PASSED'}: {len(B)} recipes tried.")
    return J, K
