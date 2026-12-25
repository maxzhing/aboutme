"""The lab, nineteenth round: buy a special offer on the first good day. `python -m engine.lab_first`

THE PLAN, written down and committed before the prices of the days in between were looked at (December 25, 2026).

Why this one. The question is still: beat the fund by 5 to 10% a year with little to no luck. The only thing that passed fair tests are offers in which owners of fewer than 100 shares go first. But the tested
rule looks at the price on one single day, 5 trading days before the offer ends. If the stock costs too much on that day, the offer is lost, even if it was cheap enough a week before. A written promise
doesn't care on which day you buy. So this round looks every day, and buys on the first good one. More offers fit, so the lead of an account could grow without any new guess about prices.

WHAT I KNEW BEFORE. Rounds eleven and seventeen: buying on the first day after the paper brought 3.4% more than the fund for each offer, 5 trading days before the end 3.9% and 4.7%. I don't know what the
prices did in between, and for the 95 offers of round seventeen I don't know the early prices either. How the offers ended is known, and stands in the table.

WHICH OFFERS COUNT. Exactly the ones of rounds eleven and seventeen, with the same prices: 330 from the price files, 95 from the SEC's lists. Nothing is added or left out.

THE RULE, "first". Nothing is searched, it's one try.
  Look at each trading day, from the first one after the offer's paper to the one 5 trading days before the end, as the end was known then.
  Buy     on the first day on which the price with its cost is at least 3% below the expected price. On the last of these days 1% is enough, as before. The 3% are not new: the rule for offers that pay with
          shares asks for them (round sixteen). An early purchase has to bring more, because the money is away longer and more can happen until the end.
          The expected price is what the offer pays, as it was known on that morning. At least $5.50, as always.
  Then    everything goes on as in rounds eleven and seventeen: all shares are offered, sold in the market if they cost more than the offer can pay shortly before the end, sold if the offer is called off.
          The money is back 5 trading days after the end. Same costs, and the fund's result of the same days is taken off.
  If an offer was called off before the day of the purchase, it can't be bought. If it's called off later, the loss counts.

IT PASSES IF all of this is true
  1. The new part works by itself. That's every purchase that the old rule would have made on another day, or not at all: at least 40 of them, on average above 0 with a t of at least 2, still above 0
     without the 5 best, and at least 6 of 10 better than the fund. The ones from the SEC's lists alone are also above 0 on average.
  2. An account earns more with it. All offers that pay money and the swaps of round sixteen in one account of $5,000 or $20,000, with at most 10%, 25% or 50% of the money in one offer: the yearly lead since
     2001 is bigger than with the old rule in all six, and the one of the last 10 years in at least five of the six.
  3. It isn't bumpier: in each of the six the account is ahead of the fund in at least 4 of 5 years.

WHAT HAPPENS THEN. If it passes, the app says "buy on the first day on which it costs at most ...", and the third practice account does the same. If it fails, everything stays as it is.

ONLY FOR INFORMATION, none of it decides: the same two rules for stocks from $1 to $5.50, which this program may not buy, because the owner's broker doesn't sell them. If they bring much more, the owner should know
what that limit costs. And how often the 1% of the last day was needed.

A pass is still only a past-data test.

THE RESULT (one run, December 25, 2026): IT FAILED, because of part 2. The old rule stays.
The earlier purchases were fine by themselves: 155 of them, 4.5% more than the fund (t 7.7), 79% better than it, the worst 29% behind. Only 23 offers came that the old rule had missed, 9 of them in the last
10 years and 1 since 2023. For the other 132 the early day brought no more than the old one (+4.4% and +4.8%), and the money was away 23 trading days instead of 11.
So an account gained almost nothing. $5,000, at most a quarter in one offer: 8.3% a year ahead since 2001 instead of 8.0%, but 3.6% in the last 10 years instead of 4.9%. The four accounts with 10% or 25% and the
one with $20,000 and 50% were a little better since 2001, $5,000 with 50% wasn't, and all six were worse in the last 10 years. Its worst years were worse too (a market that falls has more time to spoil an offer).
So waiting for the last week isn't a gap in the rule. It's what makes it good.

For information: stocks from $1 to $5.50 had 25 offers with a price in the files, +7.0% on average, but with big swings (t 1.5, 72% won, the worst 53% behind). That's too few and too wild to say anything."""
import json

