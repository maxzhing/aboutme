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
