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
  - Our price files don't have some companies that were bought up later. The SEC publishes a list of shares that weren't delivered in time, and next to each stock stands its closing price of the day before.
    Where our files have nothing, I take that closing price, or the average price of the day that the offer's own papers name. If a stock has no price on a day, the next day with one counts, at most 3 trading
    days later.
  - "The offer ends" means the last day on which the market was open before the end. An offer that ends at 8:00 in the morning ended for us the day before.
  - Dividends of the new shares before they're sold don't count, because it depends on the day of delivery who gets them."""
import re
import sys
import zipfile
from io import BytesIO

from . import config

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
    if sys.argv[1:] == ["prices"]:
        sec_closes()
