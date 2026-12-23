"""The boom radar: is a theme early, building, crowded or fading? It never buys by itself."""
import math
import tomllib

import numpy as np

from . import config

STAGE_SCORE = {"Crowded": -1.0, "Fading": -.5, "Building": 1.0, "Early": .5, "Quiet": 0.0}
GROUPS = {"early": ("papers", "developers"), "build": ("contracts", "filings", "sales"),
          "hype": ("news", "wikipedia", "crowd", "stock_return", "price_to_sales"), "supply": ("offerings", "insider_selling", "funds")}
LABELS = {"papers": "research papers", "developers": "developer posts", "contracts": "government contracts", "filings": "companies naming it in filings",
          "sales": "sales growth of its companies", "news": "news stories", "wikipedia": "Wikipedia views", "crowd": "posts",
          "stock_return": "6-month return beyond the market", "price_to_sales": "price-to-sales against history", "offerings": "companies that sold new shares",
          "insider_selling": "officers who sold shares", "funds": "new theme funds"}


def load():
    """themes.toml: search phrases, phrases to exclude, and the companies with how much of each is in the theme."""
    with open(config.ROOT / "themes.toml", "rb") as f:
        return tomllib.load(f)["theme"]


def exposures(themes):
    return {t["name"]: {s: float(p) for s, p in t["companies"].items()} for t in themes}


def mentions(body, theme):
    """0 to 1: how much of a 10-K is about a theme. 1 mention in every 1,000 words counts as all of it."""
    t = body.lower()
    for x in theme["exclude"]:
        t = t.replace(x.lower(), " ")
    return min(1.0, 1000 * sum(t.count(p.lower()) for p in theme["phrases"]) / max(len(t.split()), 1))


def growth(now, before):
    """Growth over the last 12 months against the 12 before."""
    if now is None or before is None:
        return None
    return math.log1p(max(now, 0)) - math.log1p(max(before, 0))


def compare(raw):
    """{theme: {signal: value}} -> the same as z-scores against the other themes. A missing value stays missing."""
    names, out = list(raw), {t: {} for t in raw}
    for k in LABELS:
        x = np.array([raw[t].get(k) if raw[t].get(k) is not None else np.nan for t in names], float)
        if np.isfinite(x).sum() >= 4 and np.nanstd(x) > 1e-9:
            z = (x - np.nanmean(x)) / np.nanstd(x)
            for t, v in zip(names, z):
                if np.isfinite(v):
                    out[t][k] = float(v)
    return out


def group_scores(z):
    out = {}
    for g, keys in GROUPS.items():
        x = [z[k] for k in keys if k in z]
        out[g] = float(np.mean(x)) if x else None
    return out


def stage(g, hype_before=(), below_average=False):
    """The rules in order. hype_before: the hype score one and two quarters ago."""
    v = lambda k: g.get(k) if g.get(k) is not None else -math.inf
    hype, build, early, supply = v("hype"), v("build"), v("early"), v("supply")
    if hype >= 1.0 or supply >= 1.0:
        return "Crowded"
    past = [h for h in hype_before if h is not None]
    if below_average and len(past) >= 2 and hype < past[0] < past[1]:
        return "Fading"
    if build > .5 and hype < 1.0:
        return "Building"
    if early > .5 and build <= .5:
        return "Early"
    return "Quiet"


def evidence(raw, z):
    """The strongest facts behind a stage, in plain words."""
    out = []
    for k, s in sorted(z.items(), key=lambda kv: -abs(kv[1])):
        v = raw.get(k)
        how = "well above" if s > 1 else "above" if s > .25 else "well below" if s < -1 else "below" if s < -.25 else "close to"
        if k in ("stock_return", "sales", "price_to_sales"):
            text = f"{LABELS[k][0].upper() + LABELS[k][1:]}: {v:+.0%}, {how} the other themes"
        elif k in ("offerings", "insider_selling"):
            text = f"{LABELS[k][0].upper() + LABELS[k][1:]}: {round(math.expm1(v))} in 6 months, {how} the other themes"
        else:
            grew = "more than 10 times as many as a year before" if v > math.log(10) else f"{math.expm1(v):+.0%} in a year"
            text = f"{LABELS[k][0].upper() + LABELS[k][1:]}: {grew}, {how} the other themes"
        out.append(dict(signal=k, z=round(s, 2), text=text.replace(": -", ": −")))
    return out
