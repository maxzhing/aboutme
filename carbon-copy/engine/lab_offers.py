"""The lab, eleventh round: offers that only a small owner can use fully. `python -m engine.lab_offers`

THE PLAN, written down and committed before any price was put next to an offer (December 25, 2026).

Why this one. Ten rounds looked for better guesses about prices, and a guess needs many years to prove that it wasn't luck. This round looks for a written promise instead.
Now and then a company offers to buy back a part of its own stock until a fixed day, at one price, or at a price it picks from a range when the offer ends. If too many owners
want to sell, everybody gets only a part bought. But many offers have a rule for small owners: whoever has fewer than 100 shares and offers all of them is bought completely, and
first. For a big fund 99 shares are nothing, so nobody big takes this away. For a $20,000 account 99 shares are something. That's the reason why the money could still be there.

WHICH OFFERS COUNT. Everything is read from the offer's own papers at the SEC:
  a. form SC TO-I (a company's offer for its own stock), filed from January 2001 on,
  b. it pays money, for the company's normal stock, units or fund shares, and we have that stock's prices,
  c. owners of fewer than 100 shares go first, also those who buy after the offer was announced. (Some offers only help people who owned the stock before. Those don't count.)
  d. the stock costs at least $5.50, like everything this program may buy.

THE RULE. Nothing is searched. The expected price is the offered price. For a range it's the middle. For a fund that pays a part of what its holdings are worth, it's that part of
the last value written in the offer.
  early   It buys on the first trading day after the filing's date, at that day's average price, if that price with its cost is at least 1% below the expected price.
  late    The same, but it buys 5 trading days before the offer ends.
  Both buy 99 shares, but never for more than 10% of the account, the limit the program already has: at most $2,000 of $20,000, in whole shares. Each trade costs 0.10%.
  All shares are offered "at whatever price the company picks". One exception: if the closing price 3 trading days before the end is higher than the most the offer can pay,
  the shares are sold in the market the next day, at that day's average price.
  If the company calls the offer off, they are sold on the trading day after that became public.
  The money comes back 5 trading days after the end, and earns nothing until then. All other money is in the fund the whole time.
  An offer's result is its profit minus what the fund did with the same money, from the day it bought until the day the money is back.

HOW IT'S READ. The papers come from open copies of the SEC's files on Hugging Face (alea-institute's list, lfqian's daily feed until December 4, 2026). A program reads the terms, and the price that
was paid in the end from the company's last amendment. I check the reading against the text. The finished table is committed as engine/lab_offers.csv before any price is put
next to it. The papers also say what the stock cost on some day before. If our price of that day is more than 3% off, the offer counts as missing. Missing offers are counted
and shown, never guessed.
  Added while the table was made, still before any result: (1) The first list turned out to leave out most companies that no longer exist, so the filings are now taken from the daily
  feed itself. (2) Prices come from two files: the open one (1994 until today) and the starter kit's (until November 2020), which still has many companies that disappeared later.
  (3) Some offers were changed on the way. A new price counts from the day after it was announced, and "late" counts its 5 days from the end as it was known then. (4) If the papers name no
  price of the stock, nothing can be checked, so the offer counts as missing.
  Corrected after the first run: Herbalife split its stock in two during its offer of 2018, and the old price range had been compared with the new, half as high price. The table now has the
  price range that the company itself named after the split, and the code counts two shares for one. Nothing else was changed. Both versions had failed before it, for the same reason.
  Corrected again for round seventeen, when every paper was read a second time (engine/lab_lost.py), and once more when the program that reads new offers was tried on these old ones: 13 lines of offers
  that this round used, mostly wrong last days, and one wrong final price (Corcept, 2021). Late has 102 offers instead of 104 and +3.91% instead of +3.98%, early stays at 106 and +3.4%. Both still fail
  for the same reason.
  Corrected a third time (engine/lab_tax.py): Canada keeps a part of the money when a Canadian company buys back its shares. XBiotech (2020), the best offer of all, is one of these, and the program leaves them out now.
  Without it late has 101 offers, +3.6% on average, and a $20,000 account is ahead by 1.0% a year instead of 1.1%.

IT PASSES IF, for early or for late (2 tries),
  1. the average result is above 0 in 2001 to 2008, in 2009 to 2017 and in 2018 to 2026, and its t over all offers is at least 3, and
  2. a $20,000 account that uses every offer is ahead of the fund in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3, and
  3. the average is still above 0 without the 10 best offers, and
  4. there were at least 5 usable offers a year in the last 10 years. Fewer wouldn't be worth the work.
If both pass, the one with the bigger yearly lead is built into the program, as a part of its own that tells you in plain words what to buy and what to answer. The practice
account then books a result only when the company has published its final price.

ONLY FOR INFORMATION, they decide nothing: every offer without the 1% condition, and the result without the 10% limit. (Planned too, but not made: offers without the rule for small
owners, and offers that pay with shares of another company. The table doesn't have what would be needed.)

THE CATCHES. The lead is a number of dollars. It gets smaller as a part of the money when the account grows. Companies that died later are missing from the price file; how many is
shown. And in real life you have to tell your broker that you want to take part, and not every broker makes that easy.

A pass is still only a past-data test. The live record is the real exam."""
import csv
import json
import os
from collections import Counter

