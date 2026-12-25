"""The lab, sixteenth round: when a company swaps its own shares for shares of a daughter company. `python -m engine.lab_swaps`

THE PLAN, written down and committed before any price was put next to an offer (December 25, 2026).

Why this one. The question is still: beat the fund by 5 to 10% a year with little to no luck. In fifteen rounds only one lead had little luck in it: offers in which owners of fewer than 100 shares go
first (round eleven). It failed because there are few of them, and at most $2,000 fit into each one. That round only had offers that pay money. This one has the others: a big company gives away its
shares of a daughter company, and wants its own shares back for them. So that enough people take part, it writes a discount into the offer: for every $1.00 of its own shares it gives $1.07 to $1.11 in
shares of the daughter. Too many want that, so everybody gets only a part. But many of these offers say that whoever has fewer than 100 shares, and offers all of them, is served first and completely.

WHAT I KNEW BEFORE. This isn't as blind as the other rounds. It's no secret that such offers often pay, and I had read how the ones of Cummins and Lennar went for small owners. Nobody has told me how all
of them went since 2001, how much is left when the new shares can be sold a week later, or how much of that the fund made in the same days.

WHICH OFFERS COUNT. Everything is read from the offer's own papers at the SEC. The same 12,183 papers as in round eleven: every form SC TO-I that was filed from January 2001 to December 4, 2026. Of these,
  a. a company offers shares of another company that it owns, or that a part of it will be merged into, for its own normal stock,
  b. owners of fewer than 100 shares go first, also those who buy after the offer was announced,
  c. the company's own stock costs at least $5.50, and
  d. we have the prices of both stocks. Missing ones are counted and shown, never guessed.
I found 34 offers of kind a. (While reading them I found two more, from 2018. They have no rule for small owners, so they don't count.)

THE RULE. Nothing is searched. It's one rule and one try.
  Buy     5 trading days before the offer ends, as the end was known then, at that day's average price. (The same as "late" in round eleven.)
          Only if it's worth it: with the closing prices of the day before, the new shares must be worth at least 3% more than the old ones, by the written discount or by the highest number of new
          shares that the offer allows, whichever gives less. An offer with a fixed number of new shares counts with that number.
  Swap    All shares are offered. The company says how many new shares there are for each old one, in most offers one or two days before the end. If the new shares are worth less than the old ones at the
          closing prices of the day before the last day, nothing is swapped, and the old shares are sold on the last day, at that day's average price.
  Sell    The new shares are sold 7 trading days after the end, at that day's average price. (Brokers get them about 3 to 6 trading days after the end.)
  Off     If the offer is called off, the old shares are sold on the trading day after that became public.
Each trade costs 0.10%. Dividends count on both sides. All other money is in the fund the whole time. An offer's result is its profit minus what the fund did with the same money in the same days.

IT PASSES IF
  1. the average result is above 0 in 2001 to 2009, in 2010 to 2017 and in 2018 to 2026, and its t over all offers is at least 3, and
  2. at least 3 of 4 offers did better than the fund, and
  3. the average is still above 0 without the 3 best offers, and
  4. there was at least 1 usable offer a year in the last 10 years.

WHAT HAPPENS THEN. If it passes, the program gets a watcher: every morning it looks through the SEC's new papers for such offers, and tells you in plain words what is offered, until when, what it's worth
today, and what to tell your broker. The offers of round eleven that pay money are shown there too, with what the test said about them. Like the IPO screen it only watches: nothing that picks,
grades or trades reads it. How much of your money goes into an offer is your choice, so the result is shown for several sizes. If it fails, it isn't built.

ONLY FOR INFORMATION, none of it decides: a $20,000 account that uses every offer with at most 10% of its money (the limit that the program has), 25%, 50% and all of it, always at most 99 shares; the
same with $5,000 and $10,000; every offer without the 3% condition; selling after 3, 5 and 10 trading days.

THE CATCHES. There are few of these offers, about one a year, so one that goes wrong counts a lot. The money is in one single stock for about two and a half weeks. Not every broker makes it easy to take
part, and some want an answer days before the end. Taxes are not in it, like everywhere here.

A pass is still only a past-data test.

ADDED BEFORE THE RUN, after reading the papers and still without a look at how a single offer went:
  - 36 offers of kind a in the end, and 33 of them count. AT&T (2001) only served people first who had owned the stock before the offer, and the two from 2018 served nobody first. None of the 36 was called off.
  - Our price files don't have some companies that were bought up later. The SEC publishes a list of shares that weren't delivered in time, and from May 2008 on it names each stock's closing price of the day
    before. Where our files have nothing, I take that closing price, or the average price of the day that the offer's own papers name (engine/lab_swaps_prices.csv, with the source of every number). On all 29 days
    where the SEC's list and our files both have a price, they're the same to the cent. Four offers stay missing: Sara Lee 2001, IMS Health 2003, Viacom 2004 and McDonald's 2006.
  - If a stock has no price on some day: for buying and selling the next one counts, at most 3 trading days later. For looking whether an offer is worth it, the last one counts, at most 3 trading days old,
    and both stocks have to have one on the same day.
  - Before a daughter company has its own price, the stock that the papers use for the value stands in for it: Carolina Group for Lorillard, old Domtar for new Domtar, Reinsurance Group's normal stock for its
    class B. What is sold is always what the owners really got. (New Domtar made 1 share out of 12 in 2009 and 2 out of 1 in 2014, says its form 8-K. The price file forgot that for 2007, so its price is divided by 6.)
  - Every price series is checked against the prices that the papers name. 47 of 54 fit to the cent or are within 1.2% where the papers name an average. CBS stands under its newest ticker (PSKY). For Pfizer, General
    Electric and Outfront the price file has worked a small later spin-off into the older prices; its own list names the factor, and with it they fit to the cent too. The allowed gap is 1.5%. And for all 28 usable offers with a written discount, the final number of new shares that the company
    published follows from that discount, its limit and our prices, with a gap of at most 0.7%.
  - "The offer ends" means the last day on which the market was open before the end. An offer that ends at 8:00 in the morning ended for us the day before. If the end is moved, the new end counts from the day
    after that became public. Shares that were bought already are kept until the real end.
  - Dividends of the new shares before they're sold don't count, because it depends on the day of delivery who gets them.
  - "A usable offer a year in the last 10 years" is counted like in round eleven: the bought offers of the last 10 years, divided by 10.

THE RESULT (December 25, 2026, one try and one run): PASSED, all four parts.
  29 of the 33 offers have prices, 26 were worth at least 3% and were bought, 1.1 a year in the last 10 years. (Not worth it: Loews 2008, Danaher 2015, DuPont 2021.)
  Average result +10.4% more than the fund in about two and a half weeks, middle +10.5%, t 4.2. 23 of 26 did better than the fund. By period +17.4% / +11.5% / +5.1%, without the 3 best +7.9%.
  At the purchase the papers promised +7.8% on average. The rest came after the swap: the new shares, which many people sell short during such an offer, went up again.
  The worst: McKesson, March 2020. The market crashed between the purchase and the sale, -45.6%, and -24.3% against the fund. 3M in 2022 was 12.1% behind, Medtronic in 2026 6.3%.
  It got weaker, or luckier times are over: until 2016 it was ahead 15 times out of 15, since 2017 8 times out of 11, by +6.1% on average with a t of 1.3. The last ten years alone prove nothing.

  What a whole account would have gained over the fund each year, years without an offer included (in the last 10 years):
                                  at most 10% in one offer     25%               50%               all of it
    $5,000                        +0.9% (+0.5%)                +2.5% (+1.6%)     +5.1% (+3.3%)     +9.0% (+6.6%)
    $10,000                       +1.0% (+0.6%)                +2.5% (+1.7%)     +4.5% (+3.3%)     +7.0% (+5.9%)
    $20,000                       +1.0% (+0.6%)                +2.3% (+1.6%)     +3.5% (+3.0%)     +5.1% (+5.5%)
  Ahead in 14 years, behind in 2 (2022 and 2026), and 10 years had no offer. 99 shares are the most, so a bigger account gains less. "All of it" means one single stock for two and a half weeks:
  McKesson would have cost a $20,000 account $6,600 in that time, $3,500 more than the fund lost with the same money.

  For information: all 29 offers without the 3% condition +10.1% (t 4.5). Sold after 3, 5 or 10 trading days +10.6%, +11.4%, +11.6%. So the day of the sale isn't what makes it work.

  By the plan the program gets its watcher (engine/special.py). It only watches."""
