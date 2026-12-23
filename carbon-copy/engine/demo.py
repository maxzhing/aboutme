"""Sample data for Demo mode and for tests: made-up companies with made-up prices. It never mixes with real data."""
import datetime as dt

import numpy as np

from . import cal
from .market import Market

SECTORS = ["Technology", "Health Care", "Industrials", "Financials", "Consumer", "Energy"]
FIRST = "Example Harbor Summit Cedar Falcon Juniper Copper Lumen Orchard Pioneer Quarry Raven Sierra Tidal Umber Vista Willow Aspen Beacon Cobalt".split()
SECOND = {"Technology": ["Robotics", "Software", "Circuits"], "Health Care": ["Medical", "Biologics", "Labs"], "Industrials": ["Machines", "Freight", "Air"],
          "Financials": ["Bank", "Insurance", "Capital"], "Consumer": ["Foods", "Stores", "Motors"], "Energy": ["Oil", "Solar", "Pipelines"]}


class World:
    """N made-up companies over T trading days, with a real split, a dividend payer, a buyout, a failure and a stock that stops trading."""

    def __init__(self, n=120, years=3.6, end="2026-12-18", seed=11):
        r = self.r = np.random.default_rng(seed)
        self.days = [str(d) for d in cal.range_days(cal.as_date(end) - dt.timedelta(int(365.25 * years)), end)]
        T = self.T = len(self.days)
        self.n = n
        self.sector = np.arange(n) % len(SECTORS)
        self.industry = [f"{SECOND[SECTORS[s]][(i // len(SECTORS)) % 3]}" for i, s in enumerate(self.sector)]
        self.syms, self.names, used = [], [], set()
        for i in range(n):
            a, b = FIRST[(i * 7 + i // 20) % 20], self.industry[i]
            name = f"{a} {b}" if (a, b) not in used else f"{a} {b} {i}"
            used.add((a, b))
            c = "Z" + "".join(chr(65 + (i // 26 ** k) % 26) for k in (2, 1, 0))       # no real ticker looks like this
            self.syms.append(c)
            self.names.append(name)
        self.syms[0], self.names[0] = "EXMP", "Example Robotics"
        t5 = lambda *s: r.standard_t(5, s) / np.sqrt(5 / 3)
        market = .0004 + .009 * t5(T)
        ind = {k: .0045 * t5(T) + np.repeat(r.normal(0, .0011, T // 126 + 1), 126)[:T] for k in sorted(set(self.industry))}
        skill = r.normal(0, 1, (T // 63 + 2, n))
        self.skill = np.repeat(skill, 63, 0)[:T]
        vol = r.uniform(.010, .026, n)
        beta = r.uniform(.6, 1.5, n)
        ret = beta * market[:, None] + np.stack([ind[k] for k in self.industry], 1) + vol * t5(T, n) + .00025 * self.skill
        self.ret = np.clip(ret, -.35, .35)
        self.spy_ret = market
        self.price = r.uniform(20, 240, n) * np.cumprod(1 + self.ret, 0) / (1 + self.ret[0])
        self.spy = 400 * np.cumprod(1 + market)
        self.usd = np.exp(r.normal(18.6, .8, n)) * np.exp(.25 * r.normal(size=(T, n)) + 6 * np.abs(self.ret))
        self.usd[:, 0] *= 3
        self.day_noise = r.normal(0, .25, (T, n))
        self.split = {5: (int(T * .85), 4.0)}                       # stock 5 splits 4 for 1
        self.dividend = {6: .5, 12: .35}                            # paid every quarter, in dollars
        self.dead = {17: (int(T * .9), "buyout"), 23: (int(T * .8), "failed")}
        for i, (t, why) in self.dead.items():
            self.price[t:, i] = np.nan
            if why == "failed":
                self.price[t - 60:t, i] *= np.linspace(1, .06, 60)
        self.price = self.price * 1.0
        self.eps_noise = r.normal(0, 1, (40, n))

    def row(self, t):
        """One day of prices as people saw them: {sym: (o, h, l, c, v, vw)}. Raw, so splits show as jumps."""
        out = {}
        for i, s in enumerate(self.syms):
            c = self.price[t, i]
            if not np.isfinite(c):
                continue
            k = self.split.get(i)
            f = k[1] if k and t < k[0] else 1.0                     # `price` is after the split, so older days were higher
            p = self.price[t - 1, i] if t and np.isfinite(self.price[t - 1, i]) else c
            o = p + (c - p) * .3
            vw = (o + c) / 2 * (1 + .001 * self.day_noise[t, i])
            out[s] = tuple(x * f for x in (o, max(o, c) * 1.004, min(o, c) * .996, c)) + (self.usd[t, i] / c / f, vw * f)
        c, p = self.spy[t], self.spy[t - 1] if t else self.spy[t]
        o = p + (c - p) * .3
        out["SPY"] = (o, max(o, c) * 1.002, min(o, c) * .998, c, 5e7, (o + c) / 2)
        return out

    def actions(self, t):
        out = [(self.syms[i], "split", x) for i, (d, x) in self.split.items() if d == t]
        if t % 63 == 40:
            out += [(self.syms[i], "dividend", x) for i, x in self.dividend.items()] + [("SPY", "dividend", round(self.spy[t] * .003, 2))]
        return out


def small_market(**kw):
    """The made-up world as a Market with adjusted prices, no filings or news."""
    w = World(**{**dict(n=90, years=2.4), **kw})
    c = w.price
    p = np.vstack([c[:1], c[:-1]])
    p = np.where(np.isfinite(p), p, c)
    o = p + (c - p) * .3
    avg = (o + c) / 2
    ind = sorted(set(w.industry))
    return Market(w.days, w.syms, o, np.maximum(o, c) * 1.004, np.minimum(o, c) * .996, c, w.usd / c, c, np.where(np.isfinite(c), w.usd, np.nan),
                  w.spy, w.spy * .9995, avg=avg, names=w.names, sector=w.sector, sectors=SECTORS,
                  industry=[ind.index(x) for x in w.industry], industries=ind)
