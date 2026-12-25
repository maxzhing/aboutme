"""The lab, seventeenth round: the special offers that nobody could check before. `python -m engine.lab_lost`

THE PLAN, written down and committed before any price of these offers was looked up (December 25, 2026).

Why this one. The question is still: beat the fund by 5 to 10% a year with little to no luck. The best answer so far are offers in which owners of fewer than 100 shares go first. Round eleven had the ones
that pay money: about 4% more than the fund each, in two and a half weeks. But that round could only use companies that our price files know, and most companies that are gone are missing there: 467 of its
797 offers had no price. If the lead was luck, or only there for companies that survived, then these missing ones must show it. Nobody has looked at how they went. That makes them the fairest exam there is.

WHAT I KNEW BEFORE. The rule and its result from round eleven. What each company paid in the end stands in the table since then, and for some of these offers I saw it again while I corrected the table. What
the stocks cost a week before the end, and so what the rule would have made of them, I don't know. I also added up before what a small account would have made with the offers of rounds eleven and sixteen
together: $5,000 with at most half of it in one offer, 9.6% more a year than the fund since 2001 and 7.2% in the last 10 years. That sum was made after the fact, so it's a hint and no exam.

WHERE THE PRICES COME FROM. The SEC publishes lists of shares that weren't delivered in time. From May 2008 on they name each stock's closing price of the day before, also for companies that are gone. In round
sixteen these prices were the same as ours to the cent on all 29 days that both had. Not every stock is on the list every day.

WHICH OFFERS COUNT. Every offer in round eleven's table that counts there (paid in money, for the company's normal stock, owners of fewer than 100 shares first, also later buyers), was filed from May 2008 on,
had no price in that round, and was traded. That's 95 (engine/lab_lost.csv). Left out are 5 without a price that is known before, 3 that pay in Canadian dollars, and 35 that pay at most $5.50, because
the stock has to cost at least $5.50 and less than the offer.

THE RULE is "late" of round eleven. Nothing is searched, it's one try.
  Buy     5 trading days before the offer ends, as the end was known then, if the price with its cost is at least 1% below the expected price: the offered price, the middle of a range, or a fund's part of
          its last written value. If that day isn't on the list, the nearest one from 8 to 3 days before the end counts, of two equally near ones the earlier. At least $5.50.
  Sell    All shares are offered. If the last closing price up to 3 days before the end is higher than the most that the offer can pay, they are sold at the next closing price on the list instead.
          If the offer is called off, they're sold at the first closing price on the list after that became public.
  Back    The money is back 5 trading days after the end.
Closing prices take the place of the day's average, because the lists have nothing else. Each trade costs 0.10%. The stock's dividends are unknown and don't count, the fund's do. An offer's result is its
profit minus what the fund did with the same money in the same days.
An offer is missing if the list has no price in time, if the name on the list isn't the company's, or if the list's price is more than 3% away from the price that the papers name for the same day.

IT PASSES IF
  1. at least 20 offers can be bought by the rule (fewer can't answer the question),
  2. the average result is above 0, and its t is at least 2,
  3. it's still above 0 without the 3 best, and
  4. at least 6 of 10 did better than the fund.

WHAT HAPPENS THEN. If it passes, the lead is confirmed by companies that had no part in finding it, and the app says so. The owner then gets to choose whether the program starts a third practice account that
does nothing but special offers. That's their choice, because it needs a bigger part of the money in one stock than the 10% that the program allows. If it fails, the app keeps showing such offers for
information only, and says that they didn't pass twice.

ONLY FOR INFORMATION, none of it decides: every offer without the 1% condition. All offers of rounds eleven, sixteen and seventeen in one account of $2,000, $5,000, $10,000 or $20,000, with at most 10%, 25%,
50% or all of the money in one offer, at most 99 shares, first come, first served: how far ahead of the fund a year since 2001, in the last 10 years and since 2023, and in how many years ahead.
The goal counts as reached for a size only if it's at least 5% a year since 2001 and in the last 10 years, and ahead in at least 4 of 5 years.

CORRECTED FIRST. Because every offer was read a second time for this round, 26 lines of round eleven's table were corrected from the papers: wrong last days (Validus, Intrawest, Asta and others), raised prices
that were missing (WebMD, TPC, Jarden, Bluegreen), and Old Second, where the year's price range had been read instead of the offered price. Round eleven was run again with it. Its numbers hardly moved.
Then the prices came (engine/lab_lost_prices.csv: 2,046 closing prices for 92 of the 95), and before the first run they were compared with the prices that the papers name, 29 of 33 fitted. The other four and a
last look at the funds showed 18 more wrong or missing lines, all of them among these 95: three Neuberger Berman funds had the numbers of a sister fund from the same papers, nine lines of Morgan Stanley's funds
had an older value than the last one, Chemtura and Fidelity National had the market price of another day, and four final prices stood only in a press release (Cole, Monogram, Tier, Actua). All were corrected from
the papers, and committed before the rule was run.

A pass is still only a past-data test.

THE RESULT (one run, December 25, 2026): IT PASSED, all four parts.
54 of the 95 offers were bought: 31 were too expensive, 1 was too cheap, and 9 had no price in time. All 54 were paid. On average each one did 4.7% better than the fund in two and a half weeks (t 6.6, the
middle one +4.6%), 78% were better than it, the worst was 5.4% behind (WebMD, 2010), the best 18.2% ahead (Bluegreen, 2022, which raised its price after the purchase), and without the 3 best it's still +4.0%.
2008 to 2012: 29 offers, +3.3%. 2013 to 2026: 25 offers, +6.3%.
Round eleven's rule had made +3.9% with the companies it knew. The ones it had never seen did just as well, so the lead isn't a product of the search. Both together: 156 offers, +4.2%, t 7.6.
All offers of the three rounds in one account, each year since 2001 (last 10 years, since 2023), and years ahead of the fund:
  $5,000,  at most 25% in one offer: +8.0% (+4.9%, +1.8%), 24 of 26.    50%: +11.6% (+7.5%, +3.8%), 23 of 26.
  $10,000, at most 25%:              +6.3% (+3.8%, +1.9%), 24 of 26.    50%:  +8.5% (+5.4%, +3.6%), 24 of 26.
  $20,000, at most 25%:              +4.3% (+2.7%, +1.8%), 24 of 26.    50%:  +5.6% (+3.9%, +3.6%), 23 of 26.
So by the measure above the goal counts as reached for $2,000, $5,000 and $10,000 with half of the money in one offer, and for $20,000 only with all of it. With a quarter it's just missed: the last 10
years were a little under 5%.

CORRECTED AFTERWARDS. The program that reads new offers every morning was tried on these old papers, and it found nine more wrong entries in the table. American Realty Capital Trust (2012) stood there as
called off, but it was completed at $10.50. So it counts now, and these are the numbers of a second run with it. The first run said 53 offers, +4.8%, 77%. Corcept (2021) paid $20.75 and not $23.75, which
made round eleven's average smaller, and Alliance Data (2019) paid $148.50 and not $162. Amerant (2020) and Bimini (2021) changed their price ranges on the way. Hudson (2007), Malaysia Fund (2011), United
Development (2014) and LiveRamp (2018) had an end that was a little different on the day to buy. The verdicts of both rounds stay the same.

CORRECTED ONCE MORE (engine/lab_tax.py). Canada keeps a part of the money when a Canadian company buys back its shares. MDS (2010) and AuRico (2013) are hit, and the program leaves out Seaspan (2012) with them,
because its paper has the same words. Without the three it's 51 offers, +4.9% on average, 80% better than the fund, t 6.7, and it still passes. The accounts with everything corrected stand in lab_tax.py.

WHAT SPEAKS AGAINST LEANING ON IT. 51 of the 54 are from 2008 to 2016, so for the last ten years most of the proof comes from the offers that were known before. And it got quieter: since 2023 only 1 to 3 offers
a year were still worth buying, the 5 known ones that pay money brought nothing, and the yearly lead was about 2 to 4%. There were still 18 to 33 offers a year, but most are for shares that aren't traded, cost
too little, or already cost as much as the offer pays. Only 99 shares fit, so it's a lead for small accounts.

LOOKED AT AFTERWARDS. Several offers ran at the same time: grouped by month it's 43 months, +4.6%, t 6.1. If every purchase had cost 1% more, it would be +3.7% and 76% better than the fund. Funds that buy back
their shares: 13, +6.9%. One fixed price: 17, +5.6%. A range of prices: 24, +2.9%. Every trade was looked at by hand, and all but two were bought 5 or 6 trading days before the end, early enough
for the shares to arrive in time.

REPLAYED MORNING BY MORNING. The third practice account (engine/offers.py) was tried on all 182 offers that the three rounds bought, as if it had run every morning since 2001 and had only known what was public
by then. It bought 181 (one has no earlier price in our files), and all of them ended the same way with the same result, at most 0.06% apart. That account keeps what it earns, and the accounts above start
every year with the same money. So it's soon so big that 99 shares hardly matter: from $5,000 on, its lead was 3.2% a year since 2001 and 1.4% in the last 10 years with a tenth in one offer, 5.4% and 2.0% with
a quarter, 6.7% and 1.9% with half."""
import csv
import json
import re
import sys
import zipfile
from collections import defaultdict
from datetime import date, timedelta
from io import BytesIO