import csv
import json
import re
import sys
import zipfile
from io import BytesIO

import numpy as np

from . import config
from .lab_offers import COST, FUND, LEAST, LIMIT, SHARES, SMALL, START, crowd, fund, money, prices, t_of

TABLE, EXTRA = (config.ROOT / "engine" / x for x in ("lab_swaps.csv", "lab_swaps_prices.csv"))
EARLY, SELL, NEAR, EDGE = 5, 7, 3, .03                                 # buys so many trading days before the end, sells so many after it, how far away a missing price may be taken from, how much an offer must be worth
OFF, JUMP = .015, .15                                                  # largest gap to the papers' price, and between a daughter's stand-in before the end and its own first price
ERAS = ((2001, 2009), (2010, 2017), (2018, 2026))
T, WON, BEST, OFTEN, LAST = 3, .75, 3, 1, 10
NUMBERS = ("discount", "most", "ratio", "minus", "seen_old", "seen_new")


# ---- the offers ---------------------------------------------------------------------------------------------------
def table():
    """The offers as their papers describe them. `most` and `ratio` are in shares that the owners really got for one old share."""
    out = []
    for r in csv.DictReader(open(TABLE)):
        o = {k: (float(v) if v else None) if k in NUMBERS else v for k, v in r.items()}
        o["moves"] = [tuple(x.split(">")) for x in r["moves"].split(";") if x]                    # (the day it became public, the new end)
        o["raises"] = [(d, float(v)) for d, v in (x.split(">") for x in r["raises"].split(";") if x)]      # (the day it became public, the new highest number of shares)
        o["now"], _, o["later"] = r["new"].partition(">")                                         # the stock that shows the value before the end, and the one that is sold afterwards
        o["later"], _, unit = (o["later"] if ">" in r["new"] else o["now"]).partition("/")
        o["unit"] = float(unit or 1)                                                              # so many shares of that time are one share in the price file
        out.append(o)
    return out


