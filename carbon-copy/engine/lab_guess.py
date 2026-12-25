"""The lab, twenty-first round: a better guess of what the company will pay. `python -m engine.lab_guess`

THE PLAN, written down and committed before the results of these offers were looked at (December 25, 2026).

Why this one. The special offers are the only thing that passed fair tests, but since 2023 only six that pay money were worth buying. I looked at all 105 that ended since then. Nothing was missed: most shares aren't
traded or cost too little. But 15 were called too expensive, because the stock cost more than the middle of the company's price range, and in most of those the company then paid close to the top of its range.
That's no accident. In an offer with a range every owner says which price they want, and nobody asks for less than the stock costs in the market. So the final price can hardly be below the market price. The old
guess, the middle of the range, ignores that: if the range is $52 to $60 and the stock costs $58, it says $56.

THE NEW GUESS. The final price lies between what the stock costs now and the most the company can pay. The best guess without knowing more is the middle between these two. If the stock costs less than the lowest
price of the range, the lowest price takes its place, and that's the old guess. For one fixed price and for funds nothing changes. So the new rule buys everything that the old one buys, and more. Nothing is
searched, no number is chosen, it's one try.

WHAT I KNEW BEFORE. The offers that ended since 2023: for the 15 I saw the price 5 trading days before the end and what was paid. They gave me the idea, so they can't be its exam. From round eleven I know that all 168
offers that were too expensive for the old rule were 0.7% better than the fund on average. I counted how many the new guess adds: 84, of them 78 that were bought before 2023. How these went I haven't looked at.

WHICH OFFERS COUNT. The ones of rounds eleven and seventeen, with the same prices: 330 from the price files, 95 from the SEC's lists. Nothing is added or left out.

THE RULE. Buy 5 trading days before the end, as the end was known then, if the price with its cost is at least 1% below the new guess. At least $5.50. Everything else is as in rounds eleven and seventeen: at most 99
shares, all of them are offered at whatever price the company picks, sold in the market if the stock costs more than the offer can pay 3 trading days before the end, sold if the offer is called off. The money is back
5 trading days after the end. Same costs, and the fund's result of the same days is taken off.

IT PASSES IF all of this is true
  1. The new part works by itself. That's the offers that only the new guess buys, bought before 2023: at least 40 of them, on average above 0 with a t of at least 2, still above 0 without the 5 best, and at least 6
     of 10 better than the fund.
  2. An account earns more with it. All offers that pay money and the swaps of round sixteen in one account of $5,000 or $20,000, with at most 10%, 25% or 50% of the money in one offer: the yearly lead from 2001 to 2022
     is bigger than with the old rule in all six, and the one from 2013 to 2022 in at least five of the six.
  3. It isn't bumpier: from 2001 to 2022 each of the six is ahead of the fund in at least 4 of 5 years.

WHAT HAPPENS THEN. If it passes, the lookout and the third practice account use the new guess, and the app names the higher price at which such an offer is still worth buying. If it fails, everything stays as it is.

ONLY FOR INFORMATION, none of it decides: the offers since 2023, the accounts until 2026, and how the new ones went by how far below the top of the range the stock was.

A pass is still only a past-data test.

THE RESULT (one run, December 25, 2026): IT PASSED, all three parts.
  1. 78 offers that only the new guess buys, before 2023: 2.1% better than the fund on average (t 4.9, the middle one +2.3%), 76% of them were ahead of it, and without the 5 best it's still +1.6%. The worst was 10.9%
     behind (Malibu Boats, 2015). All 78 were paid.
  2. In all six accounts the lead got bigger, from 2001 to 2022 and also from 2013 to 2022.
  3. Each of the six was ahead of the fund in 21 of the 22 years.
The idea behind it holds: in 86% of all 84 new offers the company paid at least the market price, and in half of them the very top of its range. I checked every one of the 84 by eye.

WHAT IT DOESN'T DO. It doesn't bring back the good years. Of the offers since 2023 the new guess buys 6 more, and they ended 0.2% behind the fund on average. The offers of money since then, 12 in all, made as much
as the fund. The whole lead of the last four years comes from a few swaps.

CORRECTED AFTERWARDS, on the same day (engine/lab_tax.py). Canada keeps a part of the money when a Canadian company buys back its shares, and I hadn't counted that. Two of the 78 are hit, Magna (2007) and Algoma
(2022). The program leaves such offers out now. Without them it's 76 offers, +2.2% on average, 78% ahead of the fund, t 5.0, and all three parts still pass."""
import json

import numpy as np

from . import config, lab_first as F, lab_lost as Z, lab_offers as L

EXAM = 2022                                                            # the last year of the exam. I had seen what came later
NEW, T, BEST, WON, YEARS, OFTEN = 40, 2, 5, .6, .8, 5
SIZES, PARTS = (5000, 20000), (.10, .25, .50)
PLACES = (0, .04, .08, 1)                                              # for information: how far below the top of the range


def guess(o, day, price):
    """What the company will probably pay: the middle between the most it can pay and what the stock costs now, or the least it can pay if the stock costs less."""
    low, high = L.terms(o, day)
    return (max(low, price) + high) / 2 if low else None


def who(o, day, price):
    """"old": the old rule buys at this price. "new": only the new guess does. None: neither."""
    cost, old = price * (1 + L.COST), L.expected(o, day)
    if old is None:
        return None
    return "old" if cost <= old * (1 - L.EDGE) else "new" if cost <= guess(o, day, price) * (1 - L.EDGE) else None


