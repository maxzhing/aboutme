"""The lab, twenty-sixth round: what the broker takes. `python -m engine.lab_fee`

THE PLAN, written down and committed before the rule was run (December 25, 2026).

Why this one. The special offers are the only thing that passed fair tests. But all of those tests left out one cost: what a broker takes for handing the shares in. Some take nothing. The price list of one large broker says $38
for each voluntary reorganization, tender offers by name, and another one takes $100. The app told its owner to ask for it, and never said how much is too much. That's no small thing. 99 shares in an offer of money brought $142
more than the fund on average, and in the middle case only $53.

WHAT I SAW BEFORE THIS PLAN. What a fee of $38 does if the rule doesn't look at it. That's only arithmetic on results that were known. The lead a year since 2001 | in the last 10 years:
  half of the money in each offer     without a fee       with $38
  $1,000                              +16.6% | +10.3%     -18.8% | -16.7%
  $5,000                              +13.5% |  +8.0%      +6.1% |  +2.4%
  $20,000                              +6.7% |  +4.5%      +4.8% |  +3.1%
How the rule below does, I haven't looked at.

THE RULE (one try, no number is chosen). The fee is a part of the price: it's divided by the number of shares, and added to what each share costs. Everything else stays as it is. So an offer of money is still bought only if a
share, with its costs and its part of the fee, is at least 1% below what the offer should pay (`lab_guess.py`), and a swap only if it still gives at least $103 for every $100 (`lab_swaps.py`). With few shares the fee weighs more, so a
small account leaves more offers out. The fee is taken off whenever the shares were handed in, also if the company called its offer off later. Whoever sells in the market pays none.

WHICH OFFERS. The 239 offers of money and the 26 swaps that the rules bought from 2001 to 2026, with the prices and results of rounds eleven to twenty-four. Nothing is added or left out.

IT PASSES IF, with a fee of $38 and at most half of the money in one offer, all of this is true for accounts of $1,000, $2,500, $5,000, $10,000 and $20,000, starting fresh each year:
  1. it makes at least as much as the rule that doesn't look at the fee, since 2001 and in the last 10 years, and
  2. on average it isn't behind the fund, since 2001 and in the last 10 years, and
  3. it's ahead of the fund in at least 3 of 4 of the years in which it did something.

WHAT HAPPENS THEN. If it passes, the app says for each offer how high the fee may be, and whoever writes their fee down is told to leave an offer when the fee eats the gain. If it fails, the app only warns, and says what a fee did to
the lead. Either way the table in the app shows the lead with a fee too. The third practice account stays as it is, without a fee, and says so.

ONLY FOR INFORMATION: other fees, other parts, the years since 2023, and how many offers are left.

A pass is still only a past-data test.

THE RESULT (December 25, 2026, one run, nothing changed afterwards). IT FAILED, parts 1 and 3. The lead a year with $38 for each offer and at most half of the money in one, since 2001 | in the last 10 years:
              without looking at the fee     with the rule      ahead in       offers a year (last 10 years)
  $1,000          -19.1% | -17.1%            +2.0% | +1.0%      13 of 18       0.7 instead of 7.3
  $2,500           +1.8% |  -1.0%            +6.2% | +2.6%      20 of 24       3.0
  $5,000           +6.0% |  +2.3%            +7.0% | +3.0%      19 of 24       3.8
  $10,000          +6.3% |  +3.1%            +6.2% | +2.6%      20 of 25       4.2
  $20,000          +4.7% |  +3.1%            +4.6% | +2.5%      21 of 25       4.7
It was never behind the fund on average (part 2), and it saves small accounts from a big loss. But with $10,000 and more it made less than simply taking part in everything, because the offers that it leaves out brought more than
they should have. And with $1,000 it was ahead in only 13 of 18 years. So the rule isn't built in.

WHAT STAYS. The fee itself. Without one, $5,000 with half in each offer made 8.0% a year more than the fund in the last 10 years. With $38 for each offer it's 2.3%, and with $1,000 or less nothing is left of the lead. The app says so
now next to every offer, and its table shows the lead with a fee."""
import json

import numpy as np

from . import config, lab_guess as G, lab_missed as M, lab_offers as L, lab_swaps as W, lab_tax as X