def last_day(days, end, morning):
    """The last day with an open market before the offer ends."""
    return int(np.searchsorted(days, np.datetime64(end), "left" if morning else "right")) - 1


def known(first, changes, day):
    """What was known when `day` began: the first value, or the last change that became public before that day."""
    for when, value in changes:
        first = value if np.datetime64(when) < day else first
    return first


def buying_day(o, days):
    """5 trading days before the end, as the end was known on that morning."""
    for i in range(int(np.searchsorted(days, np.datetime64(o["filed"]), "right")), len(days)):
        end = last_day(days, known(o["ends"], o["moves"], days[i]), o["morning"])
        if i >= end - EARLY:
            return i if i == end - EARLY else None


# ---- prices -------------------------------------------------------------------------------------------------------
def extra_prices(days):
    """{"x:ticker": like `prices`}: what the SEC's lists and the offers' own papers say about stocks that our files don't have."""
    out, place = {}, {str(d): i for i, d in enumerate(days)}
    for r in csv.DictReader(open(EXTRA)):
        x = out.setdefault("x:" + r["who"], np.array([[np.nan] * len(days)] * 2 + [[0.] * len(days), [1.] * len(days)]))
        for k, name in enumerate(("average", "close")):
            if r[name]:
                x[k, place[r["day"]]] = float(r[name])
    return out


def trade(p, i, f):
    """(day, price, the fund's price at the same time) of the first day from i on that has a price. The day's average, or its closing price where that's all there is."""
    for k in range(i, min(i + NEAR + 1, p.shape[1])):
        for own, funds in ((p[0], f[2]), (p[1], f[1])):
            if np.isfinite(own[k]):
                return k, float(own[k]), float(funds[k])


def pair(a, b, i):
    """The last closing prices of two stocks before day i, both from the same day."""
    a, b = (np.where(np.isfinite(p[1]), p[1], p[0]) for p in (a, b))
    for k in range(i - 1, i - 2 - NEAR, -1):
        if k >= 0 and np.isfinite(a[k]) and np.isfinite(b[k]):
            return float(a[k]), float(b[k])


