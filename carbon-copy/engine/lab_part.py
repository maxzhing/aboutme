"""The lab, twenty-third round: funds that buy back a part of their own shares. `python -m engine.lab_part`

THE PLAN, written down and committed before any share price of these offers was looked up (December 25, 2026).

Why this one. The question is still: beat the fund by 5 to 10% a year with little to no luck. What passed fair tests so far are written promises to owners of fewer than 100 shares, and 99 shares are little money.
This round looks at promises that aren't limited to 99 shares. Some funds are traded like a stock, and their shares often cost 5 to 15% less than what the fund owns for each share. Now and then such a fund offers to
buy back a part of its shares for almost the full value, 98% for example. Whoever hands shares in gets the higher price, but only for a part of them if too many are handed in. The rest comes back and is worth
less again. So the question is if the part that is bought brings more than the rest loses.

WHAT I KNEW BEFORE. Rounds eleven and seventeen bought 44 offers of funds that let small owners go first, and they were 5.8% better than the S&P 500 fund on average. That gave me the idea. For this round I read all
papers of each offer, so I know which part of the shares was bought and what was paid. Of the shares' prices I know only what the papers name: the one before the start, and in one report the price 11 days after the end
(Aberdeen Emerging Markets, June 2018). What the shares cost shortly before and after the ends, and so what the rule would have made, I don't know.

WHICH OFFERS COUNT. I looked through all papers of this kind (SC TO-I) from 2001 to 2026 for funds that are traded on an exchange and offer cash for a part of their shares: 240 offers.
  59 let small owners go first. They belong to round eleven.
  44 more are out: 13 pay with the fund's own investments instead of cash, 11 are for shares below $5.50, 6 are for less than 10% of the shares, 4 are for preferred shares, 4 were handed in twice, 3 let small owners go
     first (seen only now), and 3 are for shares that aren't traded.
  137 count (engine/lab_part.csv). Every number in the table was compared with the papers by a program, and what it didn't find I looked up by eye.
Prices come from our files for 99 of them. 28 are of funds that are gone and ended after May 2008, so the SEC's lists of undelivered shares have closing prices for them, like in round seventeen. 10 are older and have none.

THE GUESS. Two numbers from the first paper decide.
  more    how much more the fund pays than its shares cost: its part of the value of one share, divided by the share price that the paper names (if it names none, our closing price of the same day), minus 1.
  bought  the part of my shares that will probably be bought: the part of all shares that the fund wants, divided by 60%, and never more than all. So I expect that owners hand in 60% of all shares.
The guess is: bought x more - (1 - bought) x 2% - 0.3%. The 2% is what I expect the rest to lose, and the 0.3% are the costs of one purchase and one sale (0.15% each, like in round thirteen, because these shares are
traded less than big stocks).
The 60% isn't a blind choice. I had read how many shares were handed in, mostly 35 to 73%. The 2% is a guess from general knowledge.

THE RULE. Nothing is searched, it's one try.
  Buy     if the guess is at least 1%, like in rounds eleven, seventeen and twenty-one. 5 trading days before the end, as the end was known then, at the day's average price, at least $5.50. Not limited to 99 shares.
  Hand in all shares. The part that the fund bought brings the price it paid. The rest is sold 5 trading days after the end, at that day's average price.
          If the offer is called off, all shares are sold on the first trading day after that was known.
Dividends count, a fee of $25 for each account counts as 1% (3 offers have one), and the money is back 5 trading days after the end. The result of the S&P 500 fund in the same days is taken off.
For the funds that are gone, closing prices take the place of the average, the nearest day counts if a day isn't on the list (like in round seventeen), and their dividends are unknown and don't count.
An offer is missing if there is no price in time, if its result isn't known, or if our price is more than 3% away from the one that the paper names. Where the paper names none, "more" has to be between -10% and +40%.

From the papers' numbers alone I know that 28 offers with prices in our files will be bought, and 8 of the funds that are gone. For 40 more it depends on the price of the first day.

IT PASSES IF all of this is true
  1. At least 35 offers are bought. On average they are at least 1% better than the fund, and the t is at least 2.5 if all offers bought in the same month count as one. Without the 3 best the average is still above 0,
     and at least 6 of 10 are better than the fund.
  2. It isn't only an old story: the average is above 0 in each of the three periods 2001 to 2013, 2014 to 2019 and 2020 to 2026.
  3. An account earns more with it. The special offers that passed (234 that pay money and 26 swaps, engine/lab_tax.py) in one account, once without and once with these new ones, with $5,000 or $20,000 and at most 25% or 50%
     of the money in one offer: the yearly lead over the fund grows in all four, since 2001 and in the last 10 years, by at least 0.5% a year on average, and each of the four is still ahead of the fund in at least 4
     of 5 years.
The t of 2.5 is stricter than in the rounds before, because this is already round twenty-three, and with many tries something looks good by luck.

WHAT HAPPENS THEN. If it passes, the lookout learns to read such offers and the app shows them. Whether the third practice account buys them too is the owner's decision, because more than 99 shares and a rest that comes
back are something new. If it fails, everything stays as it is.

ONLY FOR INFORMATION, none of it decides: every offer without the guess. The same rule with 45% and 80% instead of 60%, and with a guess of at least 2% and 3%. What the rest lost. How many shares were handed in.

MY HONEST GUESS before the run: one to two percent better than the fund for each offer, and a chance of about 1 in 3 that it passes.

A pass is still only a past-data test.

THE RESULT (one run, December 25, 2026): IT FAILED, in all three parts. Everything stays as it is.
  1. 42 offers were bought. On average they were 0.85% better than the fund (the middle one +0.55%, t 1.3 by month), 57% of them were ahead of it, and without the 3 best it's +0.3%. The worst was 8.0% behind (Firsthand
     Technology Value, January 2015: it wanted 10% of the shares, took 17% of mine, and the rest fell 14%).
  2. 2001 to 2013: 7 offers, +3.0%. 2014 to 2019: 11 offers, -0.2%. 2020 to 2026: 24 offers, +0.7%.
  3. The accounts gained 0.3% a year since 2001 and 0.2% in the last 10 years instead of 0.5%, and the one with $5,000 and half in one offer was 0.3% a year worse in the last 10 years.
WHERE THE MONEY WENT. In the first papers the funds paid 7.0% more than the shares cost. On the day to buy it was only 5.0%, because others had bought before. The funds took 70% of the shares, and the rest lost 3.3%, not the
2% that I had guessed. That leaves 1.7% with dividends, and half of it went into the costs (0.2%) and into what the S&P 500 fund made in the same ten days (0.7%).
For information: all 117 offers with prices were 0.8% better than the fund (t 2.6 by month, 56% ahead). So handing in shares isn't useless for somebody who owns such a fund anyway. But it's too little to buy one for it. A
stricter guess didn't help (at least 2%: +0.4%, at least 3%: +1.3% with only 14 offers).
It's the third time that the right to go first turned out to be what makes such offers good. In rounds eleven and seventeen the same kind of funds brought 5.8% to owners who went first."""
import csv
import json
import sys