import numpy as np

from . import config, lab_lost as Z, lab_offers as L

MORE = .03                                                             # how much below the expected price it has to be before the last day
NEW, T, BEST, WON, YEARS, OFTEN = 40, 2, 5, .6, .8, 5
SIZES, PARTS = (5000, 20000), (.10, .25, .50)
CHEAP = 1.                                                             # for information only: the lowest price without the $5.50


def day(o, price, f, least=L.LEAST):
    """The first good day before the last one that counts, or None. price: what the stock cost on each day, nan where it isn't known."""
    days = f[0]
    after = lambda d: int(np.searchsorted(days, np.datetime64(d), "right"))
    aim = after(o["planned"] or o["ended"]) - 1 - L.LATE
    for b in range(after(o["filed"]), min(aim, after(o["stopped"]) if o["stopped"] else aim)):
        want = L.expected(o, days[b])
        if want and np.isfinite(price[b]) and price[b] >= least and price[b] * (1 + L.COST) <= want * (1 - MORE):
            return b


def files(o, p, f, first=True):
    """An offer whose stock is in the price files: (day bought, money back, price, result minus the fund, how it ended), or why it wasn't bought."""
    b = day(o, p[0], f, L.LEAST) if first else None
    x = L.follow(o, p, f, late=True, b=b)
    if isinstance(x, str):
        return x
    return x[0], min(int(np.searchsorted(f[0], np.datetime64(o["ended"]))) + L.BACK, len(f[0]) - 1), float(x[1]), float(x[2]), x[3]


def lists(o, close, f, first=True):
    """The same for an offer whose prices are from the SEC's lists."""
    return Z.follow(o, close, f, b=day(o, close, f) if first else None)


def both(offers, how):
    """{offer: what the old rule made of it}, {offer: what the new one makes of it}"""
    return tuple({o["accession"]: how(o, first) for o in offers} for first in (False, True))


def numbers(x, best=BEST):
    x = np.asarray(x, float)
    return dict(offers=len(x), mean=float(x.mean()), middle=float(np.median(x)), won=float((x > 0).mean()), worst=float(x.min()), t=L.t_of(x), rest=float(np.sort(x)[:-best].mean()) if len(x) > best else np.nan)


def verdict(new, listed, old, first):
    """new: results of the purchases that the old rule didn't make. listed: those of them that are from the SEC's lists. old, first: {(size, part): the account's lead in each year}"""
    v = numbers(new)
    ok = (v["offers"] >= NEW and v["mean"] > 0 and v["t"] >= T and v["rest"] > 0 and v["won"] >= WON and len(listed) > 0 and float(np.mean(listed)) > 0,
          all(first[k].mean() > old[k].mean() for k in old) and sum(first[k][-10:].mean() > old[k][-10:].mean() for k in old) >= OFTEN,
          all((first[k] > 0).mean() >= YEARS for k in first))
    return v | dict(parts=ok, passed=all(ok))


