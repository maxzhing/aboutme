"""The one gate. Deciding code only ever holds a View, and a View ends on its own day.
Prices inside are adjusted for splits and dividends; `raw` is the price people really saw."""
import bisect
from functools import cached_property

import numpy as np


def ffill(x):
    """Carry the last known value forward."""
    idx = np.where(np.isfinite(x), np.arange(len(x))[:, None], 0)
    np.maximum.accumulate(idx, 0, out=idx)
    return np.take_along_axis(x, idx, 0)


class Market:
    """Days x stocks. Optional parts (filings, news, crowd...) are missing when the data is missing, never filled in."""

    def __init__(self, days, syms, o, h, l, c, v, raw, dv, spy_close, spy_avg, avg=None, names=None, sector=None, sectors=(),
                 industry=None, industries=(), member=None, vix=None, hy=None, book=None, themes=None,
                 raw_known=True, sp500=None):
        self.days = np.asarray(days)
        self.syms = [str(s) for s in syms]
        self.o, self.h, self.l, self.c, self.v, self.raw, self.dv = o, h, l, c, v, raw, dv
        self.avg = (o + h + l + c) / 4 if avg is None else avg          # stands in for the day's average price in old data
        self.spy, self.spy_avg = np.asarray(spy_close, float), np.asarray(spy_avg, float)
        n = len(self.syms)
        self.names = names or list(self.syms)
        self.sector = np.full(n, -1) if sector is None else np.asarray(sector)
        self.sectors = list(sectors)
        self.industry = np.full(n, -1) if industry is None else np.asarray(industry)
        self.industries = list(industries)
        self.member = member
        self.sp500 = sp500                     # which stocks are in the S&P 500 now, or None when nobody knows
        self.raw_known = raw_known             # False when old prices were already changed for later splits, so a price floor would peek
        self.vix, self.hy = vix, hy
        self.book = book                       # book.Book: filings, news, posts, each with the time it became public
        self.themes = themes or {}             # name -> {sym: how much of its business is in the theme}
        self.f = ffill(c)
        self.live = np.isfinite(c)
        self.at = {s: i for i, s in enumerate(self.syms)}

    def index(self, day):
        return bisect.bisect_right(list(self.days), str(day)) - 1

    def until(self, day):
        """The same market with everything after `day` cut off."""
        import copy
        e = self.index(day) + 1
        m = copy.copy(self)
        T = len(self.days)
        for k, x in list(vars(self).items()):
            if isinstance(x, np.ndarray) and x.ndim and len(x) == T and k not in ("sector", "industry", "sp500"):
                setattr(m, k, x[:e])
        return m

    def as_of(self, day, cutoff=None):
        """What was known by the end of `day`. A live run may pass the morning it runs on as the cutoff for filings and news."""
        t = day if isinstance(day, (int, np.integer)) else self.index(day)
        return View(self, int(t), cutoff)


class View:
    """Everything that was public by the end of day t, and nothing after it."""

    def __init__(self, m, t, cutoff=None):
        self.t = t
        self.day = str(m.days[t])
        e = t + 1
        for k in ("days", "o", "h", "l", "c", "v", "raw", "dv", "f", "live", "spy", "avg"):
            x = getattr(m, k)[:e].view()
            x.flags.writeable = False
            setattr(self, k, x)
        self.syms, self.names, self.sector, self.sectors = m.syms, m.names, m.sector, m.sectors
        self.industry, self.industries, self.themes, self.at = m.industry, m.industries, m.themes, m.at
        self.member, self.raw_known = None if m.member is None else m.member[t], m.raw_known
        self.sp500 = m.sp500 if self.member is None else self.member
        self.vix = None if m.vix is None else m.vix[:e]
        self.hy = None if m.hy is None else m.hy[:e]
        self.book = None if m.book is None else m.book.as_of(cutoff or self.day)
        self.raw_last = np.where(np.isfinite(self.raw[-1]), self.raw[-1], np.nan)
        self.n = len(self.syms)

    # ---- eligibility -------------------------------------------------------------------------------
    @cached_property
    def dollar_volume(self):
        """63-day median of close x volume."""
        with np.errstate(all="ignore"):
            return np.nanmedian(self.dv[-63:], 0) if self.t >= 62 else np.full(self.n, np.nan)

    def eligible(self, cfg):
        """Which stocks count. `member` narrows it further when the data is an index as it was on each date."""
        u = cfg["universe"]
        need = u["min_history"]
        if self.t < need:
            return np.zeros(self.n, bool)
        ok = self.live[-1] & self.live[self.t - need] & np.isfinite(self.f[self.t - need:]).all(0)
        if self.raw_known:
            ok = ok & (np.nan_to_num(self.raw[-1]) > u["min_price"])
        if self.member is not None:
            return ok & self.member
        return ok & (np.nan_to_num(self.dollar_volume) >= u["min_dollar_volume"])

    # ---- shared price math ----------------------------------------------------------------------------
    @cached_property
    def ret(self):
        """Daily returns, last 757 days."""
        f = self.f[-758:]
        with np.errstate(all="ignore"):
            r = np.zeros_like(f)
            r[1:] = f[1:] / f[:-1] - 1
        return r

    @cached_property
    def spy_ret(self):
        s = self.spy[-758:]
        r = np.zeros(len(s))
        r[1:] = s[1:] / s[:-1] - 1
        return r

    @cached_property
    def beta_and_rest(self):
        """Market sensitivity over 252 days, and the daily moves it doesn't explain."""
        R, M = self.ret[-252:], self.spy_ret[-252:]
        md = M - M.mean()
        with np.errstate(all="ignore"):
            beta = (md[:, None] * (R - R.mean(0))).sum(0) / (md ** 2).sum()
            return beta, R - beta * M[:, None]

    @cached_property
    def own_vol(self):
        return self.beta_and_rest[1][-63:].std(0) * np.sqrt(252)

    def vol(self, ok, cfg):
        """The normal wiggle a year: half its own, half its sector's middle, kept inside sensible limits."""
        iv = self.own_vol
        mid = np.full(self.n, np.nanmedian(iv[ok]) if ok.any() else np.nan)
        for s in np.unique(self.sector[ok]):
            g = ok & (self.sector == s)
            if s >= 0 and g.sum() >= 10:
                mid[self.sector == s] = np.median(iv[g])
        return np.clip((iv + mid) / 2, cfg["wiggle"]["low"], cfg["wiggle"]["high"])

    def daily_move(self, cap):
        """A stock's usual daily move, for the skip price."""
        return np.minimum(self.ret[-63:].std(0), cap)

    def move(self, days):
        """Price change over the last `days` trading days."""
        if self.t < days:
            return np.full(self.n, np.nan)
        with np.errstate(all="ignore"):
            return self.f[-1] / self.f[-1 - days] - 1

    def spy_move(self, days):
        return self.spy[-1] / self.spy[-1 - days] - 1 if self.t >= days else np.nan
