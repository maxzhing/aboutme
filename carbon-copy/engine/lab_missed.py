"""The lab, twenty-fourth round: the special offers that the reader had missed. `python -m engine.lab_missed`

THE PLAN, written down and committed before any of these offers was put next to a price (December 25, 2026).

Why this one. Special offers are the only thing that passed fair tests, and there are too few of them. In round twenty-three an old one turned up that the reader had passed over: Morgan Stanley's India fund never
says "odd lot", it only says that it accepts all shares of owners with "not more than 99 shares". So I went through all 12,183 first papers since 2001 once more and looked for every other way to say it.
263 papers don't say "odd lot" and still name owners of few shares. Most of them are about something else: options of employees, funds that nobody can trade, or what the law would allow. 50 more say "odd lot" only in a
side paper that the reader skips. Among all these are 16 real offers for shares that are traded, with the same promise. Some call it "small lots" (Southwest Georgia, Nathan's, GAMCO, Steel Partners, Handy & Harman),
others only give the number of shares. CA's offer of 2006 was missed for another reason: the company had called its paper "EX-9" where it should say "EX-99".

WHICH OFFERS COUNT. These 16 without the three that pay less than $5.50 (Collectors Universe 2009, Schmitt 2020, IZEA 2025): 13, in engine/lab_missed.csv. Every number in it was checked against the papers.

THE RULE is the one that the program uses today. Nothing is changed and nothing is searched, it's one try. Buy 5 trading days before the end, as the end was known then, if the price with its cost is at least 1% below
the guess of round twenty-one. At least $5.50. All shares are offered, sold in the market if the stock costs more than the offer can pay 3 trading days before the end, sold if the offer is called off. The money
is back 5 trading days after the end. The same costs as before, and the fund's result of the same days is taken off.

PRICES. The two funds, Nathan's and Steel Partners are in the open price file, GAMCO is in the starter kit's, and Handy & Harman is on the SEC's lists (engine/lab_missed_prices.csv). Four companies are gone since
before those lists begin: Register.com, CA, Southwest Georgia and DWS Global Commodities. They count as missing.

WHAT I KNEW BEFORE. What each company paid in the end and what its stock cost when the offer began, because that stands in the papers. Of two I also knew a little about the time between: Handy & Harman's stock cost
$24.78 on August 18, 2014, and hardly anybody had offered shares to Nathan's by the first last day in 2015. What any of them cost on the day to buy, I don't know.

IT PASSES IF at least 5 can be bought, their average result is above 0, and at least 6 of 10 do better than the fund. So few can't prove anything alone. They can only speak for or against what the 234 others showed.

WHAT HAPPENS THEN. The reader learns the other words in any case, because the promise is the same one. And however these offers went, from now on they are counted wherever all offers are added up, in the app and in the
notes. So nobody can say that the bad ones were left out.

THE RESULT, one run (December 25, 2026): PASSED, with as few offers as the rule allows. 5 bought, 4 better than the S&P 500 fund, +5.7% on average, in about 2 weeks.
  Evergreen Utilities & High Income   January 14, 2005 at $20.49     +7.6%
  the same fund                       April 13, 2005 at $20.51      +12.1%
  Nathan's Famous                     January 5, 2012 at $21.22      +0.1%   (only the newer guess buys it)
  Steel Partners                      April 15, 2014 at $16.75       -4.3%   (it paid the lowest price of its range)
  Morgan Stanley India                July 10, 2020 at $16.96       +12.9%
Handy & Harman and Nathan's second offer were too expensive, and GAMCO called its offer of 2020 off before the day to buy. Of GAMCO's first offer, 2012, the price file has only about half of the price that the paper names,
because a part of the company was split off later. So it's missing, like the four that are gone.

All offers together, with these 5: 239 that pay money, 180 better than the fund, +3.4% on average (t 9.1). With the 26 swaps 265, 203 of them better, +4.1%. $5,000 with at most half in one offer: +13.5% a year since
2001, +8.0% in the last 10 years, +3.6% since 2023, ahead in 24 of 26 years. Before it was +13.1%, +7.6%, +3.6% and 23 years.

THE READER, tried afterwards on all papers of these 13, day by day: on the morning of the day to buy it had the right price and the right last day for all 13, Handy & Harman's higher price and GAMCO's end included. In the
end it knew what was paid for all 12. The third practice account, played through every morning since 2001 with them, bought all 5, and they ended the same way as here."""
import csv
import json
import sys

import numpy as np

from . import config, lab_first as F, lab_guess as G, lab_lost as Z, lab_offers as L, lab_tax as X

