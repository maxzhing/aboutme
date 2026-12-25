"""The lab, fourteenth round: stocks that were thrown out of the S&P 500. `python -m engine.lab_dumped`

THE PLAN, written down and committed before any result (December 25, 2026).

Why this one. When a company leaves the S&P 500, every index fund has to sell it, at whatever price it gets. Nobody asks if it's cheap. So the price can fall too far and come back later.
That's a reason for a lead that has nothing to do with guessing. Researchers wrote about it (Arnott, Kalesnik and Wu, 2018: in the 12 months after the change, the stocks that were thrown out did
over 22% better than those that came in). All older tests here couldn't look at it, because the free price files leave out most companies that failed later, and companies that get thrown out fail
often.

NEW DATA WITH THE FAILED COMPANIES IN IT. Vanguard's index funds have to publish every stock they own, with the number of shares and the value, in their official reports at the SEC: twice a
year from the end of 1993, and every quarter from September 2004. Value divided by shares is the price, also for Enron and Lehman. The reports come from an open copy of the SEC's daily feed on
Hugging Face (lfqian/sec-edgar-feed). `engine/lab_reports.py` reads the tables, and the values of all stocks in a table have to add up to the total that the report prints.

WHICH STOCKS. A stock counts if Vanguard's S&P 500 funds owned it in one report and sold it before the next one (a leftover of less than 40% counts as sold), and another Vanguard index fund still
owns it in that next report. So the company goes on, and only the S&P 500 funds had to sell. That includes parts that a big company gave to its owners and that didn't stay in the S&P 500.
It doesn't count if
  - another company had already agreed to buy it by that day, because then the price can't move any more,
  - it was only a second kind of share (class A, class B, a preferred share) of a company that stayed in, or
  - it cost less than $5.50.
Foreign companies that left the S&P 500 drop out too, because the other funds only own companies from the United States.

THE RULE. Nothing is searched. It buys at the price in that next report, which is up to 6 months after the stock was thrown out until 2004, and up to 3 months from then on. At every report the
money is split again: every stock it owns gets the same part, but never more than 10% of the account, and what's left is in the fund. Every trade costs 0.10%. 2 tries:
  one year      It keeps each stock for 1 year.
  three years   It keeps each stock for 3 years.
Dividends are left out on both sides, because nobody knows them for the failed companies. The fund is the S&P 500 without dividends.

WHAT HAPPENED TO THOSE THAT DISAPPEAR while the rule owns them is looked up in the companies' own filings and written into the table before the first run:
  bought by another company   They count with the price that the buyer paid, or with their last price in a report if no filing tells it.
  failed                      They count as worth nothing.
  dropped by all the funds    but still there: they count with their last price in a report, or as worth nothing if that was under $1.
From then on the money is in the fund. Splits are taken from the number of shares that the funds own, and checked.

IT PASSES IF, for one year or for three years (2 tries),
  1. the average lead over the fund, stock by stock, is above 0 for those bought until 2004, from 2005 to 2014, and from 2015 on, and
  2. the account is ahead of the fund in at least 3 of 4 calendar years, and the t of its yearly leads is at least 3, and
  3. the average is still above 0 without the 10 best stocks, and
  4. there were at least 5 such stocks a year in the last 10 years.
If it passes, it becomes a part of its own in the program: a stock that is thrown out and goes on is bought on the next morning run.

ONLY FOR INFORMATION, none of it decides: the same without the $5.50 limit, and the stocks that came into the S&P 500.

A pass is still only a past-data test. The live record is the real exam."""
from __future__ import annotations
