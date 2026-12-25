"""The lab, twentieth round: more than 99 shares, when the company picks the price from a range. `python -m engine.lab_more`

THE PLAN, written down and committed before anybody looked up how many of the offered shares each company took (December 25, 2026).

Why this one. The special offers are the only thing that passed fair tests, but only 99 shares go first. So the lead is a number of dollars, and it gets smaller as a part of the money when the account
grows: with half of the money in one offer it was 11.6% a year for $5,000 and 5.6% for $20,000. Whoever has 100 shares or more isn't first any more. If too many want to sell, everybody gets only a part bought.
How big that part is depends on the kind of offer:
  One fixed price above the market price: nearly everybody wants to sell, so only a small part is bought. That's where going first is worth the most.
  A range ("we pay $10 to $12"): every owner says which price they want, and the company takes the lowest price at which it gets as many shares as it wants. Whoever asked for more isn't bought at all. So the ones
  who said "whatever price you pick" should get nearly all of their shares bought. If that's right, a bigger account can use these offers fully, and the 99 shares don't limit it.
It's about half of the offers: 71 of the 156 that rounds eleven and seventeen bought.

WHAT I KNEW BEFORE. The two rounds: which offers were bought, at which price, what they paid, and that the ones with a range brought less than the others. I don't know which part of the shares was bought, nor what
the stocks cost afterwards.

THE RULE, "more". Nothing is searched, it's one try.
  Which   Offers with a range. The rule of rounds eleven and seventeen decides whether and when to buy, as before.
  How many  If the money for one offer (10%, 25% or 50% of the account) buys at least 200 shares, it buys as many as it can, offers all of them at whatever price the company picks, and isn't first any more.
          Otherwise it's 99 at most, as before. 200, because a share without the right to go first may bring only half as much, and below that it isn't worth it.
  Then    The company buys the part of them that its last papers name. The others come back, and are sold on the 5th trading day after the end, the day on which the money for the first part arrives.
          Prices in the files are that day's average, on the SEC's lists the closing price of that day, or of the next day on the list, at most 10 trading days later. Same costs as always.
  Offers that are sold in the market before the end, or called off, end for these shares like for the first 99.
  One fixed price and funds: 99 shares, as before. Swaps too.

HOW IT'S READ. The part comes from the company's last papers about the offer: a proration factor, or that all offered shares were bought. If they don't say it, the offer counts as missing, and the account stays at 99
shares there. The table (engine/lab_more.csv) is committed before the first run.

IT PASSES IF all of this is true
  1. A share without the right to go first is worth buying: over all offers with a range where the part is known (at least 40), its result over the fund is above 0 on average with a t of at least 2, still above 0
     without the 5 best, better than the fund in at least 6 of 10, and on average at least half of what a share that goes first brought in the same offers.
  2. A bigger account earns more with it. All offers and swaps in one account of $20,000 or $50,000, with at most 10%, 25% or 50% of the money in one offer: the yearly lead since 2001 is bigger than with 99
     shares in all six, and the one of the last 10 years in at least five of the six.
  3. It isn't bumpier: in each of the six the account is ahead of the fund in at least 4 of 5 years.

WHAT HAPPENS THEN. If it passes, the app says for such offers that more than 99 shares are fine and what that changes, and the third practice account does the same once it's worth it. If it fails, it stays at 99.

ONLY FOR INFORMATION, none of it decides: the same for $5,000 and $10,000. An account that keeps what it earns.

A pass is still only a past-data test.

THE RESULT (one run, December 25, 2026): IT FAILED, in all three parts. It stays at 99 shares.
The idea was half right: the companies did take a big part, 80% in the middle offer, and everything in 14 of 66. But the average is 71%, in 3 of 10 offers it was less than half, and in one it was 6%. A share
that comes back is sold for 5% less than the company paid, on average. By itself it ended 0.8% behind the fund.
So a share without the right to go first beat the fund by 1.4% on average (t 2.1, 60% better than it), one with it by 3.7%. Less than half, so part 1 failed. It also got worse: +4.1% from 2001 to 2008, +1.4% until 2017,
and -0.7% since 2018.
Bigger accounts earned a little more since 2001 in all six cases ($20,000 with half in one offer: 6.0% a year ahead instead of 5.6%), but in the last 10 years less in five of six (2.9% instead of 3.9%), and their worst
years got much worse (13.6% behind the fund instead of 3.5%).
So the right to go first is what makes these offers good. For three offers the files have no price afterwards (Quest Software, MDS, AuRico Gold). They count as missing and stayed at 99 shares."""
import csv
import json