TABLE, PRICES = (config.ROOT / "engine" / x for x in ("lab_missed.csv", "lab_missed_prices.csv"))
LISTS = {"0000921895-14-001694": ("HNH", "HANDY & HARMAN")}            # whose prices come from the SEC's lists, and its name there
LEAST, WON = 5, .6


def bought(f, say=lambda *x: None):
    """The same as `bought` of round twenty-one, for these offers."""
    days, offers, out = f[0], L.table(TABLE), []
    px, lists = L.prices(sorted({o["symbol"] for o in offers if o["symbol"]}), days), Z.closes(days, PRICES)
    for o in offers:
        if o["symbol"]:
            x = G.follow(o, px[o["symbol"]], f) if o["symbol"] in px and L.fits(o, px[o["symbol"]], days) else "missing"
            x = x if isinstance(x, str) else (int(x[0]), min(int(np.searchsorted(days, np.datetime64(o["ended"]))) + L.BACK, len(days) - 1), float(x[1]), float(x[2]), x[3])
        else:
            close = lists.get(o["accession"])
            x = Z.follow(o, close, f, edge=None) if close is not None and Z.fits(o, close, days) else "missing"
        who = x if isinstance(x, str) else G.who(o, days[x[0]], x[2]) or "too expensive"
        say(o, x, who)
        if who in ("old", "new"):
            out.append((o, who, *x, 1 - x[2] / L.terms(o, days[x[0]])[1]))
    return out


def verdict(x):
    x = np.asarray(x, float)
    ok = (len(x) >= LEAST, bool(len(x)) and float(x.mean()) > 0, bool(len(x)) and float((x > 0).mean()) >= WON)
    return dict(offers=len(x), mean=float(x.mean()) if len(x) else None, wins=int((x > 0).sum()), parts=ok, passed=all(ok))


def accounts(rows, swaps, days):
    """[size, part, lead a year since 2001, in the last 10 years, since 2023, years ahead, worst year]"""
    line, years, out = lambda x: (x[2], x[3], x[4], x[5], int(str(days[x[2]])[:4])), range(L.ERAS[0][0], L.ERAS[-1][1] + 1), []
    for size in X.SIZES:
        for part in X.PARTS:
            v = Z.account([line(x) for x in rows] + swaps, size, part, years)
            out.append([size, part, float(v.mean()), float(v[-10:].mean()), float(v[-4:].mean()), int((v > 0).sum()), float(v.min())])
    return out


def main():
    f = L.fund()
    days = f[0]

    def say(o, x, who):
        print(f"   {o['company'][:44]}, {o['filed']}: " + (who if isinstance(x, str) or who == "too expensive" else f"bought on {days[x[0]]} at ${x[2]:.2f} ({who} rule), {x[4]}, {x[3]:+.1%} against the fund"))
    new = bought(f, say)
    v = verdict([x[5] for x in new])
    print(f"\nTHE RULE: {'PASSED' if v['passed'] else 'failed'}. {v['offers']} bought, {v['wins']} better than the fund, {v['mean'] or 0:+.2%} on average. Parts {v['parts']}")
    old = [x for x in G.bought(f) if x[0]["accession"] not in X.FREE]
    swaps = [(*s["days"], s["price"], s["lead"], int(s["bought"][:4])) for s in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]
    save = dict(verdict=v, each=[dict(company=x[0]["company"], accession=x[0]["accession"], who=x[1], bought=str(days[x[2]]), days=(x[2], x[3]), price=x[4], lead=x[5], how=x[6]) for x in new])
    for name, rows in (("before", old), ("with the missed ones", old + new)):
        money, both = np.array([x[5] for x in rows]), np.array([x[5] for x in rows] + [s[3] for s in swaps])
        s = F.numbers(money, G.BEST)
        save[name] = dict(money=[len(money), int((money > 0).sum()), float(money.mean()), s["t"]], both=[len(both), int((both > 0).sum()), float(both.mean())], accounts=accounts(rows, swaps, days))
        print(f"\nAll offers, {name}: {len(money)} of money, {(money > 0).sum()} better than the fund, {money.mean():+.2%} on average, t {s['t']:.1f}. With the swaps {len(both)}, {(both > 0).sum()} better, {both.mean():+.2%}")
        for size, part, a, b, c, ahead, worst in save[name]["accounts"]:
            print(f"   ${size:>6,} at most {part:>4.0%}: {a:+.2%} a year, last 10 years {b:+.2%}, since 2023 {c:+.2%}, ahead in {ahead} of 26, worst {worst:+.1%}")
    json.dump(save, open(config.data_dir("lab") / "missed.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    if sys.argv[1:] == ["prices"]:
        Z.fetch(offers=[dict(o, ticker=LISTS[o["accession"]][0], name=LISTS[o["accession"]][1]) for o in L.table(TABLE) if o["accession"] in LISTS])
    else:
        main()