FEES, SIZES, PARTS = (0, 25, 38, 50, 100), (500, 1000, 2500, 5000, 10000, 20000), (.10, .25, .50, 1.0)
FEE, PART, YEARS, LAST, RECENT = 38, .50, .75, 10, 4
SPAN = range(L.ERAS[0][0], L.ERAS[-1][1] + 1)


def rows():
    """Every old offer that the rules bought: (day bought, money back, price, lead, year, what $1 should become, the least that it has to become, handed in)"""
    each = lambda name: json.load(open(config.data_dir("lab") / f"{name}.json"))
    papers, out = {o["accession"]: o for o in L.table() + L.table(M.TABLE)}, []
    for x in each("guess")["each"] + each("missed")["each"]:
        if x["accession"] not in X.FREE:                                 # Canada keeps a part of these, so nobody should buy them
            should = G.guess(papers[x["accession"]], np.datetime64(x["bought"]), x["price"]) / (x["price"] * (1 + L.COST))
            out.append((*x["days"], x["price"], x["lead"], int(x["bought"][:4]), should, 1 / (1 - L.EDGE), x["how"] != "sold in the market"))
    out += [(*x["days"], x["price"], x["lead"], int(x["bought"][:4]), x["worth"], 1 + W.EDGE, x["how"] == "swapped") for x in each("swaps")["the rule"]["each"]]
    return sorted(out)


def account(r, start, part, fee, look=True, years=SPAN):
    """(the lead over the fund in each year, the offers it took part in each year). look: whether the rule knows about the fee. The rest is `account` of lab_lost.py."""
    busy, lead, took = [], dict.fromkeys(years, 0.), dict.fromkeys(years, 0)
    for b, back, price, x, year, should, least, handed in r:
        busy = [(d, usd) for d, usd in busy if d > b]
        each = price * (1 + L.COST)
        n = min(L.SHARES, int(min(part * start, start - sum(u for _, u in busy)) / each))
        if not n or look and should / (1 + fee / (n * each)) < least - 1e-9:
            continue
        busy.append((back, n * each))
        lead[year] += (n * each * x - fee * handed) / start
        took[year] += 1
    return np.array(list(lead.values())), np.array(list(took.values()))


def ahead(lead, took):
    """In how many of the years in which it did something it was ahead of the fund"""
    return int((lead[took > 0] > 0).sum()), int((took > 0).sum())


def verdict(r):
    parts = [True] * 3
    for start in SIZES[1:]:
        (v, n), (blind, _) = account(r, start, PART, FEE), account(r, start, PART, FEE, look=False)
        won, of = ahead(v, n)
        parts[0] &= bool(v.mean() >= blind.mean() - 1e-12 and v[-LAST:].mean() >= blind[-LAST:].mean() - 1e-12)
        parts[1] &= bool(v.mean() >= 0 and v[-LAST:].mean() >= 0)
        parts[2] &= won >= YEARS * of
    return dict(parts=parts, passed=all(parts))


def main():
    r = rows()
    v = verdict(r)
    print(f"{len(r)} offers, {sum(x[7] for x in r)} of them handed in. {'PASSED' if v['passed'] else 'failed'}, parts {v['parts']}")
    out = []
    for fee in FEES:
        print(f"\nA fee of ${fee}. The lead a year since 2001 | in the last {LAST} years | since 2023, the years ahead, and the offers a year in the last {LAST} years")
        for start in SIZES:
            for part in PARTS:
                (x, n), (blind, _) = account(r, start, part, fee), account(r, start, part, fee, look=False)
                won, of = ahead(x, n)
                out.append([fee, start, part, x.mean(), x[-LAST:].mean(), x[-RECENT:].mean(), won, of, n[-LAST:].mean(), x.min(), blind.mean(), blind[-LAST:].mean()])
                print(f"   ${start:>6,} at most {part:>4.0%}: {x.mean():+.1%} | {x[-LAST:].mean():+.1%} | {x[-RECENT:].mean():+.1%}, ahead in {won} of {of}, {n[-LAST:].mean():.1f} offers, worst year {x.min():+.1%}"
                      + (f" (without looking at the fee {blind.mean():+.1%} | {blind[-LAST:].mean():+.1%})" if fee else ""))
    json.dump(dict(verdict=v, table=out), open(config.data_dir("lab") / "fee.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