import numpy as np

from . import config, lab_offers as L

TABLE, PRICES = (config.ROOT / "engine" / x for x in ("lab_lost.csv", "lab_lost_prices.csv"))
NEAR = (0, -1, 1, -2, 2, -3)                                           # which days may stand in for the 5th day before the end, in this order
SOON, OFF_BY = 10, .03                                                 # so many trading days later at most when it has to be sold, largest gap to the price that the papers name
COUNT, T, BEST, WON = 20, 2, 3, .6
SIZES, PARTS = (2000, 5000, 10000, 20000), (.10, .25, .50, 1.)
BEFORE, AFTER = 9, 16                                                  # calendar days around an offer for which prices are fetched


def table():
    offers = {o["accession"]: o for o in L.table()}
    return [dict(offers[r["accession"]], ticker=r["ticker"], name=r["name"]) for r in csv.DictReader(open(TABLE))]


# ---- one offer ----------------------------------------------------------------------------------------------------
def follow(o, close, f, edge=L.EDGE, b=None):
    """What the rule makes of one offer. close: the stock's closing price of each day, nan where the list has none. b: buy on this day instead (engine/lab_first.py).
    Returns why it wasn't bought, or (day, money back, price, result minus the fund, how it ended)."""
    days, fund = f[0], f[1]
    after = lambda d: int(np.searchsorted(days, np.datetime64(d), "right"))                        # the first trading day after d
    start, end, stop = after(o["filed"]), after(o["ended"]) - 1, after(o["stopped"]) if o["stopped"] else None
    aim = after(o["planned"] or o["ended"]) - 1 - L.LATE
    if b is None:
        b = next((aim + d for d in NEAR if np.isfinite(close[aim + d])), None)
    if aim < start or (stop is not None and b is not None and stop <= b):
        return "no time"
    if b is None:
        return "missing"
    want, cost = L.expected(o, days[b]), close[b] * (1 + L.COST)
    if want is None:
        return "missing"
    if close[b] < L.LEAST:
        return "too cheap"
    if edge is not None and cost > want * (1 - edge):
        return "too expensive"
    later = lambda i: next((k for k in range(i, min(i + SOON, len(days))) if np.isfinite(close[k])), None)
    seen = [k for k in range(b + 1, end - L.LOOK + 1) if np.isfinite(close[k])]
    if seen and close[seen[-1]] > L.terms(o, days[seen[-1]] + np.timedelta64(1, "D"))[1] and (stop is None or seen[-1] < stop):
        back, how = later(seen[-1] + 1), "sold in the market"
    elif stop is not None:
        back, how = later(stop), "called off"
    else:
        back, how = end + L.BACK, "paid"
    got = o["paid"] if how == "paid" else close[back] * (1 - L.COST) if back is not None else None
    if got is None or not np.isfinite(got):
        return "missing"
    return b, back, float(close[b]), float(got / cost - fund[back] / fund[b] * (1 - L.FUND) ** 2), how


