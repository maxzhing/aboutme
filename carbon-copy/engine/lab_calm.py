"""The lab, eighth round: leave out the wildest stocks. `python -m engine.lab_calm`, after `python -m engine.lab_fresh build`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

THE IDEA. Winners that swing wildly also crash the hardest. Research on US prices since 1929 found that calm stocks that are also rising did better than wild
ones (Blitz and van Vliet, "The Conservative Formula", 2018). So each rule picks only from the calmer half of its list, measured by the size of a stock's daily
moves over the last 252 trading days. One idea with one setting. Nothing is searched, so nothing can be picked because it was lucky.

NEW DATA: the 500 most traded US stocks from January 1996 to December 1998. No recipe in this project has ever been run on those years. And Hong Kong's 200 most
traded stocks from 2004 to November 2026, where both rules were run once, without this idea, and lost to a random picker.

IT GOES INTO THE APP, for each of the two rules by itself, if with the idea
    a. the middle result of 4 start days is higher on BOTH new sets, and
    b. it's higher in at least 2 of the 4 periods on the list that the rule really uses (S&P 500 members for short term, the 1,750 most traded for the Rider), and
    c. it ends ahead of the fund on at least 3 of 4 start days in both later periods, 2013 to November 2020 and 2021 to December 2026, and
    d. its deepest fall from a peak is smaller in at least 3 of the 4 periods.
If it fails, it isn't tried again on old prices with other settings.

Dead companies are missing here too, so "fair" is again the result divided by what a random picker made from the very same list."""
import json

import numpy as np

from . import config, lab
from . import lab_fresh as F
from . import lab_wide as W

NEW = (("US, 1996 to 1998", "US", "1996-01-01", "1998-12-31", 500), ("Hong Kong, 2004 to Nov 2026", "HK", *F.HK, 200))
JOB = {"the Rider": "today", "short term": "members"}                      # the list each rule uses in the app


def calm(m, member):
    """The calmer half of the list on every decision day, from the 252 trading days before."""
    out = np.zeros_like(member)
    k = np.array([str(d)[:7] for d in m.days])
    for e in np.where(k[1:] != k[:-1])[0]:
        for t in (e + late for late in lab.LATE):
            if 273 <= t < len(k):
                ok = member[t] & m.live[t] & m.live[t - 252]
                with np.errstate(all="ignore"):
                    wild = (m.f[t - 251:t + 1] / m.f[t - 252:t] - 1).std(0)
                if ok.any():
                    out[t] = ok & (wild <= np.median(wild[ok]))
    return out


def both(m, member, a, b):
    return dict(all=F.look(m, member, a, b), calm=F.look(m, calm(m, member), a, b))


def main():
    mid = lambda x: float(np.median(x))
    line = lambda k, x: print(f"   {k:<34} {x['money']}  middle ${mid(x['money']):,.0f}  fair {mid(x['fair']):.2f}  deepest fall {mid(x['fall']):.0%}", flush=True)
    out = dict(new={}, seen={}, passes={}, tried=len(F.RULES))
    mk = {k: F.market(k) for k in ("US", "HK")} | {k: W.market(k) for k in ("old", "new")}
    place = {k: W.places(m) for k, m in mk.items()}
    print("PAST-DATA TEST. ONLY THE CALMER HALF OF THE LIST? From 20,000 dollars, 4 start days\n1. Data that is new for this question")
    for n, k, a, b, size in NEW:
        x = out["new"][n] = both(mk[k], place[k] <= size, a, b)
        print(f" {n}")
        for r in F.RULES:
            for w in ("all", "calm"):
                line(f"{r}, {'the calmer half' if w == 'calm' else 'the whole list'}", x[w][r])
        line("random picker, the calmer half", x["calm"]["random picker"])
        line("the fund", x["all"]["the fund"])
    print("2. The list that each rule uses in the app, in periods seen before")
    for n, k, a, b, size in F.PERIODS:
        lists = dict(today=place[k] <= size, members=F.member_days(mk[k].syms, mk[k].days, k == "old") & mk[k].live)
        print(f" {n}")
        out["seen"][n] = {}
        for r, which in JOB.items():
            x = both(mk[k], lists[which], a, b)
            out["seen"][n][r] = {w: x[w][r] for w in x} | {"fund": x["all"]["the fund"], "random": x["calm"]["random picker"]}
            for w in ("all", "calm"):
                line(f"{r}, {'the calmer half' if w == 'calm' else 'the whole list'}", x[w][r])
        line("the fund", x["all"]["the fund"])
    for r in F.RULES:
        new = [mid(x["calm"][r]["money"]) > mid(x["all"][r]["money"]) for x in out["new"].values()]
        seen = [x[r] for x in out["seen"].values()]
        more = [mid(x["calm"]["money"]) > mid(x["all"]["money"]) for x in seen]
        less = [mid(x["calm"]["fall"]) < mid(x["all"]["fall"]) for x in seen]
        ahead = [sum(p > q for p, q in zip(x["calm"]["money"], x["fund"]["money"])) for x in seen[2:]]
        out["passes"][r] = bool(all(new) and sum(more) >= 2 and min(ahead) >= 3 and sum(less) >= 3)
        print(f" {r}: more on the new data {new}, more in the 4 periods {more}, smaller fall {less}, start days ahead of the fund in the two later periods {ahead}")
    print("\nPassed:", out["passes"])
    config.data_dir("lab_calm.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