import numpy as np

from . import config, history, lab_wide as W

TABLE = os.path.join(os.path.dirname(__file__), "lab_offers.csv")
START, LIMIT, SHARES, LEAST, EDGE = 20000, .10, 99, 5.5, .01
COST, FUND, BACK, LOOK, LATE, OFF = .001, .0001, 5, 3, 5, .03          # each trade, the fund's trades, days until the money is back, days before the end to look, days before the end for "late", largest gap between two prices
ERAS = ((2001, 2008), (2009, 2017), (2018, 2026))
T, YEARS, BEST, OFTEN = 3, .75, 10, 5
SMALL, TWICE, NEAR, TINY = .1, 10, 3, .0004                             # a split changes the price by more than this; the same split within so many days is one split; the jump can be some days off
NUMBERS = ("low", "high", "pct", "nav", "new_low", "new_high", "paid", "seen_price")


# ---- the facts ----------------------------------------------------------------------------------------------------
def table(path=TABLE):
    out = []
    for r in csv.DictReader(open(path)):
        out.append({k: (float(v) if v else None) if k in NUMBERS else v for k, v in r.items()})
    return out


def terms(o, day):
    """The lowest and the highest price the offer could pay, as it was known at the start of `day`. Some companies changed their price on the way."""
    if o["kind"] == "nav":
        return (o["pct"] / 100 * o["nav"],) * 2 if o["nav"] else (None, None)
    return (o["new_low"], o["new_high"]) if o["changed"] and np.datetime64(o["changed"]) < day else (o["low"], o["high"])


def expected(o, day):
    low, high = terms(o, day)
    return (low + high) / 2 if low else None


def fund():
    """The S&P 500 fund with its dividends: days, end of the day, average of the day."""
    a, b = (np.load(config.data_dir("lab") / f"wide_{k}.npz") for k in ("old", "new"))
    da, db = (z["days"].astype("datetime64[D]") for z in (a, b))
    i = np.searchsorted(db, da[-1])                                        # the day on which the second file takes over
    f = a["spy"][-1] / b["spy"][i]
    return np.concatenate([da, db[i + 1:]]), np.concatenate([a["spy"], b["spy"][i + 1:] * f]), np.concatenate([a["spy_avg"], b["spy_avg"][i + 1:] * f])


def later(splits, day):
    """By how much a price of that day has to be multiplied to get what the stock really cost then."""
    return float(np.prod([f for d, f in splits if d > day]))