def verdict(x):
    x = np.asarray(x, float)
    rest = float(np.sort(x)[:-BEST].mean()) if len(x) > BEST else np.nan
    ok = (len(x) >= COUNT, bool(x.mean() > 0 and L.t_of(x) >= T), rest > 0, float((x > 0).mean()) >= WON)
    return dict(offers=len(x), mean=float(x.mean()), middle=float(np.median(x)), won=float((x > 0).mean()), worst=float(x.min()), best=float(x.max()), t=L.t_of(x), rest=rest, parts=ok, passed=all(ok))


# ---- all offers in one account ------------------------------------------------------------------------------------
def account(r, start, part, years):
    """The lead over the fund in each year. r: (day bought, money back, price, lead, year). At most 99 shares and at most this part of the money in one offer, and only money that is free."""
    busy, lead = [], dict.fromkeys(years, 0.)
    for b, back, price, x, year in sorted(r):
        busy = [(d, usd) for d, usd in busy if d > b]
        each = price * (1 + L.COST)
        usd = min(L.SHARES, int(min(part * start, start - sum(u for _, u in busy)) / each)) * each
        busy.append((back, usd))
        lead[year] += usd * x / start
    return np.array(list(lead.values()))


# ---- prices -------------------------------------------------------------------------------------------------------
def closes(days, path=PRICES):
    """{offer: closing price of each day}"""
    out, place = {}, {str(d): i for i, d in enumerate(days)}
    for r in csv.DictReader(open(path)):
        if r["day"] in place:
            out.setdefault(r["accession"], np.full(len(days), np.nan))[place[r["day"]]] = float(r["close"])
    return out


