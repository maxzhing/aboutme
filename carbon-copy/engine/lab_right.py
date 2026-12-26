"""How good are today's rules? `python -m engine.lab_right`

This isn't a search. It tries nothing new and no decision hangs on it: it only measures the two rules as they are, for the "How good is it?" part of the app.
Its numbers go into engine/exams.json under "how_good" (December 24, 2026).

What a year made: short term on S&P 500 members, 1999 to December 2026, the four periods of round seven in a row, the middle of 4 start days. Next to it the
  S&P 500 fund and a random picker, who owns every stock on the same list in equal parts. Long term is the whole program with its analysts and real company
  filings, which only goes back to 2010. Those results come from `python -m engine.lab_people program` and stand in PROGRESS.md.
How often a pick was right: a pick counts as right if the stock did better than the fund until the next monthly list. The same is counted for every stock on the
  list, because that is what a coin flip gets there. Months in which the rule waits in the fund have no picks. For long term only the Rider's half can be counted.

Companies that failed before 2024 are missing from the old prices. That flatters the rules, and the random picker just as much.

Measured again on December 26, 2026 with the right list of members (`lab_members.py`): short term 14.1% a year, not 15.8%, and the random picker 10.3%, not 12.1%. Long term 12.4%, not 13.3%, and
then 13.8% without one-time gains (`lab_once.py`), and 13.7% with the right prices from 2021 on (`history.before_dividends`). The fund made 13.0%. All of this is long term with S&P 500 companies only.
With the longer list that it really uses there are company reports since April 2012 (`lab_list.py`), and the comparison on the first page uses those."""
import json
import math
from datetime import date

import numpy as np

from . import config, lab
from . import lab_fresh as F
from . import lab_wide as W

FILED = (("2010-01-04", "2016-12-30", 42055, 45504, 41100, 47920), ("2017-01-03", "2020-11-10", 34168, 33615, 28567, 31156), ("2021-01-04", "2026-11-20", 47402, 40245, 34607, 44230))
# From $20,000: long term, the fund, the typical random picker, and long term without its two newest clues (`python -m engine.lab_people program`)


def picks(p, g, half, n):
    """The stocks of one month, chosen the same way as lab.one: the hottest industries first, then the most traded of the strongest tenth."""
    s = p["sig"][lab.TODAY[0], g]
    count = int(np.isfinite(s).sum())
    order = np.argsort(np.where(np.isfinite(s), -s, np.inf), kind="stable")[:min(max(n, int(np.ceil(.1 * count))), count)]
    out = [int(i) for i in p["hot"][g] if i >= 0][:half]
    for i in order[np.argsort(-p["size"][g][order], kind="mergesort")]:
        if len(out) < n and i not in out:
            out.append(int(i))
    return out


def main():
    mk = {k: W.market(k) for k in ("old", "new")} | {"US": F.market("US")}
    lists = dict(long=lambda k, size: W.places(mk[k]) <= size, short=lambda k, size: F.member_days(mk[k].syms, mk[k].days, k == "old") & mk[k].live)
    rule, half = dict(long=lab.TODAY, short=W.SHORT), dict(long=(5, 10), short=(3, 5))
    out = {}
    for k in ("short", "long"):
        right, coin, month = [], [], [[] for _ in lab.LATE]
        for n, which, a, b, size in F.PERIODS:
            m = mk[which]
            m.member = lists[k](which, size)
            for q, late in enumerate(lab.LATE):
                p = lab.prepare(m, late, a, b)
                month[q].append(np.stack([lab.run(p, [rule[k]])[0], p["fund"], lab.pool(p)]))
                for g in np.where(~p["gate"][lab.TODAY[6]])[0]:
                    on = p["size"][g] > 0
                    right += [bool(p["ret"][g, i] > p["fund"][g]) for i in picks(p, g, *half[k])]
                    coin.append((p["ret"][g, on] > p["fund"][g]).mean())
        year = [np.prod(1 + (x := np.concatenate(v, 1)), 1) ** (12 / x.shape[1]) - 1 for v in month]
        out[k] = dict(years="1999 to 2026", right=round(float(np.mean(right)), 3), coin=round(float(np.mean(coin)), 3), picks=len(right),
                      **{w: round(float(np.median([y[i] for y in year])), 3) for i, w in enumerate(("made", "fund", "random"))})
    days = sum((date.fromisoformat(b) - date.fromisoformat(a)).days for a, b, *_ in FILED)
    rider = {w: out["long"].pop(w) for w in ("made", "fund", "random")}
    out["long"] |= dict(filed="2010 to 2026", **{w: round(math.prod(x[i] / 20000 for x in FILED) ** (365.25 / days) - 1, 3) for i, w in enumerate(("made", "fund", "random", "without"), 2)})
    hk = json.loads(config.data_dir("lab_fresh.json").read_text())["hong_kong"]["200"]
    out["hong_kong"] = {k: round(float(np.median(hk[w]["money"]))) for k, w in (("short", "short term"), ("rider", "the Rider"), ("fund", "the fund"))}
    print("PAST-DATA TEST", json.dumps(out, indent=1), "\nThe Rider by itself, 1999 to 2026:", rider)
    config.data_dir("lab_right.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