def real_splits(splits, bars):
    """Only the splits that the price file has worked into its older prices. Some are listed twice, and for some the old prices were never changed: there the price still jumps on that day.
    Factors close to 1 are no splits but rights to buy new shares, and the file leaves them out."""
    out, day, close = [], [b[0] for b in bars], np.array([b[3] for b in bars], float)
    move = np.log(close[:-1] / close[1:])
    for d, f in splits:
        i = int(np.searchsorted(day, d)) - 1
        near = move[max(0, i - NEAR):i + NEAR + 1]
        jumps = len(near) and np.abs(near - np.log(f)).min() < abs(np.log(f)) / 2
        twice = any(abs(f / g - 1) < .001 and (np.datetime64(d) - np.datetime64(e)).astype(int) < TWICE for e, g in out)
        if abs(np.log(f)) > SMALL and not jumps and not twice:
            out.append((d, f))
    return out


def kit_prices(syms, days):
    """The same from the starter kit's file, which ends in November 2020. It still has many companies that were bought or closed later. Its tickers are written in small letters."""
    root = os.path.join(history.folder(), "us")
    cal = np.array([x.strip() for x in open(os.path.join(root, "calendars", "day.txt")) if x.strip()], "datetime64[D]")
    place = np.searchsorted(days, cal)
    here = (place < len(days)) & (days[np.minimum(place, len(days) - 1)] == cal)

    def read(s, f):
        x, v = np.fromfile(os.path.join(root, "features", s, f + ".day.bin"), "<f4").astype(float), np.full(len(cal), np.nan)
        a = int(x[0])
        e = min(len(cal), a + len(x) - 1)
        v[a:e] = x[1:1 + e - a]
        return v
    out = {}
    for s in syms:
        if not os.path.isdir(os.path.join(root, "features", s)):
            continue
        h, l, c, f = (read(s, k) for k in ("high", "low", "close", "factor"))
        f[f <= 0] = np.nan
        with np.errstate(all="ignore"):
            raw, avg = c / f, (h + l + c) / 3 / f
            on = np.where(np.isfinite(raw))[0]
            paid = np.zeros(len(cal))
            part = 1 - f[on[:-1]] / f[on[1:]]                              # the file holds prices after dividends; the factor between them and the real price moves on the day of a dividend
            paid[on[1:]] = np.where((part > TINY) & (part < SMALL), part * raw[on[:-1]], 0)
        x = np.full((4, len(days)), np.nan)
        x[2], x[3] = 0, 1                                                  # no company in this file split its stock during an offer
        x[0, place[here]], x[1, place[here]], x[2, place[here]] = avg[here], raw[here], paid[here]
        out[s] = x
    return out


def prices(syms, days):
    """{ticker: (average, close, dividend, how many shares of today one share of that day has become) of every fund day, in the dollars of that day}. nan where there was no price."""
    import duckdb
    small = [s for s in syms if s != s.upper()]
    if small:
        return kit_prices(small, days) | prices([s for s in syms if s == s.upper()], days)
    q, at = duckdb.connect(), str(config.data_dir("lab"))
    q.execute("CREATE TABLE s (symbol VARCHAR)")
    q.executemany("INSERT INTO s VALUES (?)", [(s,) for s in syms])
    splits, paid, bars = {}, {}, {}
    for s, d, f in q.execute(f"SELECT symbol, report_date, split_factor FROM '{at}/stock_split_events.parquet' SEMI JOIN s USING (symbol) ORDER BY 1, 2").fetchall():
        a, b = f.split(":")
        splits.setdefault(s, []).append((d, float(a) / float(b)))
    for s, d, a in q.execute(f"SELECT symbol, report_date, amount::DOUBLE FROM '{at}/stock_dividend_events.parquet' SEMI JOIN s USING (symbol) ORDER BY 1, 2").fetchall():
        paid.setdefault(s, []).append((d, a))
    for s, d, h, l, c in q.execute(f"SELECT symbol, report_date, high::DOUBLE, low::DOUBLE, close::DOUBLE FROM '{at}/stock_prices.parquet' SEMI JOIN s USING (symbol) WHERE close > 0 ORDER BY 1, 2").fetchall():
        bars.setdefault(s, []).append((d, h, l, c))
    place, out = {str(d): i for i, d in enumerate(days)}, {}
    for s, b in bars.items():
        cut, x = real_splits(splits.get(s, []), b), np.full((4, len(days)), np.nan)
        x[2], x[3] = 0, [later(cut, str(d)) for d in days]
        for d, h, l, c in b:
            if d in place:
                f = later(cut, d)
                x[:2, place[d]] = (h + l + c) / 3 * f, c * f
        for d, a in W.split_dividends(paid.get(s, []), cut):
            if d in place:
                x[2, place[d]] += a * later(cut, d)
        out[s] = x
    return out