def main():
    f = L.fund()
    days, good = f[0], [o for o in L.table() if o["count"] == "yes"]
    px = L.prices(sorted({o["symbol"] for o in good if o["symbol"]}), days)
    use = [o for o in good if o["symbol"] in px and o["seen_price"] and L.fits(o, px[o["symbol"]], days)]
    close = Z.closes(days)
    lost = [o for o in Z.table() if o["accession"] in close and Z.fits(o, close[o["accession"]], days)]
    old, new = {}, {}
    for offers, how in ((use, lambda o, first: files(o, px[o["symbol"]], f, first)), (lost, lambda o, first: lists(o, close[o["accession"]], f, first))):
        a, b = both(offers, how)
        old |= a
        new |= b
    name, bought = {o["accession"]: o for o in use + lost}, lambda r: {k: x for k, x in r.items() if not isinstance(x, str)}
    o, n = bought(old), bought(new)
    print(f"{len(name)} offers with prices ({len(use)} from the files, {len(lost)} from the SEC's lists). The old rule bought {len(o)}, the new one {len(n)}.")
    fresh = {k: x for k, x in n.items() if k not in o or o[k][0] != x[0]}
    swaps = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4])) for v in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]
    years, year = range(L.ERAS[0][0], L.ERAS[-1][1] + 1), lambda x: (*x[:4], int(str(days[x[0]])[:4]))
    accounts = [{(size, part): Z.account([year(x) for x in r.values()] + swaps, size, part, years) for size in SIZES for part in PARTS} for r in (o, n)]
    listed = [x[3] for k, x in fresh.items() if k in {q["accession"] for q in lost}]
    v = verdict([x[3] for x in fresh.values()], listed, *accounts)
    print(f"\nTHE RULE: {'PASSED' if v['passed'] else 'failed'}. Parts {v['parts']}. New purchases: {v['offers']}, average {v['mean']:+.2%} over the fund (middle {v['middle']:+.2%}, t {v['t']:.1f}), {v['won']:.0%} better than it, "
          f"worst {v['worst']:+.1%}, without the {BEST} best {v['rest']:+.2%}. From the lists {len(listed)}, {np.mean(listed):+.2%}")
    for label, r in (("old rule", o), ("new rule", n), ("only bought by the new one", {k: x for k, x in n.items() if k not in o}), ("bought by both, on other days: old", {k: o[k] for k in fresh if k in o}),
                     ("bought by both, on other days: new", {k: n[k] for k in fresh if k in o}), ("only bought by the old one", {k: x for k, x in o.items() if k not in n})):
        if not r:
            continue
        s, y = numbers([x[3] for x in r.values()]), [int(str(days[x[0]])[:4]) for x in r.values()]
        print(f"   {label}: {s['offers']} offers, average {s['mean']:+.2%} (middle {s['middle']:+.2%}, t {s['t']:.1f}), {s['won']:.0%} won, worst {s['worst']:+.1%}. Last 10 years {sum(k > years[-1] - 10 for k in y)}, since 2023 {sum(k >= 2023 for k in y)}, "
              f"money away {np.mean([x[1] - x[0] for x in r.values()]):.0f} trading days")
        print("      ended:", {h: sum(x[4] == h for x in r.values()) for h in ("paid", "sold in the market", "called off")}, "by period:",
              " / ".join(f"{np.mean([x[3] for x, k in zip(r.values(), y) if a <= k <= b]):+.2%} ({sum(a <= k <= b for k in y)})" if any(a <= k <= b for k in y) else "none" for a, b in L.ERAS))
    for k in accounts[0]:
        print(f"   ${k[0]:>6,} at most {k[1]:.0%}: " + "  ".join(f"{label} {x.mean():+.2%} a year, last 10 years {x[-10:].mean():+.2%}, since 2023 {x[-4:].mean():+.2%}, ahead in {(x > 0).sum()} of {len(x)}, worst {x.min():+.1%}"
                                                               for label, x in (("old", accounts[0][k]), ("| new", accounts[1][k]))))
    save = dict(verdict=v, accounts=[dict(size=k[0], part=k[1], old=accounts[0][k].tolist(), new=accounts[1][k].tolist()) for k in accounts[0]],
                each=[dict(company=name[k]["company"], filed=name[k]["filed"], old=o.get(k), new=n.get(k)) for k in name if k in o or k in n])
    least, L.LEAST = L.LEAST, CHEAP                                    # for information only
    try:
        a, b = both([q for q in use], lambda q, first: files(q, px[q["symbol"]], f, first))
    finally:
        L.LEAST = least
    print("\nFor information, stocks from $1 to $5.50 (only the ones in the price files):")
    for label, r in (("old rule", a), ("new rule", b)):
        x = {k: v for k, v in bought(r).items() if v[2] < least}
        s, y = numbers([v[3] for v in x.values()]), [int(str(days[v[0]])[:4]) for v in x.values()]
        print(f"   {label}: {s['offers']} offers, average {s['mean']:+.2%} (middle {s['middle']:+.2%}, t {s['t']:.1f}), {s['won']:.0%} won, worst {s['worst']:+.1%}. Last 10 years {sum(k > years[-1] - 10 for k in y)}, since 2023 {sum(k >= 2023 for k in y)}")
        save[f"cheap, {label}"] = s
    json.dump(save, open(config.data_dir("lab") / "first.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