def fits(o, close, days):
    """The papers name a price of some day. If the list has the same day, both must be the same stock."""
    if not o["seen_price"]:
        return True
    i = int(np.searchsorted(days, np.datetime64(o["seen"]), "right")) - 1
    return not np.isfinite(close[i]) or abs(close[i] / o["seen_price"] - 1) <= OFF_BY


def fetch(say=print, offers=None):
    """Prints a line for each offer and stock on the SEC's lists: offer, ticker, number of the stock, name, and "day of the list=price". Only runs where CONTACT_EMAIL is set, because the SEC asks for it."""
    from .lab_swaps import lists
    from .sources.sec import SEC
    client = SEC(config.load())
    if client.ready():
        sys.exit(client.ready())
    want = [(str(date.fromisoformat(min(o["filed"], o["seen"] or o["filed"])) - timedelta(BEFORE)), str(date.fromisoformat(o["ended"]) + timedelta(AFTER)), o) for o in offers or table()]
    have, rows = lists(client), defaultdict(dict)
    say(f"LISTS {len(have)}, from {min(have)[0]} to {max(have)[1]}")
    for (a, b), url in sorted(have.items()):
        now = [w for w in want if w[0] <= b and w[1] >= a]
        if not now:
            continue
        with zipfile.ZipFile(BytesIO(client.get(url, raw=True))) as z:
            for line in (x for f in z.namelist() for x in z.read(f).decode("latin-1").splitlines()):
                x = line.split("|")
                if len(x) < 6 or not x[0].isdigit():
                    continue
                d = f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}"
                for first, last, o in now:
                    if first <= d <= last and (x[2] == o["ticker"] or re.search(rf"^(?:{o['name']})", x[4].upper())):
                        rows[o["accession"], x[2], x[1], x[4]][d] = x[5].strip()
    for (accession, *who), x in sorted(rows.items()):
        say("ROW", accession, *who, *(f"{d}={p}" for d, p in sorted(x.items())), sep="|")
    say(f"DONE {len(rows)} stocks, {client.calls} calls")