# ---- one offer ----------------------------------------------------------------------------------------------------
def follow(o, p, f, late=False, edge=EDGE, b=None):
    """What the rule makes of one offer. p: the stock (average, close, dividend, shares), f: the fund (days, close, average). b: buy on this day instead (engine/lab_first.py).
    Returns why it didn't buy, or (day of the purchase, price, result minus the fund, how it ended)."""
    days, fc, fa = f
    avg, close, div, shares = p
    end = np.searchsorted(days, np.datetime64(o["ended"]), "right") - 1    # the last trading day of the offer
    if b is None:
        b = np.searchsorted(days, np.datetime64(o["planned"] or o["ended"]), "right") - 1 - LATE if late else np.searchsorted(days, np.datetime64(o["filed"]), "right")    # planned: the end as it was known then
    stop = np.searchsorted(days, np.datetime64(o["stopped"]), "right") if o["stopped"] else None                          # the first trading day after it was called off
    if b >= end or end >= len(days) or (stop is not None and stop <= b):
        return "no time"
    want, cost = expected(o, days[b]), avg[b] * (1 + COST)
    if want is None or not np.isfinite(cost):
        return "missing"
    if avg[b] < LEAST:
        return "too cheap"
    if edge is not None and cost > want * (1 - edge):
        return "too expensive"
    look, most = end - LOOK, terms(o, days[end - LOOK] + np.timedelta64(1, "D"))[1]
    if look > b and close[look] > most and (stop is None or look < stop):
        out, how, got = look + 1, "sold in the market", avg[look + 1] * (1 - COST)
    elif stop is not None:
        out, how, got = stop, "called off", avg[min(stop, len(days) - 1)] * (1 - COST)
    else:
        out, how, got = end, "paid", o["paid"]
    back = out + BACK if how == "paid" else out
    if got is None or not np.isfinite(got) or back >= len(days):
        return "missing"
    gain = (got * shares[b] / shares[out] + (div * shares[b] / shares)[b + 1:out + 1].sum()) / cost - 1        # if the stock was split on the way, one share became more
    return b, avg[b], gain - ((fc[back] if how == "paid" else fa[back]) / fa[b] * (1 - FUND) ** 2 - 1), how


def money(price, limit=LIMIT * START):
    """Dollars in one offer: at most 99 whole shares, at most a tenth of the account."""
    each = price * (1 + COST)
    return min(SHARES, int(limit / each) if limit else SHARES) * each


def t_of(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1) * len(x) ** .5) if len(x) > 2 and x.std() > 0 else 0.


def verdict(r):
    """r: [(year, dollars in it, result minus the fund)]. The four parts of the pass rule."""
    y, usd, x = (np.array(v, float) for v in zip(*r))
    lead = np.array([(usd * x)[y == k].sum() / START for k in range(ERAS[0][0], ERAS[-1][1] + 1)])
    era = [float(x[(y >= a) & (y <= b)].mean()) if ((y >= a) & (y <= b)).any() else np.nan for a, b in ERAS]
    last = float((y > ERAS[-1][1] - 10).sum() / 10)
    rest = float(np.sort(x)[:-BEST].mean()) if len(x) > BEST else np.nan
    ok = (all(e > 0 for e in era) and t_of(x) >= T, (lead > 0).mean() >= YEARS and t_of(lead) >= T, rest > 0, last >= OFTEN)
    return dict(offers=len(x), mean=float(x.mean()), middle=float(np.median(x)), won=float((x > 0).mean()), worst=float(x.min()), t=t_of(x), eras=era, rest=rest, often=last,
                lead=float(lead.mean()), leads=lead.tolist(), ahead=float((lead > 0).mean()), t_years=t_of(lead), parts=ok, passed=all(ok))


