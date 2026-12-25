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

IT PASSES IF, for early or for late (2 tries),
  1. the average result is above 0 in 2001 to 2008, in 2009 to 2017 and in 2018 to 2026, and its t over all offers is at least 3, and
  2. a $20,000 account that uses every offer is ahead of the fund in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3, and
  3. the average is still above 0 without the 10 best offers, and
  4. there were at least 5 usable offers a year in the last 10 years. Fewer wouldn't be worth the work.
If both pass, the one with the bigger yearly lead is built into the program, as a part of its own that tells you in plain words what to buy and what to answer. The practice
account then books a result only when the company has published its final price.

ONLY FOR INFORMATION, they decide nothing: every offer without the 1% condition, the result without the 10% limit, offers without the rule for small owners, and offers that pay
with shares of another company.

THE CATCHES. The lead is a number of dollars. It gets smaller as a part of the money when the account grows. Companies that died later are missing from the price file; how many is
shown. And in real life you have to tell your broker that you want to take part, and not every broker makes that easy.

A pass is still only a past-data test. The live record is the real exam."""
import csv
import os

import numpy as np

from . import config, lab_wide as W

TABLE = os.path.join(os.path.dirname(__file__), "lab_offers.csv")
START, LIMIT, SHARES, LEAST, EDGE = 20000, .10, 99, 5.5, .01
COST, FUND, BACK, LOOK, LATE, OFF = .001, .0001, 5, 3, 5, .03          # each trade, the fund's trades, days until the money is back, days before the end to look, days before the end for "late", largest gap between two prices
ERAS = ((2001, 2008), (2009, 2017), (2018, 2026))
T, YEARS, BEST, OFTEN = 3, .75, 10, 5
NUMBERS = ("low", "high", "pct", "nav", "paid", "seen_price")


# ---- the facts ----------------------------------------------------------------------------------------------------
def table():
    out = []
    for r in csv.DictReader(open(TABLE)):
        out.append({k: (float(v) if v else None) if k in NUMBERS else v for k, v in r.items()})
    return out


def expected(o):
    return (o["low"] + o["high"]) / 2 if o["kind"] != "nav" else o["pct"] / 100 * o["nav"] if o["nav"] else None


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


def prices(syms, days):
    """{ticker: (average, close, dividend) of every fund day, in the dollars of that day}. nan where there was no price."""
    import duckdb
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
        cut, x = splits.get(s, []), np.full((3, len(days)), np.nan)
        x[2] = 0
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
def follow(o, p, f, late=False, edge=EDGE):
    """What the rule makes of one offer. p: the stock (average, close, dividend), f: the fund (days, close, average).
    Returns why it didn't buy, or (day of the purchase, price, result minus the fund, how it ended)."""
    days, fc, fa = f
    avg, close, div = p
    end = np.searchsorted(days, np.datetime64(o["ended"]), "right") - 1    # the last trading day of the offer
    b = end - LATE if late else np.searchsorted(days, np.datetime64(o["filed"]), "right")
    if b >= end or end >= len(days):
        return "no time"
    want, cost = expected(o), avg[b] * (1 + COST)
    if want is None or not np.isfinite(cost):
        return "missing"
    if avg[b] < LEAST:
        return "too cheap"
    if edge is not None and cost > want * (1 - edge):
        return "too expensive"
    look, most = end - LOOK, o["high"] if o["kind"] != "nav" else want
    stop = np.searchsorted(days, np.datetime64(o["stopped"]), "right") if o["stopped"] else None
    if look > b and close[look] > most and (stop is None or look < stop):
        out, how, got = look + 1, "sold in the market", avg[look + 1] * (1 - COST)
    elif stop is not None:
        out, how, got = stop, "called off", avg[min(stop, len(days) - 1)] * (1 - COST)
    else:
        out, how, got = end, "paid", o["paid"]
    back = out + BACK if how == "paid" else out
    if got is None or not np.isfinite(got) or back >= len(days):
        return "missing"
    gain = (got + div[b + 1:out + 1].sum()) / cost - 1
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