# ---- the run ------------------------------------------------------------------------------------------------------
def main():
    f = L.fund()
    offers, px = table(), closes(f[0])
    save = {}
    for name, edge in (("the rule", L.EDGE), ("every offer", None)):
        got, why, how = [], defaultdict(list), defaultdict(int)
        for o in offers:
            x = "missing" if o["accession"] not in px or not fits(o, px[o["accession"]], f[0]) else follow(o, px[o["accession"]], f, edge)
            if isinstance(x, str):
                why[x].append(o["company"])
                continue
            how[x[4]] += 1
            got.append(dict(company=o["company"], bought=str(f[0][x[0]]), days=(x[0], x[1]), price=x[2], lead=x[3], how=x[4]))
        v = save[name] = verdict([g["lead"] for g in got])
        v.update(each=got, how=dict(how), left={k: len(x) for k, x in why.items()})
        print(f"\n{name}: {('PASSED' if v['passed'] else 'failed') if edge is not None else 'for information'}. {v['offers']} offers, average {v['mean']:+.2%} over the fund (middle {v['middle']:+.2%}, t {v['t']:.1f}), "
              f"{v['won']:.0%} better than the fund, worst {v['worst']:+.1%}, best {v['best']:+.1%}, without the {BEST} best {v['rest']:+.2%}")
        print(f"   ended {v['how']}, not bought {v['left']}, parts of the rule {v['parts']}")
        for a, b in ((2008, 2012), (2013, 2026)):
            x = [g["lead"] for g in got if a <= int(g["bought"][:4]) <= b]
            print(f"   {a} to {b}: {len(x)} offers, {np.mean(x):+.2%}" if x else f"   {a} to {b}: none")
    old, swaps = (json.load(open(config.data_dir("lab") / x)) for x in ("offers.json", "swaps.json"))
    place = lambda d: int(np.searchsorted(f[0], np.datetime64(d)))
    r11 = [(place(b), place(z), price, x, int(b[:4])) for _, _, _, price, x, b, z in old["late"]["each"]]
    r16 = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4])) for v in swaps["the rule"]["each"]]
    r17 = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4])) for v in save["the rule"]["each"]]
    x = np.array([v[3] for v in r11 + r17])
    print(f"\nEvery offer that pays money, rounds eleven and seventeen: {len(x)}, average {x.mean():+.2%}, t {L.t_of(x):.1f}, {(x > 0).mean():.0%} better than the fund")
    years, save["accounts"] = range(L.ERAS[0][0], L.ERAS[-1][1] + 1), []
    for name, r in (("rounds 11 and 16, known before", r11 + r16), ("with round 17", r11 + r16 + r17)):
        print(f"\nAll offers in one account, {name}: {len(r)} offers, {sum(v[4] > years[-1] - 10 for v in r) / 10:.1f} a year in the last 10 years")
        for size in SIZES:
            for part in PARTS:
                v = account(r, size, part, years)
                a, b, c, ahead, behind = v.mean(), v[-10:].mean(), v[-4:].mean(), int((v > 0).sum()), int((v < 0).sum())
                goal = a >= .05 and b >= .05 and ahead >= .8 * len(v)
                save["accounts"].append(dict(set=name, size=size, part=part, all=a, last=b, new=c, ahead=ahead, behind=behind, worst=v.min(), t=L.t_of(v), years=v.tolist()))
                print(f"   ${size:>6,} at most {part:>4.0%}: {a:+.1%} a year, last 10 years {b:+.1%}, since 2023 {c:+.1%}. Ahead in {ahead}, behind in {behind} of {len(v)} years, worst year {v.min():+.1%}, t {L.t_of(v):.1f}{'  <- goal' if goal else ''}")
    json.dump(save, open(config.data_dir("lab") / "lost.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["prices"] else main()