def worth(o, days, i, old, now):
    """What $1.00 of old shares would bring in new shares, as one could know it on the morning of day i."""
    x = pair(old, now, i)
    if x is None:
        return None
    each = (x[1] - (o["minus"] or 0)) / x[0]
    if not o["discount"] or np.datetime64(o["known"]) < days[i]:
        return o["ratio"] * each
    return min(1 / (1 - o["discount"] / 100), known(o["most"], o["raises"], days[i]) * each)


# ---- one offer ----------------------------------------------------------------------------------------------------
def follow(o, old, now, later, f, edge=EDGE, wait=SELL):
    """What the rule makes of one offer: why it didn't buy, or a dictionary with everything that happened."""
    days = f[0]
    end, b = last_day(days, known(o["ends"], o["moves"], days[-1]), o["morning"]), buying_day(o, days)
    if b is None:
        return "no time"
    look, buy = worth(o, days, b, old, now), trade(old, b, f)
    if look is None or buy is None or buy[0] >= end:
        return "missing"
    if buy[1] < LEAST:
        return "too cheap"
    if edge is not None and look < 1 + edge:
        return "not worth it"
    last = worth(o, days, end, old, now)
    sold = trade(later, end + wait, f) if last is None or last >= 1 else trade(old, end, f)
    if last is None or sold is None:
        return "missing"
    got = (o["ratio"] if last >= 1 else 1) * sold[1] * (1 - COST) + old[2][buy[0] + 1:end + 1].sum()
    gain = got / (buy[1] * (1 + COST))
    return dict(company=o["company"], daughter=o["daughter"], bought=str(days[buy[0]]), price=buy[1], worth=look, last=last, how="swapped" if last >= 1 else "sold", sold=str(days[sold[0]]), sale=sold[1],
                gain=gain - 1, fund=sold[2] / buy[2] - 1, lead=gain * (1 - FUND) ** 2 - sold[2] / buy[2], days=(int(buy[0]), int(sold[0])))


def verdict(r):
    """r: the dictionaries of `follow`. The four parts of the pass rule."""
    y, x = np.array([int(v["bought"][:4]) for v in r]), np.array([v["lead"] for v in r])
    era = [float(x[(y >= a) & (y <= b)].mean()) if ((y >= a) & (y <= b)).any() else np.nan for a, b in ERAS]
    rest, often = float(np.sort(x)[:-BEST].mean()) if len(x) > BEST else np.nan, float((y > ERAS[-1][1] - LAST).sum() / LAST)
    ok = (all(e > 0 for e in era) and t_of(x) >= T, float((x > 0).mean()) >= WON, rest > 0, often >= OFTEN)
    return dict(offers=len(x), mean=float(x.mean()), middle=float(np.median(x)), won=float((x > 0).mean()), worst=float(x.min()), best=float(x.max()), t=t_of(x), eras=era, rest=rest, often=often, parts=ok, passed=all(ok))


def account(r, start, part):
    """The lead of a whole account in each year, with at most this part of its money in one offer, and never more than 99 shares."""
    usd = [money(v["price"], part * start) for v in r]
    lead = [sum(u * v["lead"] for u, v in zip(usd, r) if int(v["bought"][:4]) == y) / start for y in range(ERAS[0][0], ERAS[-1][1] + 1)]
    return dict(a_year=float(np.mean(lead)), last=float(np.mean(lead[-LAST:])), dollars=float(np.mean(usd)), ahead=int(sum(x > 0 for x in lead)), behind=int(sum(x < 0 for x in lead)), leads=lead)


# ---- the run ------------------------------------------------------------------------------------------------------
def small_changes(syms):
    """{ticker: [(day, factor)]}: small spin-offs in the price file's own list. `prices` leaves them out, because most of them never went into the older prices."""
    import duckdb
    out = {}
    for s, d, f in duckdb.connect().execute(f"SELECT symbol, report_date, split_factor FROM '{config.data_dir('lab')}/stock_split_events.parquet' ORDER BY 1, 2").fetchall():
        a, b = (float(x) for x in f.split(":"))
        if s in syms and abs(np.log(a / b)) <= SMALL:
            out.setdefault(s, []).append((d, a / b))
    return out