def follow(o, p, f):
    """What the new rule makes of an offer whose stock is in the price files, like `follow` of round eleven."""
    x = L.follow(o, p, f, late=True, edge=None)
    return x if isinstance(x, str) or who(o, f[0][x[0]], x[1]) else "too expensive"


def bought(f):
    """[(offer, "old" or "new", day bought, money back, price, result minus the fund, how it ended, how far below the top of the range)]"""
    days, good, out = f[0], [o for o in L.table() if o["count"] == "yes"], []
    px, close = L.prices(sorted({o["symbol"] for o in good if o["symbol"]}), days), Z.closes(days)
    for o in good:
        if o["symbol"] in px and o["seen_price"] and L.fits(o, px[o["symbol"]], days):
            x = follow(o, px[o["symbol"]], f)
            if not isinstance(x, str):
                out.append((o, who(o, days[x[0]], x[1]), int(x[0]), min(int(np.searchsorted(days, np.datetime64(o["ended"]))) + L.BACK, len(days) - 1), float(x[1]), float(x[2]), x[3], 1 - float(x[1]) / L.terms(o, days[x[0]])[1]))
    for o in Z.table():
        if o["accession"] in close and Z.fits(o, close[o["accession"]], days):
            x = Z.follow(o, close[o["accession"]], f, edge=None)
            if not isinstance(x, str) and (w := who(o, days[x[0]], x[2])):
                out.append((o, w, x[0], x[1], x[2], x[3], x[4], 1 - x[2] / L.terms(o, days[x[0]])[1]))
    return out


def verdict(new, old, both):
    """new: results of the offers that only the new guess buys, before 2023. old, both: {(size, part): the account's lead in each year from 2001 to 2022}"""
    v = F.numbers(new, BEST)
    ok = (v["offers"] >= NEW and v["mean"] > 0 and v["t"] >= T and v["rest"] > 0 and v["won"] >= WON,
          all(both[k].mean() > old[k].mean() for k in old) and sum(both[k][-10:].mean() > old[k][-10:].mean() for k in old) >= OFTEN,
          all((both[k] > 0).mean() >= YEARS for k in both))
    return v | dict(parts=ok, passed=all(ok))


def main():
    f = L.fund()
    days, r = f[0], bought(f)
    year = lambda x: int(str(days[x[2]])[:4])
    swaps = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4])) for v in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]
    row, first = lambda x: (x[2], x[3], x[4], x[5], year(x)), L.ERAS[0][0]
    accounts = [{(size, part): Z.account([row(x) for x in r if x[1] in kinds] + swaps, size, part, range(first, L.ERAS[-1][1] + 1)) for size in SIZES for part in PARTS} for kinds in (("old",), ("old", "new"))]
    n = EXAM - first + 1
    exam = [x for x in r if x[1] == "new" and year(x) <= EXAM]
    v = verdict([x[5] for x in exam], *({k: x[:n] for k, x in a.items()} for a in accounts))
    print(f"The old rule buys {sum(x[1] == 'old' for x in r)} offers, the new guess adds {sum(x[1] == 'new' for x in r)}, {len(exam)} of them before {EXAM + 1}.")
    print(f"\nTHE RULE: {'PASSED' if v['passed'] else 'failed'}. Parts {v['parts']}")
    for label, x in (("only the new guess, before 2023", exam), ("only the new guess, since 2023", [x for x in r if x[1] == "new" and year(x) > EXAM]), ("the old rule, all years", [x for x in r if x[1] == "old"]),
                     ("both together, all years", r)) + tuple((f"only the new guess, {a} to {b}", [x for x in exam if a <= year(x) <= b]) for a, b in L.ERAS) + tuple(
                     (f"only the new guess, before 2023, {a:.0%} to {b:.0%} below the top", [x for x in exam if a <= x[7] < b]) for a, b in zip(PLACES, PLACES[1:])):
        if x:
            s = F.numbers([q[5] for q in x], BEST)
            print(f"   {label}: {s['offers']} offers, average {s['mean']:+.2%} over the fund (middle {s['middle']:+.2%}, t {s['t']:.1f}), {s['won']:.0%} better than it, worst {s['worst']:+.1%}, without the {BEST} best {s['rest']:+.2%}. "
                  f"Ended {({h: sum(q[6] == h for q in x) for h in ('paid', 'sold in the market', 'called off')})}")
    for k in accounts[0]:
        for label, cut in ((f"{first} to {EXAM}", slice(0, n)), ("for information, until 2026", slice(None))):
            print(f"   ${k[0]:>6,} at most {k[1]:.0%}, {label}: " + "  ".join(f"{name} {x.mean():+.2%} a year, last 10 of these years {x[-10:].mean():+.2%}, ahead in {(x > 0).sum()} of {len(x)}, worst {x.min():+.1%}"
                                                                             + (f", since 2023 {x[-4:].mean():+.2%}" if cut.stop is None else "") for name, x in (("old", accounts[0][k][cut]), ("| new", accounts[1][k][cut]))))
    json.dump(dict(verdict=v, accounts=[dict(size=k[0], part=k[1], old=accounts[0][k].tolist(), new=accounts[1][k].tolist()) for k in accounts[0]],
                   each=[dict(company=x[0]["company"], accession=x[0]["accession"], who=x[1], bought=str(days[x[2]]), days=(x[2], x[3]), price=x[4], lead=x[5], how=x[6], below=x[7]) for x in r]),
              open(config.data_dir("lab") / "guess.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
