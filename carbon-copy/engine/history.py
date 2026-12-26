"""Loads the free past prices as a Market: 2001 to 2020 ("old") and 2018 to now ("new"). Personal research only."""
import bz2
import csv
import os
import sys
from functools import lru_cache

import numpy as np

from . import config
from .market import Market


def folder():
    return os.environ.get("TIMEMACHINE_DATA") or str(config.ROOT / "starter" / "timemachine" / "data")


def starter():
    """The starter kit's own modules, for comparing answers."""
    d = str(config.ROOT / "starter" / "timemachine")
    if d not in sys.path:
        sys.path.insert(0, d)
    import modes
    return modes


def ready():
    return os.path.exists(os.path.join(folder(), "inputs.npz")) and os.path.exists(os.path.join(folder(), "new.npz"))


def prepare():
    """Download and clean the free history, once."""
    m = starter()
    m.getdata.main()
    if not os.path.exists(os.path.join(folder(), "inputs.npz")):
        import prep
        prep.main()
    if not os.path.exists(os.path.join(folder(), "new.npz")):
        m.clean()


@lru_cache
def labels():
    """symbol -> (name, sector, industry) from the free company list."""
    out = {}
    with bz2.open(os.path.join(folder(), "eq.bz2"), "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            s = (r.get("symbol") or "").lower()
            if s and "." not in s:
                out[s] = (r.get("name") or s.upper(), r.get("sector") or "", r.get("industry") or "")
    return out


def coded(values):
    names = sorted(set(values) - {""})
    at = {x: i for i, x in enumerate(names)}
    return np.array([at.get(x, -1) for x in values]), names


@lru_cache
def member_list(kit):
    with open(os.path.join(os.path.dirname(__file__), "lab_members_2020.csv" if kit else "lab_members.csv")) as f:
        return [(r["symbol"], r["from"], r["gone"]) for r in csv.DictReader(f)]


def member_days(syms, days, kit=False):
    """days x stocks: who was in the S&P 500 (made by `lab_members.py`). `kit` is for the starter kit's prices, which use the tickers of 2020."""
    at, out = {s.lower(): j for j, s in enumerate(syms)}, np.zeros((len(days), len(syms)), bool)
    for s, first, gone in member_list(kit):
        if s in at:
            out[(days >= first) & (days <= gone), at[s]] = True
    return out


def before_dividends(close, factor):
    """What people really paid, changed only for later splits. The kit's closing prices also have every later dividend taken out. With those, a company that pays a lot
    looks cheaper than it was, and that's a look into the future. A split is a step in the factor by a simple number, like 4 for 1, that the price really took."""
    from .pastfacts import NICE
    paid, out, simple = close / factor, np.full(close.shape, np.nan), np.array(NICE)
    for j in range(close.shape[1]):
        g = np.where(np.isfinite(paid[:, j]))[0]
        p, f = paid[g, j], factor[g, j]
        step = f[1:] / f[:-1]
        near = simple[np.abs(np.log(simple[None] / step[:, None])).argmin(1)]
        split = (np.abs(np.log(step / near)) < .001) & (np.abs(np.log(p[1:] * near / p[:-1])) < .25)
        out[g, j] = p / np.r_[np.cumprod(np.where(split, near, 1.)[::-1])[::-1], 1.]
    return out


def real_prices():
    """The kit's prices since 2018, before dividends."""
    root = os.path.join(folder(), "new", "us_stock")
    T = sum(1 for x in open(os.path.join(root, "calendars", "day.txt")) if x.strip())

    def read(name, field):
        x, out = np.fromfile(os.path.join(root, "features", name, field + ".day.bin"), "<f4"), np.full(T, np.nan)
        a = int(x[0])
        b = min(T, a + len(x) - 1)
        out[a:b] = x[1:1 + b - a]
        return out
    names = sorted(n for n in os.listdir(os.path.join(root, "features")) if not n.startswith("."))
    return before_dividends(*(np.stack([read(n, f) for n in names], 1) for f in ("close", "factor")))


@lru_cache
def load(which="old", book=None):
    z = np.load(os.path.join(folder(), "inputs.npz" if which == "old" else "new.npz"))
    syms = [str(s) for s in z["names"]]
    lab = labels()
    industry, industries = coded([lab.get(s, ("", "", ""))[2] for s in syms])
    vix = {r["DATE"]: float(r["CLOSE"]) for r in csv.DictReader(open(os.path.join(folder(), "vix.csv")))}
    days = z["days"]
    if which == "old":
        sector, sectors, raw, v = z["sec"], list(z["secn"]), z["raw"], z["v"]
        spc, spa = z["spy"][3], z["spy"].mean(0)
    else:
        sector, sectors = coded([str(x) for x in z["sec"]])
        raw, v = real_prices(), z["dv"] / z["c"]
        spc = np.exp(np.cumsum(z["spy"]))
        spa = np.r_[spc[:1], np.sqrt(spc[1:] * spc[:-1])]
        last = int(np.max(np.where(z["spy"] != 0)[0])) + 1          # the free fund prices stop before the stock prices do
        days = days[:last]
    e = len(days)
    cut = lambda x: x[:e]
    member = member_days(syms, days, which == "old") & z["inn"].any(0)       # the kit never counts a stock with broken prices. Its own days of joining are wrong before 2010
    return Market(days, [s.upper() for s in syms], cut(z["o"]), cut(z["h"]), cut(z["l"]), cut(z["c"]), cut(v), cut(raw), cut(z["dv"]),
                  cut(spc), cut(spa), names=[lab.get(s, (s.upper(),))[0] for s in syms], sector=sector, sectors=[str(x) for x in sectors],
                  industry=industry, industries=industries, member=member & np.isfinite(cut(z["c"])),
                  vix=np.array([vix.get(str(d), np.nan) for d in days]), book=book, raw_known=False)