def fitted(p, day, price, days, small=()):
    """The price series in the dollars of the offer's days, or None if it isn't the right one. The papers name a price of some day, and ours has to fit it, with or without the small later changes."""
    i = int(np.searchsorted(days, np.datetime64(day), "right")) - 1
    x = np.array([v for v in p[:2, max(0, i - 1):i + 2].ravel() if np.isfinite(v) and v > 0])
    if not len(x):
        return None
    gap, k = min((abs(x * k / price - 1).min(), k) for k in {1., float(np.prod([f for d, f in small if d > day]))})
    return p * np.array([[k], [k], [1], [1]]) if gap < OFF else None


def ready(rows, f):
    """The offers that count, with their prices: [(offer, old, now, later)], and the ones whose prices are missing."""
    px, days = extra_prices(f[0]), f[0]
    syms = sorted({s for o in rows for s in (o["old"], o["now"], o["later"]) if s and s not in px})
    px |= prices(syms, days)
    small, use, missing = small_changes(syms), [], []
    for o in rows:
        p = {k: px.get(o[k]) for k in ("old", "now", "later")}
        for k, seen in (("old", "seen_old"), ("now", "seen_new")):
            if p[k] is not None and not o[k].startswith("x:"):
                p[k] = fitted(p[k], o["seen"], o[seen], days, small.get(o[k], ())) if o[seen] else None
        if o["later"] == o["now"]:
            p["later"] = p["now"]
        elif p["now"] is not None and p["later"] is not None:                  # the stand-in's last price and the first one of the real new share have to be about the same
            p["later"] = p["later"] / np.array([[o["unit"]], [o["unit"]], [1], [1]])
            end = last_day(days, known(o["ends"], o["moves"], days[-1]), o["morning"])
            a, b = pair(p["now"], p["now"], end + 1), p["later"][1, end + 1:end + 1 + SELL]
            if a is None or not np.isfinite(b).any() or abs(b[np.isfinite(b)][0] / a[0] - 1) > JUMP:
                p["later"] = None
        (use if all(v is not None for v in p.values()) else missing).append((o, p["old"], p["now"], p["later"]))
    return use, missing


def main():
    rows, f = table(), fund()
    good = [o for o in rows if o["small"] == "yes"]
    use, missing = ready(good, f)
    print(f"{len(rows)} offers in the table, {len(good)} serve small owners first, {len(use)} of them have the right prices. Missing: {', '.join(o['company'] + ' ' + o['filed'][:4] for o, *_ in missing)}")
    save = {}
    for name, edge, wait in (("the rule", EDGE, SELL), ("every offer", None, SELL), ("sold after 3 days", EDGE, 3), ("sold after 5 days", EDGE, 5), ("sold after 10 days", EDGE, 10)):
        x = [(o, follow(o, *p, f, edge, wait)) for o, *p in use]
        r, no = [v for _, v in x if isinstance(v, dict)], [(o["company"], o["filed"][:4], v) for o, v in x if isinstance(v, str)]
        v = save[name] = verdict(r) | dict(each=r, no=no)
        print(f"\n{name}: {('PASSED' if v['passed'] else 'failed') if name == 'the rule' else 'for information'}. {v['offers']} offers, {v['often']:.1f} a year in the last {LAST} years. Average {v['mean']:+.2%} over the fund "
              f"(middle {v['middle']:+.2%}, t {v['t']:.1f}), {v['won']:.0%} better than the fund, worst {v['worst']:+.1%}, best {v['best']:+.1%}, without the {BEST} best {v['rest']:+.2%}")
        print(f"   by period {' / '.join(f'{x:+.2%}' for x in v['eras'])}. Parts of the rule: {v['parts']}. Not bought: {no}")
        if name == "the rule":
            for w in r:
                print(f"   {w['company'][:18]:18} > {w['daughter'][:20]:20} bought {w['bought']} at {w['price']:7.2f}, $1.00 brings {w['worth']:.3f}, on the last day {w['last']:.3f}, {w['how']:7} {w['sold']} at {w['sale']:7.2f}: "
                      f"{w['gain']:+7.2%}, fund {w['fund']:+7.2%}, lead {w['lead']:+7.2%}")
            print(f"   most money in offers on one day, with all of $20,000: ${crowd([(*w['days'], money(w['price'], START)) for w in r], f[0]):,.0f}")
            for start in (5000, 10000, START):
                for part in (LIMIT, .25, .5, 1):
                    a = v[f"{start} {part}"] = account(r, start, part)
                    print(f"   ${start:,}, at most {part:.0%} in one offer (on average ${a['dollars']:,.0f}, at most {SHARES} shares): {a['a_year']:+.2%} a year since {ERAS[0][0]}, {a['last']:+.2%} in the last {LAST} years, "
                          f"ahead in {a['ahead']} years, behind in {a['behind']}")
    json.dump(save, open(config.data_dir("lab") / "swaps.json", "w"), indent=1, default=float)


