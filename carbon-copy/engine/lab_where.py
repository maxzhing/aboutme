"""The lab, thirty-fifth round: where does the analysts' lead go? `python -m engine.lab_where`

THE PLAN, written down and committed before any result (December 26, 2026). This is a diagnosis. It changes nothing by itself.

Why. Round thirty-four had a surprise in it. On old prices (April 2012 to November 2026) the analysts' bare picks, 40 small stocks without costs and without the safety parts, made 18.1% a year. The fund made 13.1%, and 200
made-up analysts who know nothing made 13.9%. Inside the real program the same picks made 11.0%. Costs are about 1% of that. So about 6% a year get lost in the parts that are there for safety, and nobody knows in which.
The spec even asks for it: "Log every block and half, and later check whether each rule helped."

WHAT RUNS. The whole long-term program with 40 small stocks (the slices of round thirty-three, so one lucky pick counts less), on the three periods since April 2012 and on four days of the week. Once as it is, and then
without one part at a time:
  brakes    the half that fell 20% from its peak buys nothing for 20 days and then only half as much, and one that fell 20% behind the fund sells everything and waits at least 6 months
  economy   10% of the account goes into cash for each warning about the economy, and with three warnings nothing new is bought
  skeptic   all blocks and half sizes, and two of them alone: half as much in the 5 days before a report (reports), and half as much after three officers sold (officers)
  skip      a buy is left out when the price ran up more than its usual daily move since the decision
  rider     what the Rider holds counts in the limits of the analysts' stocks and sectors
  all       without all five of them. This has to come close to the small copy of round thirty-four with costs, or else one of the two is wrong

WHAT IS WRITTEN DOWN for each: what the half made a year and in each period, its deepest fall, the furthest behind the fund, how much of it was in stocks, the trades a month, and how often a brake was on.

WHAT HAPPENS THEN. These years have been looked at now, so nothing here is proof. A part that costs at least 1% a year here gets an exam of its own, with a pass rule, on something that this round doesn't use: the years 2001
to March 2012, or stocks that the analysts liked but didn't buy. The brakes and limits are the owner's rules. Before one of them is changed, the owner hears in plain words what it costs, and what it protects from.

THE RESULT (December 26, 2026; 8 versions that leave something out, so 8 more tries on the count).
First a correction. The numbers under "Why" were wrong, because the small copy of round thirty-four could spend more than it had. The bare picks made 14.2% a year and the made-up analysts 9.5%. This round found it: without
all five parts the program has to agree with the small copy, and it didn't. With the right books it does, 13.1% and 13.4% a year. So about 1% is lost to costs, and 2% to the five parts.

  on old prices since April 2012              their half   all of long term   deepest fall   furthest behind the fund
  as it is                                    11.0%        13.1%              36%            41%
  without the brakes                          12.6%        15.6%              36%            41%
  without the economy reader                  11.7%        13.5%              36%            35%
  without the skeptic                         11.0%        13.2%              36%            44%
  without the skip price                      11.6%        13.7%              36%            38%
  without the Rider's stocks in the limits    11.2%        12.9%              36%            42%
  without all five                            13.1%        15.5%              40%            39%
  the S&P 500 fund                            13.1%        13.1%              34%

Only the brakes cost more than 1% a year. But almost all of that comes from one day. On May 11, 2026 the half was 20% behind the fund and sold everything, and until November 20 its old picks made up 17%. In the 14 years
before that day the brakes cost 0.3% a year, and from 2017 to 2020 they helped ($1.33 and not $1.21 for each dollar). One event is luck, so this proves nothing, and the brakes get an exam on other years (`lab_brakes.py`).
The Rider's brake is in it too: it went off once, in July 2022, and that half stayed in the fund until the end, because nobody took the brake off.
The half sizes before a report and after three officers sold never happened: the old data knows neither the days of coming reports nor who sold. So nothing is known about these two."""
import json
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import backtest, config, lab_big as B, lab_keep as K, lab_list as LL, picks

PARTS = ("brakes", "economy", "skeptic", "skip", "rider")
SHARES = ("stocks", "cash", "out", "slowed")                    # how much of the half was in stocks and in cash, and how often a brake had sold everything or halved the buys
WITHOUT = {"as it is": (), **{p: (p,) for p in PARTS}, "reports": ("reports",), "officers": ("officers",), "all": PARTS}
NEVER = {"reports": ("earnings_days", -1), "officers": ("officers_selling", 10 ** 6)}      # settings that keep one half size of the skeptic from ever happening


def settings(without):
    cfg = K.settings("today", "slices")
    cfg["skeptic"].update(NEVER[p] for p in without if p in NEVER)
    return cfg