import numpy as np

from . import config, lab_first as F, lab_funds, lab_guess as G, lab_lost as Z, lab_offers as L, lab_tax as X

TABLE, PRICES = (config.ROOT / "engine" / x for x in ("lab_part.csv", "lab_part_prices.csv"))
HANDED, FALL, SIDE, LEAST = .60, .02, lab_funds.SIDE, .01              # the guess: how many shares owners hand in, what the rest loses, the cost of one trade, and how much it has to bring
PER_ACCOUNT, ODD, BACK = 2500, (-.10, .40), 3                          # the position that a fee is counted on, what "more" can't be, and how many days old our own price of the first day may be
COUNT, LEAD, T, BEST, WON, YEARS, GROWS = 35, .01, 2.5, 3, .6, .8, .005
ERAS, SIZES, PARTS = ((2001, 2013), (2014, 2019), (2020, 2026)), (5000, 20000), (.25, .50)
ANY = 10 ** 9                                                          # not limited to 99 shares


def table():
    number = {"part", "pct", "nav", "seen_price", "taken", "paid", "fee"}
    return [{k: (float(v) if v else None) if k in number else v for k, v in r.items()} for r in csv.DictReader(open(TABLE))]


# ---- one offer ----------------------------------------------------------------------------------------------------
def guess(part, more, handed=HANDED):
    """What one offer will probably bring. part: the part of all shares that the fund wants to buy, in percent."""
    bought = min(1, part / 100 / handed)
    return bought * more - (1 - bought) * FALL - 2 * SIDE