import numpy as np

from . import config, lab_lost as Z, lab_offers as L

TABLE = config.ROOT / "engine" / "lab_more.csv"
MANY, KNOWN, T, BEST, WON, HALF, YEARS, OFTEN = 200, 40, 2, 5, .6, .5, .8, 5
SIZES, SMALLER, PARTS = (20000, 50000), (5000, 10000), (.10, .25, .50)


def table():
    """{offer: the part of the shares that was bought from somebody who isn't first}. Only the ones whose papers say it."""
    return {r["accession"]: float(r["part"]) for r in csv.DictReader(open(TABLE)) if r["part"]}


def second(first, paid, after, cost, part):
    """The result of a share that isn't first, from the result of one that is: the part that wasn't bought is sold in the market instead."""
    return first - (1 - part) * (paid - after * (1 - L.COST)) / cost


def account(r, start, part, years, more=True):
    """The lead over the fund in each year, like in round seventeen. r: (day bought, money back, price, result of a share that goes first, year, result of one that doesn't or None)"""
    busy, lead = [], dict.fromkeys(years, 0.)
    for b, back, price, x, year, y in sorted(r, key=lambda v: v[:5]):
        busy = [(d, usd) for d, usd in busy if d > b]
        each = price * (1 + L.COST)
        can = int(min(part * start, start - sum(u for _, u in busy)) / each)
        many = more and y is not None and can >= MANY
        usd = (can if many else min(L.SHARES, can)) * each
        busy.append((back, usd))
        lead[year] += usd * (y if many else x) / start
    return np.array(list(lead.values()))


def numbers(x):
    x = np.asarray(x, float)
    return dict(offers=len(x), mean=float(x.mean()), middle=float(np.median(x)), won=float((x > 0).mean()), worst=float(x.min()), t=L.t_of(x), rest=float(np.sort(x)[:-BEST].mean()) if len(x) > BEST else np.nan)


def verdict(first, not_first, old, new):
    """first, not_first: results of the same offers for a share that goes first and one that doesn't. old, new: {(size, part): the account's lead in each year}"""
    v = numbers(not_first)
    ok = (v["offers"] >= KNOWN and v["mean"] > 0 and v["t"] >= T and v["rest"] > 0 and v["won"] >= WON and v["mean"] >= HALF * float(np.mean(first)),
          all(new[k].mean() > old[k].mean() for k in old) and sum(new[k][-10:].mean() > old[k][-10:].mean() for k in old) >= OFTEN,
          all((new[k] > 0).mean() >= YEARS for k in new))
    return v | dict(parts=ok, passed=all(ok))