# ---- closing prices of stocks that our price files don't have, from the SEC's lists of shares that weren't delivered in time ----
PAGE = "https://www.sec.gov/data-research/sec-markets-data/fails-deliver-data"
WANTED = (("2004-09-24", "2004-10-25", "VIACOM|BLOCKBUSTER"), ("2006-10-03", "2006-10-27", "CHIPOTLE"), ("2007-02-20", "2007-03-26", "DOMTAR"), ("2008-05-28", "2008-07-03", "LORILLARD|LOEWS|CAROLINA GR"),
          ("2008-07-22", "2008-08-22", "RALCORP"), ("2008-09-02", "2008-10-03", "REINSUR|^759351"), ("2009-12-07", "2010-01-11", "MEAD JOHNSON"), ("2013-01-14", "2013-02-15", "GEORGIA GULF|AXIALL"),
          ("2015-09-18", "2015-10-02", "DOW CHEM"), ("2016-05-09", "2016-06-08", "BAXALTA"))


def lists(client):
    """{(first day, last day) of a list: its address}. The older lists hold three months, the newer ones half a month."""
    out = {}
    for link in re.findall(r'href="([^"]+\.zip)"', client.get(PAGE, raw=True).decode("utf-8", "replace")):
        url, name = link if link.startswith("http") else "https://www.sec.gov" + link, link.rsplit("/", 1)[-1].lower()
        if m := re.search(r"(20\d\d)_?q([1-4])", name):
            y, q = m[1], int(m[2])
            out[f"{y}-{3 * q - 2:02d}-01", f"{y}-{3 * q:02d}-31"] = url
        elif m := re.search(r"(20\d\d)(\d\d)([ab]?)", name):
            out[f"{m[1]}-{m[2]}-{'16' if m[3] == 'b' else '01'}", f"{m[1]}-{m[2]}-{'15' if m[3] == 'a' else '31'}"] = url
    return out


def sec_closes(say=print):
    """Prints one line for each wanted stock and day: the day on the list, ticker, number of the stock, name, closing price of the day before. Only runs where CONTACT_EMAIL is set, because the SEC asks for it."""
    from .sources.sec import SEC
    client = SEC(config.load())
    if client.ready():
        sys.exit(client.ready())
    have = lists(client)
    say(f"LISTS {len(have)}, from {min(have)[0]} to {max(have)[1]}")
    for (a, b), url in sorted(have.items()):
        want = [w for w in WANTED if w[0] <= b and w[1] >= a]
        if not want:
            continue
        n = 0
        with zipfile.ZipFile(BytesIO(client.get(url, raw=True))) as z:
            for line in (x for f in z.namelist() for x in z.read(f).decode("latin-1").splitlines()):      # the older ones have one file for each month
                x = line.split("|")
                if len(x) < 6 or not x[0].isdigit():
                    continue
                d = f"{x[0][:4]}-{x[0][4:6]}-{x[0][6:]}"
                if any(w[0] <= d <= w[1] and re.search(w[2], f"{x[1]} {x[4].upper()}") for w in want):
                    n += 1
                    say("ROW", d, x[2], x[1], x[4], x[5], sep="|")
        say(f"LIST {a} {url.rsplit('/', 1)[-1]}: {n} lines")


if __name__ == "__main__":
    sec_closes() if sys.argv[1:] == ["prices"] else main()