def follow(o, p, days, fund, least=LEAST, handed=HANDED):
    """What the rule makes of one offer. p: the shares (average, close, dividend, how many shares one has become), nan where there's no price. fund: the S&P 500 fund on the same days.
    Returns why it wasn't bought, or what happened."""
    avg, close, paid, shares = p
    after = lambda d: int(np.searchsorted(days, np.datetime64(d), "right"))                        # the first trading day after d
    first = lambda i: next((k for k in range(i, min(i + Z.SOON, len(days))) if np.isfinite(avg[k])), None)
    aim, end, stop = after(o["planned"]) - 1 - L.LATE, after(o["ended"]) - 1, after(o["stopped"]) if o["stopped"] else None
    b, i = next((aim + d for d in Z.NEAR if np.isfinite(avg[aim + d])), None), after(o["seen"]) - 1
    price = o["seen_price"] or next((close[k] for k in range(i, i - BACK - 1, -1) if np.isfinite(close[k])), None)
    if o["taken"] is None or b is None or price is None:
        return "missing"
    if aim < after(o["filed"]) or (stop is not None and stop <= b):
        return "no time"
    more = o["pct"] / 100 * o["nav"] / price - 1
    if not ODD[0] < more < ODD[1]:
        return "another stock"
    if avg[b] < L.LEAST:
        return "too cheap"
    good = guess(o["part"], more, handed)
    if least is not None and good < least:
        return "not worth it"
    back = stop if stop is not None else end + L.BACK
    sold = back if o["taken"] == 1 else first(back)
    if sold is None or sold >= len(days):
        return "missing"
    each = shares[b] / shares                                          # how many shares of a later day one bought share is
    rest = avg[sold] * each[sold] * (1 - SIDE) if o["taken"] < 1 else 0
    gifts = [(paid[a:z] * each[a:z]).sum() for a, z in ((b + 1, end + 1), (end + 1, sold + 1))]     # dividends until the end for all shares, then only for the rest
    got = o["taken"] * (o["paid"] or 0) * each[end] + (1 - o["taken"]) * (rest + gifts[1]) + gifts[0]
    lead = got / (avg[b] * (1 + SIDE)) - 1 - (o["fee"] or 0) / PER_ACCOUNT - (fund[sold] / fund[b] * (1 - L.FUND) ** 2 - 1)
    return dict(b=b, back=sold, price=float(avg[b]), lead=float(lead), more=more, guess=good, how="called off" if stop is not None else "paid",
                rest=float((avg[sold] * each[sold] + gifts[0] + gifts[1]) / avg[b] - 1) if o["taken"] < 1 else None)


# ---- all offers in one account ------------------------------------------------------------------------------------
def account(r, start, part, years):
    """Like in round seventeen: the lead over the fund in each year. r: (day bought, most shares, money back, price, lead, year). Only money that is free, the offers for small owners first."""
    busy, lead = [], dict.fromkeys(years, 0.)
    for b, most, back, price, x, year in sorted(r):
        busy = [(d, usd) for d, usd in busy if d > b]
        each = price * (1 + L.COST)
        usd = min(most, int(min(part * start, start - sum(u for _, u in busy)) / each)) * each
        busy.append((back, usd))
        lead[year] += usd * x / start
    return np.array(list(lead.values()))


def special(f):
    """The offers for small owners that passed, corrected (engine/lab_tax.py): [(day bought, 99, money back, price, lead, year)]"""
    days = f[0]
    r = [(x[2], L.SHARES, x[3], x[4], x[5], int(str(days[x[2]])[:4])) for x in G.bought(f) if x[0]["accession"] not in X.FREE]
    return r + [(v["days"][0], L.SHARES, v["days"][1], v["price"], v["lead"], int(v["bought"][:4])) for v in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]


# ---- the verdict --------------------------------------------------------------------------------------------------
def months(r):
    """The average of each month in which something was bought. r: [(month, lead)]"""
    by = {}
    for m, x in r:
        by.setdefault(m, []).append(x)
    return [float(np.mean(x)) for x in by.values()]


def verdict(r, old, new):
    """r: [(month like 2012-06, lead)] of the offers that the rule bought. old, new: {(size, part): the account's lead in each year} without and with them"""
    v = F.numbers([x for _, x in r], BEST)
    v["t_months"], v["months"] = L.t_of(months(r)), len(months(r))
    v["eras"] = [float(np.mean(x)) if (x := [y for m, y in r if a <= int(m[:4]) <= z]) else np.nan for a, z in ERAS]
    grow = [[new[k][cut].mean() - old[k][cut].mean() for k in old] for cut in (slice(None), slice(-10, None))]
    ok = (v["offers"] >= COUNT and v["mean"] >= LEAD and v["t_months"] >= T and v["rest"] > 0 and v["won"] >= WON,
          all(x > 0 for x in v["eras"]),
          all(x > 0 for g in grow for x in g) and all(np.mean(g) >= GROWS for g in grow) and all((x > 0).mean() >= YEARS for x in new.values()))
    return v | dict(grow=grow, parts=ok, passed=all(ok))


# ---- the run ------------------------------------------------------------------------------------------------------
def shares(offers, days):
    """{offer: its price series} for all that have one, and "wrong" for the ones whose price isn't the one that the paper names"""
    px, lists, out = L.prices(sorted({o["series"] for o in offers if o["series"]}), days), Z.closes(days, PRICES), {}
    for o in offers:
        if o["series"] in px:
            p, right = px[o["series"]], not o["seen_price"] or L.fits(o, px[o["series"]], days)
        elif o["accession"] in lists:
            c = lists[o["accession"]]
            p, right = (c, c, np.zeros(len(days)), np.ones(len(days))), Z.fits(o, c, days)
        else:
            continue
        out[o["accession"]] = p if right else "wrong"
    return out