def bought(f):
    """Every offer that rounds eleven and seventeen bought: [(offer, day bought, money back, price, result, how it ended, what a share cost on the day the money is back)]"""
    days, out = f[0], []
    good = [o for o in L.table() if o["count"] == "yes"]
    px = L.prices(sorted({o["symbol"] for o in good if o["symbol"]}), days)
    for o in good:
        if o["symbol"] in px and o["seen_price"] and L.fits(o, px[o["symbol"]], days):
            x = L.follow(o, px[o["symbol"]], f, late=True)
            if not isinstance(x, str):
                back = min(int(np.searchsorted(days, np.datetime64(o["ended"]))) + L.BACK, len(days) - 1)
                avg, shares = px[o["symbol"]][0], px[o["symbol"]][3]
                out.append((o, int(x[0]), back, float(x[1]), float(x[2]), x[3], float(avg[back] * shares[x[0]] / shares[back])))
    close = Z.closes(days)
    for o in Z.table():
        if o["accession"] in close and Z.fits(o, close[o["accession"]], days):
            c = close[o["accession"]]
            x = Z.follow(o, c, f)
            if not isinstance(x, str):
                late = next((c[k] for k in range(x[1], min(x[1] + Z.SOON, len(days))) if np.isfinite(c[k])), np.nan)
                out.append((o, x[0], x[1], x[2], x[3], x[4], float(late)))
    return out


def main():
    f, parts = L.fund(), table()
    days, rows, one, two, why = f[0], [], [], [], []
    for o, b, back, price, x, how, after in bought(f):
        y = None
        if o["kind"] == "range":
            if how != "paid":
                y = x
            elif o["accession"] in parts and (np.isfinite(after) or parts[o["accession"]] == 1):
                y = second(x, o["paid"], after if np.isfinite(after) else 0., price * (1 + L.COST), parts[o["accession"]])
            else:
                why.append((o["company"], o["filed"], "no price afterwards" if o["accession"] in parts else "part unknown"))
            if y is not None:
                one.append(x)
                two.append((o["company"], str(days[b]), price, x, parts.get(o["accession"], 1.), y, how))
        rows.append((b, back, price, x, int(str(days[b])[:4]), y))
    swaps = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4]), None) for v in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]
    years = range(L.ERAS[0][0], L.ERAS[-1][1] + 1)
    old, new = ({(s, p): account(rows + swaps, s, p, years, more) for s in SIZES + SMALLER for p in PARTS} for more in (False, True))
    big = lambda a: {k: x for k, x in a.items() if k[0] in SIZES}
    v, w = verdict(one, [r[5] for r in two], big(old), big(new)), numbers(one)
    print(f"{len(rows)} offers bought, {len(two) + len(why)} with a range, the part is known for {len(two)}. Missing: {why}")
    print(f"\nTHE RULE: {'PASSED' if v['passed'] else 'failed'}. Parts {v['parts']}")
    for label, n in (("a share that goes first", w), ("one that doesn't", v)):
        print(f"   {label}: average {n['mean']:+.2%} over the fund (middle {n['middle']:+.2%}, t {n['t']:.1f}), {n['won']:.0%} better than it, worst {n['worst']:+.1%}, without the {BEST} best {n['rest']:+.2%}")
    q = np.array([r[4] for r in two if r[6] == "paid"])
    print(f"   part that was bought: middle {np.median(q):.0%}, average {q.mean():.0%}, everything in {(q == 1).mean():.0%} of the offers, less than half in {(q < .5).mean():.0%}")
    for a, b in L.ERAS:
        x = [r[5] for r in two if a <= int(r[1][:4]) <= b]
        print(f"   {a} to {b}: {len(x)} offers, {np.mean(x):+.2%}" if x else f"   {a} to {b}: none")
    for k in old:
        print(f"   ${k[0]:>6,} at most {k[1]:.0%}: " + "  ".join(f"{label} {x.mean():+.2%} a year, last 10 years {x[-10:].mean():+.2%}, since 2023 {x[-4:].mean():+.2%}, ahead in {(x > 0).sum()} of {len(x)}, worst {x.min():+.1%}"
                                                               for label, x in (("99 shares", old[k]), ("| more", new[k]))) + ("" if k[0] in SIZES else "   (for information)"))
    json.dump(dict(verdict=v, first=w, each=two, missing=why, accounts=[dict(size=k[0], part=k[1], old=old[k].tolist(), new=new[k].tolist()) for k in old]), open(config.data_dir("lab") / "more.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