class Without(LL.Weeks):
    """The program without some of its parts. It also writes down how much of the half was in stocks and in cash, and which brakes were on."""

    def __init__(self, *a, without=(), **k):
        super().__init__(*a, use_brakes="brakes" not in without, **k)
        self.without, self.ordered, self.looked = without, 0, []

    def decide(self, t, monthly):
        real, economy = picks.decide, picks.economy

        def mine(v, scores, trust, cfg, held, other, room, brake=None, *a, **k):
            d = real(v, scores, trust, cfg, held, {} if "rider" in self.without else other, room, brake, *a, use_skeptic="skeptic" not in self.without, **k)
            b = brake or {}
            self.looked.append(dict(stocks=sum(d["targets"].values()) / room, cash=d["cash"] / room, out=bool(b.get("out")), slowed=bool(b.get("half"))))
            return d
        picks.decide = mine
        if "economy" in self.without:
            picks.economy = lambda *a: []
        try:
            super().decide(t, monthly)
        finally:
            picks.decide, picks.economy = real, economy

    def orders(self, k, half, *a):
        n = len(self.open[k])
        super().orders(k, half, *a)
        if half == "analysts":
            self.ordered += len(self.open[k]) - n
            if "skip" in self.without:
                for o in self.open[k][n:]:
                    o["skip"] = None


def run(args):
    (name, which, first, last), late, k = args
    m, _ = LL.market(which, first, last)
    known, out = {}, {}
    for v, without in WITHOUT.items():
        r = Without(m, settings(without), config.kit()["votes"], backtest.WITH_FILINGS, pickers=1, late=late, known=known, without=without).run(first, last)
        line = r.rows["long"]
        out[v] = dict(half=[q["sides"]["analysts"] / 100 for q in line], fund=[q["fund"] / 100 for q in line], all=[q["ai"] / 100 for q in line], orders=r.ordered,
                      **{q: float(np.mean([x[q] for x in r.looked])) for q in SHARES})
    x = np.load(B.notebook(k, late))
    copy = B.play(x["score"], x["vol"], x["place"], x["sector"].astype(np.int64), x["trust"], x["move"], x["fund"], False, *B.numbers(K.settings("today", "slices")))[0]
    return name, late, out, float(copy)


def fall(line):
    """The deepest fall from the best point"""
    x = np.asarray(line, float)
    return float((1 - x / np.maximum.accumulate(x)).max())


def table(got):
    """got: {period: {late: {version: result}}}. Everything is the middle of the 4 days, over all periods in a row."""
    mid, names, lates, out = lambda x: float(np.median(x)), list(got), list(next(iter(got.values()))), {}
    for v in next(iter(got[names[0]].values())):
        half, fund, whole = ([LL.chain([got[n][k][v][q] for n in names]) for k in lates] for q in ("half", "fund", "all"))
        years = (len(half[0]) - 1) / 252
        out[v] = dict(a_year=mid([h[-1] ** (1 / years) - 1 for h in half]), whole_a_year=mid([w[-1] ** (1 / years) - 1 for w in whole]), fund_a_year=mid([f[-1] ** (1 / years) - 1 for f in fund]),
                      ends=[mid([got[n][k][v]["half"][-1] for k in lates]) for n in names], fall=mid([fall(h) for h in half]), whole_fall=mid([fall(w) for w in whole]), fund_fall=mid([fall(f) for f in fund]),
                      behind=mid([LL.behind(h, f) for h, f in zip(half, fund)]), orders_a_month=mid([sum(got[n][k][v]["orders"] for n in names) / years / 12 for k in lates]),
                      **{q: float(np.mean([got[n][k][v][q] for n in names for k in lates])) for q in SHARES})
    for v in out:
        out[v]["costs"] = out[v]["a_year"] - out["as it is"]["a_year"]                    # what the part that's missing here costs a year
    return out


def main():
    t0, got, copy = time.time(), {}, {}
    print("PAST-DATA TEST", flush=True)
    with ProcessPoolExecutor(3) as pool:
        for name, late, r, c in pool.map(run, [(e, late, k) for k, e in enumerate(LL.ERAS, 1) for late in LL.LATE]):
            got.setdefault(name, {})[late], copy[f"{name} {late}"] = r, c
            print(f"{name:<18} {late} days early   " + "   ".join(f"{v}: {x['half'][-1]:.2f}" for v, x in r.items()) + f"   the small copy with costs: {c:.2f}   fund: {r['all']['fund'][-1]:.2f}", flush=True)
    out = table(got)
    for v, x in out.items():
        print(f"{v:<9}" + "  ".join(f"{q} {np.round(y, 3)}" for q, y in x.items()))
    print(f"({time.time() - t0:.0f} s)")
    (config.data_dir("lab") / "where.json").write_text(json.dumps(dict(table=out, runs=got, copy=copy), default=float))


if __name__ == "__main__":
    main()
