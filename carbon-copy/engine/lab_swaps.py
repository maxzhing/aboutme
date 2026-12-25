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
I found 34 offers of kind a.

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

A pass is still only a past-data test."""