# ---- the run ------------------------------------------------------------------------------------------------------
def fits(o, p, days):
    """Is it the right price series? The papers name a price of some day. Ours must be within 3% of it."""
    i = np.searchsorted(days, np.datetime64(o["seen"]), "right") - 1
    near = [p[1][k] / o["seen_price"] for k in (i - 1, i, i + 1) if i >= 0 and 0 <= k < len(days) and np.isfinite(p[1][k])]
    return bool(near) and min(abs(x - 1) for x in near) < OFF


def crowd(r, days):
    """The most money that was in offers on one day. r: [(day bought, day the money was back, dollars)]"""
    x = np.zeros(len(days) + 1)
    for a, b, usd in r:
        x[a] += usd
        x[b] -= usd
    return float(np.cumsum(x).max())


def main():
    rows, f = table(), fund()
    good = [o for o in rows if o["count"] == "yes"]
    px = prices(sorted({o["symbol"] for o in good if o["symbol"]}), f[0])
    use = [o for o in good if o["symbol"] in px and o["seen_price"] and fits(o, px[o["symbol"]], f[0])]
    print(f"{len(rows)} offers with a rule for small owners in the table, {len(good)} count under the plan (a to c), {len(use)} of them have the right prices.")
    for k, part in (("with prices", use), ("without prices", [o for o in good if o not in use])):       # is there something special about the missing ones? Known from the papers alone
        r = [(o["paid"] - o["low"]) / (o["high"] - o["low"]) for o in part if o["kind"] == "range" and o["paid"] and o["high"] > o["low"]]
        print(f"   {k}: called off {np.mean([bool(o['stopped']) for o in part]):.0%}, paid on average at {np.mean(r):.0%} of the way from the lowest to the highest price ({len(r)} ranges)")
    save = {}
    for name, late, edge, limit in (("early", False, EDGE, LIMIT * START), ("late", True, EDGE, LIMIT * START), ("early, every offer", False, None, LIMIT * START), ("late, every offer", True, None, LIMIT * START),
                                    ("early, always 99 shares", False, EDGE, None), ("late, always 99 shares", True, EDGE, None)):
        got, why, how, busy, each = [], Counter(), Counter(), [], []
        for o in use:
            x = follow(o, px[o["symbol"]], f, late, edge)
            if isinstance(x, str):
                why[x] += 1
                continue
            b, price, result, end = x
            usd = money(price, limit)
            got.append((int(str(f[0][b])[:4]), usd, result))
            busy.append((b, min(np.searchsorted(f[0], np.datetime64(o["ended"])) + BACK, len(f[0]) - 1), usd))
            how[end] += 1
            each.append((o["company"], o["filed"], end, round(float(price), 2), round(result, 4), str(f[0][b]), str(f[0][busy[-1][1]])))      # the last two: the day it was bought, the day the money was back
        v = save[name] = verdict(got)
        v["how"], v["not"], v["each"] = dict(how), dict(why), each
        print(f"\n{name}: {('PASSED' if v['passed'] else 'failed') if name in ('early', 'late') else 'for information'}. {v['offers']} offers, {v['often']:.1f} a year in the last 10 years. Average {v['mean']:+.2%} over the fund (middle {v['middle']:+.2%}, "
              f"t {v['t']:.1f}), {v['won']:.0%} better than the fund, worst {v['worst']:+.0%}, without the 10 best {v['rest']:+.2%}")
        print(f"   by period {' / '.join(f'{x:+.2%}' for x in v['eras'])}. Account: {v['lead']:+.2%} a year over the fund, ahead in {v['ahead']:.0%} of years, t {v['t_years']:.1f}. Most money in offers on one day ${crowd(busy, f[0]):,.0f}")
        print(f"   ended: {dict(how)}. Not bought: {dict(why)}. Parts of the rule: {v['parts']}")
        print("   lead by year:", " ".join(f"{ERAS[0][0] + i} {x:+.1%}" for i, x in enumerate(v["leads"])))
    json.dump(save, open(config.data_dir("lab") / "offers.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