def run(offers, px, f, **how):
    got, why = [], {}
    for o in offers:
        p = px.get(o["accession"], "missing")
        x = p if isinstance(p, str) else follow(o, p, f[0], f[2] if o["series"] else f[1], **how)
        if isinstance(x, str):
            why.setdefault(x, []).append(f"{o['symbol']} {o['ended'][:7]}")
        else:
            got.append(x | dict(fund=o["fund"], symbol=o["symbol"], accession=o["accession"], day=str(f[0][x["b"]]), part=o["part"], taken=o["taken"]))
    return got, why


def main():
    f, offers = L.fund(), table()
    px = shares(offers, f[0])
    rule, why = run(offers, px, f)
    base, years = special(f), range(L.ERAS[0][0], L.ERAS[-1][1] + 1)
    more = [(x["b"], ANY, x["back"], x["price"], x["lead"], int(x["day"][:4])) for x in rule]
    old, new = ({(s, p): account(r, s, p, years) for s in SIZES for p in PARTS} for r in (base, base + more))
    v = verdict([(x["day"][:7], x["lead"]) for x in rule], old, new)
    print(f"{len(offers)} offers, {sum(not isinstance(p, str) for p in px.values())} with a price series. Not bought: {({k: len(x) for k, x in why.items()})}")
    print(f"   missing or wrong: {why.get('missing', []) + why.get('wrong', []) + why.get('another stock', [])}")
    print(f"\nTHE RULE: {'PASSED' if v['passed'] else 'failed'}. Parts {v['parts']}")
    save = {"verdict": v, "each": rule, "not": why}

    def row(name, got):
        if not got:
            return print(f"   {name}: none")
        s = F.numbers([x["lead"] for x in got], BEST)
        s["t_months"] = L.t_of(months([(x["day"][:7], x["lead"]) for x in got]))
        rest = [x["rest"] for x in got if x["rest"] is not None]
        save[name] = s
        print(f"   {name}: {s['offers']} offers, average {s['mean']:+.2%} over the fund (middle {s['middle']:+.2%}, t {s['t']:.1f}, by month {s['t_months']:.1f}), {s['won']:.0%} better than it, worst {s['worst']:+.1%}, "
              f"without the {BEST} best {s['rest']:+.2%}. Guess {np.mean([x['guess'] for x in got]):+.2%}, bought {np.mean([x['taken'] for x in got]):.0%}" + (f", the rest {np.mean(rest):+.2%} ({len(rest)} offers)" if rest else ""))
    row("the rule", rule)
    for a, b in ERAS:
        row(f"{a} to {b}", [x for x in rule if a <= int(x["day"][:4]) <= b])
    for name, k in (("from our files", True), ("from the SEC's lists", False)):
        row(name, [x for x in rule if bool(next(o["series"] for o in offers if o["accession"] == x["accession"])) == k])
    print("   for information:")
    for name, how in (("every offer", dict(least=None)), ("if owners hand in 45%", dict(handed=.45)), ("if owners hand in 80%", dict(handed=.80)), ("guess of at least 2%", dict(least=.02)), ("guess of at least 3%", dict(least=.03))):
        row(name, run(offers, px, f, **how)[0])
    handed = [o["part"] / o["taken"] for o in offers if o["taken"] and o["taken"] < 1]
    print(f"   handed in where not everything was bought: middle {np.median(handed):.0f}% of all shares, from {min(handed):.0f} to {max(handed):.0f}%, {len(handed)} offers. Everything was bought in {sum(o['taken'] == 1 for o in offers)}")
    for k in old:
        print(f"   ${k[0]:>6,} at most {k[1]:.0%}: " + "  ".join(f"{name} {x.mean():+.2%} a year, last 10 years {x[-10:].mean():+.2%}, since 2023 {x[-4:].mean():+.2%}, ahead in {(x > 0).sum()} of {len(x)}, worst {x.min():+.1%}"
                                                               for name, x in (("without", old[k]), ("| with", new[k]))))
    print("\nEach offer:")
    for x in sorted(rule, key=lambda x: x["day"]):
        print(f"   {x['day']} {x['symbol']:5} ${x['price']:.2f} wants {x['part']:.0f}%, more {x['more']:+.1%}, guess {x['guess']:+.1%}, bought {x['taken']:.0%}, rest {x['rest'] if x['rest'] is None else format(x['rest'], '+.1%')}, lead {x['lead']:+.1%}")
    save["accounts"] = [dict(size=k[0], part=k[1], old=old[k].tolist(), new=new[k].tolist()) for k in old]
    json.dump(save, open(config.data_dir("lab") / "part.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    Z.fetch(offers=[o | dict(ticker=o["symbol"]) for o in table() if o["name"]]) if sys.argv[1:] == ["prices"] else main()
