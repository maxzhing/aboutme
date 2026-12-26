# Progress

Every phase is built, and the program has run by itself on GitHub since December 23, 2026: every morning after a trading day, and every hour while the market is open. The keys, the contact address for the SEC and the passphrase are in place, so it needs
nothing from you. One thing only you can find out: what your broker takes for a "tender offer", before the first special offer on January 11, 2027.

| Phase | State | Proof |
|---|---|---|
| 0 Setup | Built, with your keys | `carbon setup` makes one real call per source. The starter time machine gives every number in section 13 |
| 1 Data | Built, and checked on real filings | Apple, Microsoft, Walmart, Johnson & Johnson, Exxon and Nvidia: sales, profit and free cash flow all match their yearly reports, as of the day after filing. Market values match 14 of 15 known ones within 4% |
| 2 Rider, short term, analysts | Built | Same 10 and 5 stocks as the starter kit on 12 month ends. The exact-answer and no-peeking tests pass |
| 3 Skill test, time machine | Built and passing | Tables below |
| 4 Accounts, brakes, ledger | Built | A demo year runs in 50 seconds, and changing one old byte is detected |
| 5 App | Built, then redesigned | More than 90 states, each on phone and desktop, light and dark, plus the motion: `node tests/app_check.mjs` |
| 6 News, Ripple, Crowd, Candles, X | Built | 48 hand-labeled headlines. FinBERT gets the tone right on 20 of 21 clear ones. X stops exactly at its cap, and spends nothing at 0 |
| 7 Boom radar | Built, and run for real once | All 12 themes got a stage with evidence in 10 minutes. arXiv, Hacker News, Bluesky and USAspending answered |
| 8 Learning | Built | A made-up year matches the trust formula. `engine/starter_brain.json` lists every exam |
| 9 Schedule, locked page | Built. The schedule on your own computer is switched off, because GitHub does the work (next line) | The page is online and opens with your passphrase |
| Extra: runs without your computer | Runs on GitHub since December 23, 2026. By December 26 it had bought its first stocks and made its first weekly decision, and all 5 links of its record add up | `.github/workflows/morning.yml` and `engine/cloud.py`. Ten made-up mornings on empty machines keep one unbroken record (`tests/test_cloud.py`) |
| Extra: an email when there's something to do | On since December 25, 2026, because the owner said yes | `engine/letter.py`. GitHub sends it, so it costs nothing. In the practice year it would have sent 68, and no thing came twice (`tests/test_letter.py`) |
| 10 Review | Done | A second reviewer found 14 gaps. All are fixed or listed below, with a test for each fix in `tests/test_review.py` |

## How good is it? (asked for on December 24, 2026)

The first screen answers it now, in two parts that never mix:

- **Real:** how many of the stocks it owns or sold did better than the fund, and how many of its 30 best ideas of each morning did, 1 month, 3 months and a year later, next to all stocks it scored. The first morning was December 23, 2026, so the first answers come on January 26 and March 26, 2027. Until 252 days are checked, it says "Too early to tell".
- **Past-data test** (more than 39,799 recipes were tried, and the best of many tries is partly luck):

| | The AI | The fund | Random stocks |
|---|---|---|---|
| Short term, per year, 1999 to 2026 | 14.1% | 7.9% | 10.3% |
| Long term as it really runs, per year, April 2012 to 2026 | 14.7% | 13.1% | 7.2% |
| Long term with S&P 500 companies only, per year, 2010 to 2026 | 13.7% | 13.0% | 10.2% |
| Short term: picks that beat the fund (5,385 picks) | 53% | | 50% |
| Long term, the Rider's half only: picks that beat the fund (10,770 picks) | 51% | | 48% |

`engine/lab_right.py` measures it. Companies that failed are missing from the old prices, which flatters all of it. Long term is a little ahead of the fund, and that's a tie: one small correction (one-time gains, below) moved it from 12.4% to 13.8% in one night, and on the list that it really uses it made 13.4% to 15.9%, only because it decided on another day of the week (round 32). Since 2021 it was behind there. Without its two newest clues, famous investors and Congress, it made 13.5% with S&P 500 companies. Alone, the Rider made 11.3% a year from 1999 on, and random stocks from its list 11.2%: no skill to see there.

These are the numbers with the right list of S&P 500 companies (next section). The fairest test of short term, with all the companies that failed, says 9.2% against 9.3% for the fund (round 30 below). The first page shows both.

## The old tests had looked into the future (found and fixed on December 26, 2026)

**What was wrong.** The starter kit's list says that 515 companies joined the S&P 500 on January 1, 1999. For many that isn't true: Amazon joined in 2005, eBay in 2002, Google in 2006, Mastercard in 2008. A company gets into the index because it did well. So every old test that picked "S&P 500 companies as they were on that day" could buy later's winners years too early. Rule 1 forbids that, and it was in every time machine run, the odds card, the training and the searches.

**How it was found.** Short term made 15.8% a year in the older tests and only 9.2% in round 30. To find out why, the two lists of companies were compared, and they didn't fit. Vanguard's S&P 500 fund has named every stock it owns in its reports since 1994, and it didn't own Amazon before 2005. In 1999, 88 of the 306 companies on the old list with a price weren't in the index yet, and 22 real members were missing. In 2001 it was 84 too many, in 2003 72, in 2005 67, in 2007 48, in 2008 35, in 2009 16, in 2010 6, and later 3 at most.

**What was done.** `engine/lab_members.py` works out when each company really was in the index: a ticker belongs to the company in the fund's reports whose price moved the same way. Its result is in `engine/lab_members.csv`. The kit's own files stay as they came. Then everything that had used the old list was measured again, and the plan for that was committed first (`engine/lab_fresh.py`).

| | With the wrong list | With the right list | The fund |
|---|---|---|---|
| Short term, a year, 1999 to 2026 | 15.8% | 14.1% | 7.9% |
| Long term, a year, 2010 to 2026 | 13.3% | 12.4% | 13.0% |
| Short term's chance to beat the fund in 10 years (odds card) | 100 of 100 | 98 of 100 | |
| Long term's chance to beat the fund in 10 years (odds card) | 95 of 100 | 78 of 100 | |
| Today's short term, all four periods in a row from $20,000 | $1,399,103 | $727,498 | $166,956 |
| Best of the 3,456 recipes in 2001 to 2012 | $173,008 to $666,516 | $57,084 to $100,559 | about $27,000 |
| Short term with S&P 500 companies only (round 7) | passed | failed | |

- **No conclusion got better, and one flipped.** "S&P 500 companies only" had passed for short term and fails now. It stays for one reason only: its deepest falls were smaller (section "Which stocks should it pick from?").
- **The live program was never touched by this,** because it uses today's list. Only its starting votes and the shadow brain came from the old training. The same training ran again on the right list, and the votes moved by at most 3 of 100 points (section "Time machine"). No test result was used to choose that: it's the same formula on corrected data. Nobody changes the live votes by hand. The next monthly learning, on January 2, 2027, starts from the new ones and moves the live votes there, by at most 2 points each like every month.
- **Two leftovers of the old list** turned up on the way: a stored file with company reports, and the table of how many of the old companies have prices (69% in 2001, and really 50%). Both are fixed.
- Long term's 12.4% is the effect of the list alone. With the one-time gains corrected in the same night (section "A mistake that was found and fixed") it was 13.8%, and with the next section's correction it's 13.7%.
- Not touched by it: the tests on the long list of 1,750 stocks, on Hong Kong, on the fund's own reports (rounds 14, 15 and 30), on funds and on special offers.

## The old test for 2021 to 2026 knew later dividends (found and fixed on December 26, 2026)

**What was wrong.** To say how much a company is worth, the old test took its number of shares times its price. For the years from 2021 on it took a price that had all later dividends taken out already. So in 2021 a company that would pay a lot until 2026 looked cheaper than it was. That's a small look into the future, and rule 1 forbids it. The live AI always used the real price. The years before 2021 were right too.

**How it was found.** While the data for round 32 was being built, its market values didn't fit the older ones.

**What was done.** `history.real_prices` puts the dividends back in, `tests/test_history.py` pins it, and everything that used these prices ran again:

| 2021 to November 2026, from $20,000 | Before | Now | The fund |
|---|---|---|---|
| Long term with S&P 500 companies, as it is today | $48,389 | $47,402 | $40,245 |
| Without famous investors and Congress | $44,808 | $44,230 | |
| With one-time gains counted again | $40,545 | $51,078 | |
| The first version | 11.7% a year since 2010 | 13.3% a year since 2010 | 13.0% a year since 2010 |

- **It's a small mistake with a big lesson.** Tiny changes in a few numbers move these six years by thousands of dollars, up or down. So one single result like this proves nothing.
- No verdict changed. The rule for one-time gains passed again, no machine passed again, and short term doesn't use market values.
- The votes were trained again: Value has 3.1 of 100 points now and had 1.5. The live AI gets there by itself, at most 2 points a month, starting on January 2, 2027.

## Does riding winners really work? The fair exam (past-data test, December 25, 2026)

**It isn't proven.** The program's main idea is to buy what grew the most in 12 months, the biggest companies first. All older tests of it had a hole: the free price file knows only about half of
the companies that were in the S&P 500 at the end of 2000, and most of the missing ones failed or were bought. So this test has all 1,326 companies in it, from 1994 to 2026. The prices come from
the official reports of Vanguard's S&P 500 funds: 54,473 lines, 108 report days. Splits, spin-offs, new names and the endings of companies like Enron and Lehman were looked up. All companies
together have to grow like the S&P 500 itself, and over 32 years the differences add up to −1.5%.

The rule was fixed and committed first (`engine/lab_fair.py`, 3 tries): at every report buy the strongest tenth, or only the biggest of them, in equal parts, and keep them until the next report. It
has the same brake as the live program. After costs, without dividends on both sides, less 0.6% a year because winners pay smaller dividends:

| | A year | The fund | Years ahead | t (3 was needed) | Average lead 1995 to 2004 | 2005 to 2014 | 2015 to 2026 | Without the best 2% of its picks |
|---|---|---|---|---|---|---|---|---|
| The 5 biggest | 10.3% | 9.3% | 13 of 28 | 1.0 | +6.7% | −0.7% | +2.5% | −1.0% |
| The 20 biggest | 11.6% | 9.3% | 16 of 28 | 1.3 | +9.8% | +0.9% | +2.1% | −1.3% |
| All of them, about 50 | 9.2% | 9.3% | 11 of 28 | 0.4 | +4.4% | −0.2% | −1.0% | −3.8% |

**All three failed.** It had to be ahead in 3 of 4 years, with a t of 3. The 20 biggest were ahead in all three decades, but a few big winners made all of that. So nothing changes in the live program,
and its first screen says that the main idea isn't proven. This was an exam of the idea, not of the exact recipe: the live program picks again every month, leaves out the last month, and also buys
hot industries.

**How much did the missing companies flatter the older tests?** All companies in equal parts made 10.4% a year with only the ones that the free price file knows, and 9.4% with all of them. So a simple
basket looked about 1% a year too good. For the 5 biggest winners it made almost no difference (10.3% both ways), and the 20 biggest did a little better with all of them (11.6% and 11.4%).

### Short term's whole rule in the same exam (round 30, December 25, 2026)

The exam above only tested the half of the rule that buys the strongest stocks. This one tests all of it, with the hottest industries too, as it runs in the program (`engine/lab_short.py`, 1 try, plan and
pass rule committed first). For that, each of the 1,326 companies got its industry (`engine/lab_industry.csv`).

| | A year | The fund | Years ahead | t (3 was needed) | Average lead 1995 to 2004 | 2005 to 2014 | 2015 to 2026 | Without the best 2% of its picks | Worst fall |
|---|---|---|---|---|---|---|---|---|---|
| **Short term's rule** | **9.2%** | **9.3%** | **13 of 28** | 0.4 | +5.0% | −0.4% | −1.3% | −2.4% | 71% |
| Only companies that the free price file knows | 10.2% | 9.3% | 14 of 28 | 0.9 | +6.5% | +0.4% | −0.5% | −1.1% | 57% |
| Without waiting in the fund after a fall | 7.6% | 9.3% | 14 of 32 | −0.2 | +1.3% | −2.2% | −1.0% | −4.2% | 81% |
| With the Rider's list, 5 industries and 5 of the strongest | 9.5% | 9.3% | 14 of 28 | 0.4 | +3.8% | +0.9% | −1.4% | −3.0% | 61% |

**It failed all three parts.** By the plan the app shows 9.2% and 9.3% next to the better-looking numbers, and says that the lead isn't proven. The rule and its part of the money stay as they are.

**Why do the older tests look so much better?** Not mostly because of the companies that failed. The same rule on the same free prices as the older tests, 1999 to November 2026 (the fund made 8.3% a year):

| When it checks its stocks | It buys the most traded companies | It buys the most valuable companies |
|---|---|---|
| Every month, like the real program | 14.2% | 9.9% |
| Every 3 to 6 months, right after the reports, like the fair exam | 9.0% | 8.5% |
| Every 3 to 6 months, one month later | 10.1% | |
| Every 3 to 6 months, two months later | 11.2% | |

So the big lead needs both details: a check every month, and the most traded companies. Each of them alone takes most of it away. Maybe both really matter, because a hot stock doesn't stay hot for long.
But a lead that hangs on two such details can just as well be luck. I found no free file with the trading volume of the companies that failed, so it can't be checked here.

## Was an older version better? (past-data test, December 25, 2026)

The owner asked whether a backup copy did better than today's version. All 26 copies were read. **The rules that pick stocks changed only twice**, so there are three versions: the first one (December 23), one whose short term
only picks S&P 500 companies (December 24), and today's, which also has the right company numbers and two new clues for the analysts. Each version's own code ran on the same old prices, with $20,000 at the start of each period:

| Short term | First version | Today's | S&P 500 fund |
|---|---|---|---|
| 1999 to 2000 | $33,185 | $30,689 | $21,648 |
| 2001 to 2012 | $41,330 | $32,942 | $27,112 |
| 2013 to November 2020 | $146,563 | $102,305 | $56,522 |
| 2021 to November 2026 | $22,314 | $56,272 | $40,262 |
| All four, one after the other | $560,685 (12.8% a year) | $727,498 (13.9% a year) | $166,956 (8.0% a year) |
| Biggest fall in each period | 52%, 58%, 35%, 52% | 45%, 57%, 36%, 39% | 17%, 55%, 34%, 25% |

Long term with prices only is the same in all versions: $187,682 (8.4% a year). Its changes only count with company reports: 13.3% a year with the first version from 2010 on, 13.7% with today's, and 13.0% for the fund (all with S&P 500 companies only).

**So no older copy was better, and nothing that worked got lost.** But it's close: the first version was ahead in three of the four periods, and today's only wins because in the newest one the first version stood still for six years while the fund doubled.
With the wrong list of S&P 500 companies today's version had looked like $1,399,103, 16.6% a year. All of this flatters both versions: companies
that failed are missing from the old prices, and today's rule was kept partly because it did better on these same prices. In the fair exam above, with every company in it, the main idea was close to a coin flip.
It's no new recipe, so the count of tries stays.

**Why was it ahead of the fund on Thursday morning, and behind in the evening?** No version has changed a single stock since the first buys on December 23. Long term was about $80 ahead in the first hour of December 24 and
$60 behind at the close, with the very same stocks. That's one day of the market, not a worse program.

## A rehearsal of Monday, December 28 (done on December 26, 2026)

Several parts work for the first time that day: long term's weekly orders with their highest prices, trades at an hour of the day, and the third account. So the whole day ran on a copy of the real memory with made-up prices: eight visits to
the market and the official run on Tuesday morning (nothing went online, no email went out).

- At 10:46 AM it sold first (4 orders) and bought Crocs. Frontdoor had no fresh price then, so it was bought an hour later. Progyny was too expensive until the afternoon and was bought at the first visit under its highest price.
- The official run took over all 7 prices. The hourly graph ended $0.19 and $0.78 away from the official values, and that's exactly Micron's dividend of $0.15 a share, which the rehearsal couldn't fetch without a key.
- The third account started with $5,000 in the fund, every link of the record adds up, and the page opened in a browser each time without an error. Nothing had to be fixed.
- The calendar knows every closed day and every short day of 2026 to 2030.

**The first two weeks of January ran on the same copy**, also with made-up prices: the monthly list of January 2, the first learning, Monday's trades, and the first special offer.

- Short term's new list has only S&P 500 companies. No vote moved by more than 2 points. All 15 trades of January 4 were done at the first visit, sales first.
- On January 9 the third account ordered Gran Tierra for Monday, at most $10.71, and it had its 99 shares on Tuesday. The emails say the right thing on their own day: "Don't buy yet", then on the morning of January 11 "Buy up to 99 shares
  of Gran Tierra Energy today", then "Tell your broker now".
- Nothing had to be fixed. But long term bought Progyny, sold it a week later and bought it back a week after that. Round 33 looks at that.

## Skill test (200 runs at each level)

| Planted skill | Ahead of the fund after 3 years | Average lead | Final trust |
|---|---|---|---|
| 0.00 | 32% of runs | −3.0% | 0.012 |
| 0.02 | 46% | +4.8% | 0.020 |
| 0.04 | 65% | +15.9% | 0.028 |
| 0.06 | 77% | +29.8% | 0.036 |

It passes. An AI with no skill loses a little to costs, and trust falls.

## Time machine (past-data test, $20,000 at the start of each period)

Price clues only:

| Period | Long term | Short term | S&P 500 fund | Typical random picker (long, short) |
|---|---|---|---|---|
| 2001 to 2012 | $32,112 | $30,871 | $27,112 | $33,838, $30,006 |
| 2013 to Nov 2020 | $55,423 | $110,387 | $56,522 | $43,232, $44,062 |
| 2021 to Nov 2026 | $43,307 | $53,250 | $40,245 | $36,373, $34,312 |

With company clues from real SEC filings:

| Period | Long term | Short term | S&P 500 fund | Typical random picker (long, short) |
|---|---|---|---|---|
| 2010 to 2016, practice | $42,055 | $48,291 | $45,504 | $41,100, $42,766 |
| 2017 to Nov 2020, sealed | $34,168 | $59,439 | $33,615 | $28,567, $27,355 |
| 2021 to Nov 2026, second exam | $47,402 | $54,205 | $40,245 | $34,607, $35,147 |

All of this was measured again on December 26, 2026 with the right list of S&P 500 companies, and with one-time gains left out of a company's profit. Long term has the two newest clues in it. Without them it made $47,920, $31,156 and $44,230. With the right list but the one-time gains still in it, it's $40,897, $33,896 and $51,078. **This table has S&P 500 companies only. Long term really picks from about 1,750, and there it did worse from 2021 on** (round 32 below).

What this says, good and bad:

- **Long term with company clues trailed the fund in the first period, was level with it in the second and 18% ahead in the third.** With the list that it really uses it was ahead in the first two and behind in the third.
- **Don't lean on that third one.** Small changes move it more than any skill does: from 2021 on it was $46,647 with the old list, which was wrong by 3 companies at most there, then $40,545 with the right one, $48,389 without the one-time gains, and $47,402 with the right prices. With the one-time gains back in, it would be $51,078. Before the review's fixes the same years gave $33,867, because the old code wrongly blocked stocks for routine filings. These periods have been looked at more than once, so they are no longer clean exams.
- **The analysts have no proven skill.** Their scores were +0.003, +0.035 and +0.023 on a scale where 0 is a coin flip. None is far enough from 0 to rule out luck. On the longer list their order is better than a coin flip, but their best ideas still aren't better than the fund (round 32).
- **Short term did better, with wild swings.** Its worst fall was 56%, and it was up to 40% behind the fund. Five stocks at a time is mostly luck, and the fairest test shows no lead (round 30).
- **The 2017 to 2020 short-term result is "too good",** so it was treated as a leak. Replacing every price after a day changed nothing before it. Week-old information gave $66,180 and two-week-old $47,497 (both with the old list, which was right for these years). So it isn't a leak.
- Dead companies are missing from the old prices: 64% of the index has prices in 2001 to 2012, 83% in 2010 to 2016, and 89% or more later. That flatters every result.
- Recipes tried up to here: 15, about 20 more reruns to explain the results, and more than 22,000 in the starter kit. The best of many tries is usually luck.

Final training after the exams moved the votes: Quality 13 to 23.4, Owners 25 to 20.2, Trend 18 to 14.3, Growth 12 to 13.9, Ripple 5 to 10.9, Stability 0 to 3.9, and Value 18 to 3.1. Value did badly in 2017 to 2020. That's what the formula says, and it's a big move on weak evidence. It ran again on December 26, 2026, with the right list, without one-time gains and with the right prices. Before, Quality had 21.6, Owners 20.9, Trend 16.7, Growth 15.9, Ripple 12.3, Stability 1.1 and Value 0.5.

## Which stocks should it pick from? (past-data test, December 24, 2026)

**The tests above only used S&P 500 companies, but the live AI picked from every stock that trades at least $20 million a day, about 1,750 of them.** Two new rounds looked at that. Plans and pass rules were committed first (`engine/lab_wide.py`, `engine/lab_fresh.py`). New prices: an open file on Hugging Face with 12,749 US and 2,745 Hong Kong stocks. Middle result of 4 start days, from $20,000:

| | 1999 and 2000, never looked at before | 2001 to 2012 | 2013 to Nov 2020 | 2021 to Dec 2026 |
|---|---|---|---|---|
| Rider, long list | $33,452 | $23,867 | $95,780 | $36,712 |
| Rider, S&P 500 only | $22,172 | $23,976 | $69,509 | $40,820 |
| Short term, long list | $30,535 | $32,184 | $185,546 | $37,874 |
| **Short term, S&P 500 only** | **$28,666** | **$36,542** | **$111,100** | **$53,870** |
| Random picker, S&P 500 only | $24,171 | $52,942 | $48,516 | $37,392 |
| S&P 500 fund | $21,415 | $26,701 | $54,124 | $41,117 |

- **"S&P 500 companies only" doesn't pass for short term any more.** It had passed on December 24, 2026, but the list of old members was wrong (section "The old tests had looked into the future"). With the right list it made less than the long list in 1999 and 2000, and
  the rule needed a win there. The plan for the second run said beforehand what happens then: short term takes the list with the smaller deepest falls in more of the 4 periods, because people copy these trades with real money. That's the
  S&P 500 list: 32% and 39%, 54% and 53%, 28% and 29%, 32% and 53%. So it stays, from January's list on, but **no test speaks for it.** It only looks less risky. The list comes from the backup price file, once a week.
- **The Rider didn't pass,** because it made less in 1999 and 2000. It keeps the long list. On that list it was behind the fund on 3 of 4 start days since 2021.
- **A warning from Hong Kong, 2004 to 2026.** On its 200 most traded stocks the Rider made HK$52,922 and short term HK$67,622. A random picker made HK$74,006 and the index fund HK$82,580. The plan said what that means: neither rule may get a bigger part of the money.
- 3,456 recipes on 4 lists (13,824 tries) gave nothing. The best of them looked no better than the best on shuffled stocks.
- Failed companies are missing before 2024, which is why the random picker looks so good in 2001 to 2012.

### Should the analysts only pick S&P 500 companies? (round 32, December 26, 2026)

**A gap that nobody had told the owner about.** Half of long term's money goes into stocks that the analysts choose from about 1,750. But every test with company reports only had S&P 500 companies, because only their reports were on disk. Now there are open copies of the reports of all of them, with the day each one was filed, good enough from April 2012 on. The plan and the pass rule were committed first (`engine/lab_list.py`, one try). Each version ran 4 times, and decided on the last trading day of the week, like the live AI, or one, two or three days earlier. Every number is the middle of the 4:

| April 2012 to November 2026 | The long list, as it is today | S&P 500 companies only | The fund | Had to be |
|---|---|---|---|---|
| The analysts' half, a year | 14.2% | 15.0% | 13.1% | more: yes |
| $1 in their half, in the three periods | $1.70, $1.77, $2.24 | $2.62, $1.67, $1.78 | $1.75, $1.68, $2.01 | more in 2 of 3: **no** |
| Their 20 best ideas against the fund, 3 months later | -0.03% | -0.08% | | better: **no** |
| Furthest behind the fund | 33.2% | 34.6% | | not further: **no** |

**It failed, so the list stays as it is.** What it says about today's long term, for the first time with the list that it really uses:

- **14.7% a year since April 2012, and the fund 13.1%.** A typical random picker from the same list made 7.2%. But deciding a few days earlier in the week moved it between 13.4% and 15.9%, so the lead can easily be luck. It was ahead of the fund in 7 to 11 of 15 years.
- **Since 2021 it was behind:** 10.8% a year, and the fund 12.7%. Since 2023 16.5%, and the fund 17.9%. The older test had said "18% ahead" for these years, and the only reason was that it had S&P 500 companies only. With the same companies the new data says nearly the same as the old ($46,470 and $47,402).
- **The analysts put the stocks of the long list in a better order than a coin flip.** Their scores are 0.024, 0.026 and 0.058 there. Their 20 best ideas did 0.9% better in 3 months than the average stock of the list. But the average stock was 0.9% behind the fund, so nothing was left.
- Failed companies are missing from old prices, and more of them from the long list. That flatters today's version.
- The app shows long term with its real list now, and says all of this in short.

### Buy once, sell once? (round 33, December 26, 2026)

**Why.** On December 23 the live AI bought Eli Lilly, Mastercard, Simon Property and Veeva, and three trading days later it ordered to sell them again, not because they had got bad, but because "a surer stock needed the money". The old tests show the same: 5 to 8 trades a month for half of the account, and only 1 sale in 50 came from a bad score. That costs their half 0.8% to 1.3% a year, and whoever copies the AI does all of it by hand. So one calmer rule was tested: what is held keeps its size, and a new stock has to be 1.5 points better, not half a point. It was chosen from twelve by their scores and costs, before any profit was looked at. Plan and pass rule were committed first (`engine/lab_keep.py`, one try), with the data and the four days of the week of round 32. Each rule also ran in slices: 40 stocks that are five times as small, so that one lucky pick counts less.

| April 2012 to November 2026 | Today's rule | Buy once, sell once | The fund | Had to be |
|---|---|---|---|---|
| In slices: the analysts' half, a year | 11.0% | 11.9% | 13.1% | more: yes |
| In slices: $1 in their half, in the three periods | $1.92, $1.33, $1.80 | $1.92, $1.32, $1.97 | $1.75, $1.68, $2.01 | more in 2 of 3: **no** |
| With the real 8 stocks: their half, a year | 14.2% | 13.0% | 13.1% | at most 1% less: **no** |
| With the real 8 stocks: furthest behind the fund | 33.2% | 37.6% | | at most 3 points more: **no** |
| With the real 8 stocks: trades a month | 6.2 | 2.1 | | at most half: yes |

**It failed, so nothing changed.** The two rules are too close to tell apart: the difference is -1.1% a year with 8 stocks, give or take 3.0%, and +0.9% in slices, give or take 1.6%.

**What it showed on the way matters more.** With 8 stocks the analysts' half was 1.0% a year ahead of the fund, give or take 3.5%. With 40 small ones it was 1.8% a year behind, on all four days of the week. So their small lead with 8 stocks may well be luck. The app says so now.

The same idea would save the Rider and short term about half of their 3 to 7 swaps a month, and 0.3% to 0.5% a year in costs. That isn't worth a round: it's too small to be seen in any old prices, and 40 cents a year for each $100.

### The biggest good ideas first? (round 34, December 26, 2026)

**Why.** The analysts order the long list better than a coin flip, but their stocks were mostly small companies (since 2021 the middle one stood at place 613 by dollars traded), and small ones were behind the fund. So one thing was changed: among all stocks that are good enough, the ones with the most dollars traded come first, and not the highest scores. Plan and pass rule were committed first (`engine/lab_big.py`, one try). It ran on four days of the week, with the real 8 stocks and with 40 small ones, and for the first time also on 2001 to March 2012 (price clues only).

| April 2012 to November 2026 | Today's order | The biggest first | The fund | Had to be |
|---|---|---|---|---|
| 40 small stocks: their half, a year | 11.0% | 12.4% | 13.1% | more than the fund: **no** |
| 40 small stocks: $1 in the four periods since 2001 | $2.34, $1.92, $1.33, $1.80 | $1.82, $1.90, $1.53, $1.83 | $1.32, $1.75, $1.68, $2.01 | more than today's in 3 of 4: **no** |
| 40 small stocks: made-up analysts that did worse | 197 of 200 | 197 of 200 | | 180: yes |
| The real 8 stocks: their half, a year | 14.2% | 7.1% | 13.1% | at most 1% less: **no** |
| The real 8 stocks: furthest behind the fund | 33.2% | 59.9% | | at most 3 points more: **no** |

**It failed, so nothing changed.** But its second exam says something new:

- **The analysts do seem to know something.** 200 made-up analysts got the same scores every week, but for other companies. The real ones did better than 197 of them with 40 stocks, and better than 190 with the real 8. Until now no test had shown any skill in what they really buy.
- **It only makes up for the list.** Without costs the middle made-up analyst made 9.5% a year, the real ones 14.2%, and the fund 13.1%. So smaller companies did a lot worse than the fund in these years, what the analysts know brings them back to about the fund, and costs of 1% a year eat what's left.
- **A mistake that was found the same afternoon.** The first version of this section said 18.1% a year for the analysts' bare picks. That was wrong, and it never got to the live page. The little program behind this exam could spend a bit more money than it had, which gave everybody 2% to 5% a year out of nothing. Round 35 compared it with the real program, and the two didn't fit. Now they do, and a test watches over it. The real program can't do that: it runs out of money and buys less.

### Where does the analysts' lead go, and do the brakes help? (rounds 35 and 36, December 26, 2026)

Five parts of the program are there for safety. The first round switched them off one at a time, with 40 small stocks, from April 2012 to November 2026 (`engine/lab_where.py`). The second one was an exam for the only part that cost more than 1% a year (`engine/lab_brakes.py`). Both plans were committed first.

| Since April 2012, a year | Their half | All of long term | Furthest behind the fund |
|---|---|---|---|
| As it is | 11.0% | 13.1% | 41% |
| Without the brakes | 12.6% | 15.6% | 41% |
| Without the reader of the economy | 11.7% | 13.5% | 35% |
| Without the highest prices for a buy | 11.6% | 13.7% | 38% |
| Without the skeptic | 11.0% | 13.2% | 44% |
| Without the Rider's stocks in the limits | 11.2% | 12.9% | 42% |
| Without all five | 13.1% | 15.5% | 39% |
| The fund | 13.1% | 13.1% | |

In the second column the Rider's brake is off too. It went off once, in July 2022, and its half stayed in the fund until the end.

**The brakes looked expensive, but that was one day.** On May 11, 2026 the half was 20% behind the fund and sold everything, and by November 20 its old picks had made up 17%. In the 14 years before, the brakes cost 0.3% a year. So they got an exam on years that no test of them had seen:

| Their half, a year | 40 small stocks: with the brakes, without | The real 8: with, without | The fund |
|---|---|---|---|
| Hong Kong, 2004 to November 2026 | **9.1%**, 8.9% | **6.5%**, 5.9% | 6.3% |
| US, 1996 to 2000 | **17.2%**, 16.5% | **13.8%**, 12.3% | 18.1% |
| US, 2001 to March 2012 | **7.8%**, 6.9% | **7.0%**, 5.0% | 2.5% |
| Deepest fall, all three | 63%, 66% | 73%, 79% | |

- **The brakes stay.** It was better with them everywhere. Run by run they brought 0.5% a year with 40 small stocks and 1.7% with the real 8. A year after they had sold everything, that had been right in 89 of 151 cases, many of them on the same days.
- **8 stocks are a lot of luck.** In Hong Kong the same rule made anything from $1.27 to $14.53 out of $1, only because it decided on another day of the week or chose from another half of the companies.
- Two half sizes of the skeptic (before a report, and after three officers sold) never happened in the old data, because it knows neither. So nothing is known about them.

### Is it easier to follow the leading kind of fund? (round 37, December 26, 2026)

Every month, own the kind of fund that grew the most in the last 12 months: big, middle or small companies, each split into growth and value. No single stocks, about 3 changes a year. It ran on Kenneth French's groups of US stocks, which have the failed companies in them (`engine/lab_kinds.py`, plan committed first, 2 tries).

| A year, after costs | The best one | The best two | The fund |
|---|---|---|---|
| July 1927 to 1962 | 9.6% | 11.1% | 9.0% |
| 1963 to 2002 | 14.6% | 15.0% | 10.5% |
| 2003 to September 2026 | 11.2% | 11.8% | 11.5% |
| The last 10 years | 16.1% | 14.3% | 15.2% |

**It failed, so it isn't built in.** Over 99 years the best two were far ahead, and luck alone hardly explains that. But the papers about it came out in 1999 and 2002, and since then almost nothing of the lead is left. Many ideas in this file went the same way: a lead that everybody can read about goes away. The special offers held up longer, because they're too small for big investors. But they got weaker too, and a broker's fee can eat the lead.

### Would the analysts' brake help the Rider and short term too? (round 38, December 26, 2026)

Their own brakes are at 40% and 50% behind the fund, and then the money stays in the fund until the owner takes the brake off. The test gave both the analysts' numbers: 20% behind, 6 months in the fund, then back (`engine/lab_stop.py`, plan committed first, 2 tries).

| Without the brake, with it | The Rider | Short term | The fund |
|---|---|---|---|
| Groups of US stocks, 1927 to 2026, a year | 15.6%, 15.6% | 15.9%, 16.0% | 10.3% |
| Furthest behind the fund | 28%, 28% | 32%, 32% | |
| Real companies, US since 1996 and Hong Kong since 2004, a year | 9.4%, 9.1% | 11.6%, 12.0% | 8.2% |
| Furthest behind the fund | 66%, 62% | 58%, 58% | |

**It failed for both, so nothing changed.** On the groups it went off only 3 and 5 times in 99 years. On real companies it helped in some years and cost in others, and the worst stretch against the fund stayed almost as bad.

The two rules look far ahead in this table, but that's no promise. Nobody can buy whole groups of stocks with a few orders, and the lead on them is unclear since 2010: a little behind the fund until 2019, ahead since then, and luck can't be ruled out. In the prices of real companies most of the ones that failed are missing.

### Would only the calmer half of that list do better?

The eighth round, plan committed first (`engine/lab_calm.py`), one idea with one setting: leave out the half that swings the most. Middle of 4 start days from 20,000, without the idea → with it:

| | New: US 1996 to 1998 | New: Hong Kong 2004 to 2026 | 1999 and 2000 | 2001 to 2012 | 2013 to Nov 2020 | 2021 to Dec 2026 |
|---|---|---|---|---|---|---|
| Rider | 44,226 → 45,158 | 52,922 → 145,604 | 33,452 → 23,292 | 23,867 → 34,380 | 95,780 → 48,199 | 36,712 → 29,932 |
| Short term | 54,706 → 43,316 | 67,622 → 136,448 | 28,666 → 21,551 | 36,542 → 27,818 | 111,100 → 55,000 | 53,870 → 33,830 |
| Fund | 41,841 | 82,580 | 21,415 | 26,701 | 54,124 | 41,117 |

**It failed for both rules, so it stays out,** and by the plan it isn't tried again on old prices. The falls got smaller everywhere, but the winners that make the money are among the wild ones.

## Copying people who may know more (past-data test, December 24, 2026)

The tenth round, plan committed first (`engine/lab_people.py`). It brought facts that no test here had looked at, from official US filings, each with the day it became public. The files are open copies by ZipLime on Hugging Face (Apache-2.0 and CC0). Each month: the 10 stocks that the most people bought or own. From $20,000, 4 start days, the 1,750 most traded stocks:

| Copy | 2006 to 2012 | 2013 to Nov 2020 | 2021 to Dec 2026 | Lead over random stocks, t |
|---|---|---|---|---|
| 28 famous investors, their 10 biggest stocks | | $58,920 to $62,385 (from 2014) | $43,458 to $54,707 | 2.1 |
| Members of Congress | | $41,788 to $56,826 (from 2014) | $40,564 to $53,782 | 2.1 |
| Company bosses | $42,604 to $47,026 | $29,462 to $45,962 | $38,625 to $52,465 | 0.9 |
| The biggest jumps after an earnings report | $99,278 to $180,383 | $60,216 to $106,083 | $5,316 to $7,931 | 0.5 |
| S&P 500 fund | about $25,000 | about $54,000 (from 2014: $42,000) | about $41,000 | |

- **Nobody gets copied.** The rule asked for a t of 2.5. Famous investors and Congress were ahead of the fund on all 16 tries each (both lists of stocks), but the lead isn't steady enough to rule out luck. The 28 names were also chosen in 2026, when everybody knew who had become famous.
- **Two new clues passed, and Owners uses them now:** how many famous investors have a stock among their 10 biggest (score 0.018, t 2.9), and how many members of Congress reported buying it in 90 days (0.031, t 4.2). Each counts once.
- **How strong are they really?** Much of it is just "big company". Compared with stocks of the same size, Congress keeps 0.017 (t 3.6) and famous investors 0.007 (t 1.5). On S&P 500 companies alone both scores are above 0 but small (0.013 and 0.014).
- Buying by company bosses, which was in from the start, scored 0.001: a coin flip. It wasn't below 0 on both lists, so by the rule it keeps its one vote. Stocks with 3 buyers weren't missing from the prices much more often than others (9% and 9%, 8% and 6%, 1% and 3% of the members on the list).
- Looked at afterwards: the whole long-term program on S&P 500 companies made $42,055, $34,168 and $47,402 with both clues, and $47,920, $31,156 and $44,230 without them. The fund made $45,504, $33,615 and $40,245. Worse in the first period, better in the other two. Nothing was decided with this: each clue had passed its own test, on many more stocks, so both keep their vote. The investors were chosen with hindsight.

## A mistake that was found and fixed (December 24, 2026)

**Tickers get reused, and the program joined the prices of two companies.** SpaceX went public on June 12, 2026 under SPCX, which had been a small $22 fund until April. That looked like "+488% in a year", so on December 23 the Rider and short term both ordered it. It opened above their price limit, so nothing was bought. Now a ticker that was silent for 5 trading days, or that opens at 8 times its last price without a split, starts over with an empty history (`engine/load.py`, `tests/test_owner.py`). A new company can only be picked after a year of its own prices: SpaceX in June 2027. Twelve tickers were cut on the live data, among them Figma, Barrick and Bank of New York. Loading all prices also went from about 5 minutes to under 1.

**The SEC moved its text search, and nobody noticed.** The old address answers "forbidden" now, so the boom radar had been working without two of its clues (how many filings name a theme, and new theme funds). The state of the source looked fine, because other SEC calls worked. The new address is in, and a test pins it. "Suggested new themes" also showed computer codes from inside the filings. Those are cut out now.

**The AI had read wrong company numbers.** Its list of best ideas had TKO in it, because TKO looked as if it had bought back 63% of its own shares. It hadn't. So every number that the live AI reads was checked for its extremes, and against a second number that has to fit. What was wrong, and is fixed now (`tests/test_true_numbers.py`, `tests/test_fundamentals.py`):

| Mistake | How many of about 1,750 stocks |
|---|---|
| Profits from proxy statements. Their table about the bosses' pay repeats 5 years of profit, often typed 1,000 times too small or too big, and it replaced the real number | 124 |
| Numbers that a company stopped naming years ago still counted as this year's. Booking's profit was from 2015, and some purchases of own shares from 2013 | 473, and for 411 the number was more than a year old |
| Reports that were missing. Since the end of April 2026, the SEC's list of all numbers leaves some out, mostly from companies that file together with a subsidiary, like NextEra, Duke and Prologis. They are now read from the report itself | 67, with 102 reports |
| Share counts: typing mistakes, spin-offs that were listed as splits, companies that count another kind of their shares now | 21 |
| Spin-offs and special dividends that the price service forgot, so the stock seemed to crash. Prices are now compared with the backup once a week, and an account that held one gets the value afterwards | 4 |
| "An investor who pushes for changes bought in", when the company itself had bought shares of another one | 2 found, and all are checked now |
| The number of a whole year, filed as the one of its last quarter | 14 |
| The profit of all owners, divided by the money of only some of them. Interactive Brokers looked almost 4 times as good as it is, and American Tower almost 3 times | 9 |
| Profit per dollar of its own money, when a company has almost none of its own. Porch "earned 127%" that way | 2 |
| Insiders who "bought", but do it every quarter by a plan, mostly with their dividends, like 11 directors of Simon Property | 15 of 61 purchases since September 26 |
| One-time gains counted as what a company earns in a year (found on December 26). CoreCivic made $1.34 billion in one quarter and about $37 million in a usual one, so it seemed to earn 63% on its owners' money | 47 |

The last four were found in rehearsals of the next Saturday, on a copy of the live memory. The AI would have bought Porch because of its 127%, and CoreCivic because of its 63%.

**One-time gains** come from selling a building or a part of the company, or from the tax office. They look like strength to three analysts at once: a high return, a cheap price for the profit, and a big surprise. If a quarter's profit is more than 3 times as large as the biggest profit or loss of the 8 quarters before, the year's profit counts as missing now, until that quarter is a year old. The plan and the pass rule came first (`engine/lab_once.py`): it goes in unless it makes the analysts' scores worse. It didn't (0.0203, and 0.0198 without it). Without this rule the AI would have wanted CoreCivic and more of Simon Property on Saturday.

On past data the older fixes changed almost nothing: from $43,891, $30,945 and $42,693 to $44,155, $30,967 and $42,761. So the numbers are right now, but that alone doesn't beat the fund. Still open: 180 companies now have no free cash flow, because they call their spending on buildings and machines something the program doesn't know. Missing is better than wrong, and those names come next.

## Three mistakes on the first page (found and fixed on December 25, 2026)

None of them had happened for real yet.

1. **The page broke when the AI stopped itself.** If a stock's chance looks too good to be true, the program calls that a bug and stops. That state had no day for its prices, so the first page broke, and the check before publishing
   would have kept the page from before online. Nobody would have seen the warning. The old test had used numbers typed by hand, and they had the missing day in them. Now a test opens what the engine itself writes on such a
   morning (`tests/test_run.py`).
2. **The wrong advice after a limit order.** An offer that pays money is bought on one day, for at most a certain price. If the stock's average price on that day was a little higher, the app said the next morning: "Leave the offer".
   But a limit order can have been filled at some moment of that day, and then the owner has to tell the broker. Now it only says so if the stock was too expensive all day.
3. **It could say "buy" for a stock that the AI was just selling.** If the AI has to sell a stock in an emergency, it also cancels an order to buy more of it. The page, its tickets and the email still showed that order. Now one place in
   `app/core.js` (`barred`) decides that for all three.

After that, 751 pages of a whole practice year were opened in a browser, each at its own minute: every morning, and two visits to the open market on every day. None of them broke.

## The new top of the first page (asked for on December 25, 2026)

The owner found the top too confusing. It has three parts now, in the order the owner asked for, for the version that the switch above them shows:

1. **What to buy:** one list with every stock that belongs in the account, in dollars that add up to the owner's own money. "New", "More" and "Less" mark what changed for somebody who has the last list. What to sell stands under it.
2. **How the AI is doing:** its money and the same money in the S&P 500 fund, one graph with two lines, and a few words under it: how far it's ahead or behind, also for every $100, which stocks cause most of that, and until
   when the stock market is closed. As long as the graph covers less than 5% of the money, it says that it's zoomed in. The owner had asked on December 25, 2026 why the fund was still ahead and why by so much, on a day when nothing could
   move. It was $134 of $20,000 for short term, or 67 cents for every $100, after two days. That's normal: in the past-data test, short term was at least that far
   behind after two days in 23 of 100 cases, and in 33 of 100 since 2021.
3. **What each stock is worth:** what the AI paid and what it's worth now. All lines together are the account's value.

Everything that stood on top before is still there, further down. The test works out all of these numbers on its own from the engine's output (`tests/app_check.mjs`), and it notices 13 of 13 mistakes that were put in on purpose.
On every page of a whole practice year the dollars add up to the owner's money, and the stocks to the account's value.

## All three in the choice on top, and how they compare (asked for on December 26, 2026)

The owner asked for all three versions in the main choice on top, compared with everything, and for every number to be honest. The choice is short term, long term and special offers now. The third one has the same three parts as the other two: what to buy, how the AI is doing, and what each stock is worth. It starts by saying in plain words what a special offer is, because the owner asked that too. It's only a view of the third practice account: the owner's own money and marks still belong to short or long term.

Under each of them stands the same comparison:

- **So far, with practice money:** what each one made, what the S&P 500 fund made in the same time, the lead, and one graph with all three. One that starts later starts on the fund's line, so nobody gets a head start.
- **In tests on old prices:** the same years for all of them (`engine/lab_three.py`, plan committed first, no new rule tried). A year:

| Past-data test | Since 2010 | Last 10 years | Since 2023 | Years ahead of the fund | Worst year |
|---|---|---|---|---|---|
| Short term | 19.4% | 23.9% | 37.1% | 12 of 17 | -23.1% |
| Long term | 14.0% | 15.2% | 16.7% | 11 of 17 | -15.1% |
| Special offers, no broker's fee | 25.9% | 21.5% | 21.0% | 16 of 17 | -5.1% |
| Special offers, $38 for each | 17.8% | 15.8% | 18.0% | 12 of 17 | -12.7% |
| S&P 500 fund | 13.0% | 13.3% | 17.8% | | -18.2% |
| Random stocks | 7.6% | 6.0% | 13.1% | 4 of 17 | -21.7% |

**What the table hides, and what the page therefore says next to it:**

- Short term's number isn't proven. Part of its rule was chosen on these years, and companies that failed are partly missing. In the fairer test with all of them it made 10.4% a year since 2010 and the fund 12.2% (both without dividends), and it was ahead in only 6 of 16 years.
- Long term is about even with the fund, and a little behind it since 2023. From April 2012 on it stands there with the list of about 1,750 stocks that it really uses, a quarter of the money in each of the 4 runs of round 32. For some hours the page had shown it with S&P 500 companies only: 13.7%, 15.5% and 24.9%. The last number looked much better than the truth. The random stocks come from the same list as long term's, so they changed too.
- The special offers have the best results. They are the only idea that passed exams on cases that nobody had looked at before. But there are only a few a year, at most 99 shares count in each, and the lead got smaller: since 2023 it's 3.2 points a year without a fee and about nothing with $38. With $100 or $500 such a fee eats everything. 30 of the 265 old offers lost money.
- So nobody can say which one wins from now on.

`tests/app_check.mjs` works out both tables, the graph and the three parts on its own, and it noticed 9 of 9 mistakes that were put in on purpose. `tests/test_lab_three.py` compares the old years with the lab's files.

## The search for a bigger lead (past-data test, December 23, 2026)

The plan and the rule for judging it were committed before the first result (`engine/lab.py`). Money from $20,000, on 4 start days in the month:

| Recipe | 2001 to 2012, practice | 2013 to Nov 2020 | 2021 to Nov 2026 |
|---|---|---|---|
| Best of 3,456 | $57,084 to $100,559 | $41,289 to $79,639 | $37,891 to $56,705 |
| Average of the best 50 | $56,982 to $73,118 | $54,344 to $67,692 | $54,121 to $61,473 |
| Today's Rider | $21,456 to $32,815 | $71,273 to $80,227 | $46,443 to $55,949 |
| S&P 500 fund | about $27,000 | about $54,000 | about $43,000 |

- **Nothing was changed.** A new recipe had to beat today's Rider and the fund in both later periods. Neither did.
- Rankings on the practice years didn't predict 2013 to 2020 at all (−0.04), and only partly 2021 on (+0.33).
- On shuffled stocks, where nothing has skill, the best of 3,456 scored 0.73 in the middle case and up to 1.44. The real best scored 0.65. So its lead over a random picker is what luck alone gives.
- These are the numbers with the right list of S&P 500 companies (measured again on December 26, 2026). With the wrong one the best recipe had looked like $173,008 to $666,516 on the practice years. Nothing had been decided with that.
- Today's Rider by itself beat the fund on all 8 later runs. They share the same years, so that's about 2 results, not 8. On the practice years it did worse than a random picker, partly because dead companies are missing.
- **The split between the Rider and the analysts stays at half.** 56 ways to split were tried on groups of stocks that include dead companies. The best one up to 2012 (25% Rider) did worse than today's after that. Giving the Rider more money raised the average lead in every era, and the falls too. On real stocks with price clues, 75% gave $30,950, $60,682 and $44,999, against $32,112, $55,423 and $43,307 today.
- The lab's Rider matches the starter kit's own code to the dollar on all 12 runs.

## Can it learn its way to a bigger lead? (past-data test, December 24, 2026)

The plan and the pass rules were committed before the first result (`engine/lab_learn.py`), 82 more recipes. Money from $20,000, on 4 start days in the month:

| Recipe | 2004 to 2012, practice | 2013 to Nov 2020 | 2021 to Nov 2026 |
|---|---|---|---|
| Best of 72 learning machines | $42,143 to $51,863 | $42,471 to $72,102 | $52,424 to $76,481 |
| All 72 averaged | $31,003 to $35,787 | $47,441 to $58,146 | $44,206 to $51,856 |
| Best way to switch between the 3,456 old recipes | $24,681 to $46,914 | $58,146 to $101,235 | $28,276 to $53,965 |
| Today's Rider | $24,776 to $33,350 | $71,273 to $80,227 | $46,443 to $55,949 |
| S&P 500 fund | about $31,500 | about $54,000 | about $43,000 |

- **Nothing passed, so nothing was changed.** The best machine of the practice years was behind today's Rider on all 4 start days in 2013 to 2020, and ahead of it on 3 of 4 since 2021. It had to win both times.
- The best machine learned nothing that luck doesn't give: its t on the practice years was 0.08, and machines that learn from shuffled results got up to 1.13.
- **Four small Riders, a week apart, just missed.** The worst fall behind the fund had to shrink by a tenth in both later periods. It shrank by 9.6% and 2%, for the same money.
- Measured again on December 26, 2026 with the right list of S&P 500 companies.

## Does it help to read company reports too? (past-data test, December 24, 2026)

The plan and the pass rules were committed first (`engine/lab_company.py`), 73 more recipes. The same machines, plus 22 clues from SEC filings, each as it was public that day. Filings start in 2009, so nothing was picked: every line is the average of all recipes.

| From $20,000, on 4 start days | 2013 to Nov 2020 | 2021 to Nov 2026 |
|---|---|---|
| 72 machines with company reports | $47,389 to $57,577 | $45,396 to $54,502 |
| Half Rider, half machine | $60,869 to $65,207 | $49,362 to $56,834 |
| Half Rider, half best votes (close to today's long term) | $60,511 to $64,681 | $54,154 to $55,764 |
| Today's Rider | $71,273 to $80,227 | $46,443 to $55,949 |
| S&P 500 fund | about $54,000 | about $43,000 |
| Score for the next 3 months: machine, its price-only twin, the votes | 0.016, 0.001, 0.002 | 0.013, 0.026, 0.038 |

- **Nothing passed, so nothing was changed.** With company reports the machine scored a little above 0 in both periods, but the simple votes did better in the later one. It doesn't become the shadow brain either.
- The setup that's running now did as well as or better than everything that was tried against it. Its lead over the fund is partly luck and partly missing dead companies: a random picker from the same list also came close to the fund.

## Is there a lead with little luck in it? (past-data test, December 25, 2026)

The question was: beat the fund by 5 to 10% a year, with little to no luck. Luck gets small in only two ways: hundreds of separate bets a year, or a written promise. Thirteen rounds looked for that.
Ten failed and three passed, and all three of those are written promises. Two more rounds looked again at these three: one more small exam, which they passed, and the broker's fee, which takes most or all of the lead away from a
small account. Each plan and pass rule was committed before the first result.

**The three that passed, together.** Offers of companies in which owners of fewer than 100 shares go first: swaps (round 16) and offers that pay money (rounds 11, 17, 21 and 24). 265 of them since 2001 were worth
it on the day to buy, 7.7 a year in the last 10 years, and 203 did better than the fund. How far a whole account would have been ahead of the fund each year since 2001, and in brackets in the last 10 years and since 2023, **if the broker takes nothing for it**:

| At most in one offer | $5,000 | $10,000 | $20,000 |
|---|---|---|---|
| 10% of the money | +3.9% (+2.0%, +0.5%) | +3.9% (+2.1%, +0.6%) | +3.3% (+1.7%, +0.7%) |
| 25% | +9.2% (+5.0%, +1.7%) | +7.4% (+4.0%, +1.8%) | +5.1% (+3.0%, +1.7%) |
| 50% | +13.5% (+8.0%, +3.6%) | +10.1% (+5.9%, +3.3%) | +6.7% (+4.5%, +3.6%) |
| All of it | +17.8% (+12.5%, +7.0%) | +12.9% (+9.3%, +7.4%) | +8.9% (+7.9%, +7.5%) |

It was ahead in 24 of 26 years. The worst year was 0.6% behind with 10% in one offer, 1.6% with 25%, 3.2% with 50% and 6.4% with all of it. The goal was fixed before the last round: at least 5% a
year since 2001 and in the last 10 years, and ahead in 4 of 5 years. Accounts of $5,000 and $10,000 reach it with half of the money in one offer, $20,000 only with all of it. With a quarter $5,000
just misses it. **It has become quieter:** since 2023 the lead was only about 2% a year with a quarter and 3.5% with half, and all of that comes from 4 swaps. The 12 offers of money since then made as much as the fund. At most
99 shares count, so it's a lead for small accounts, and with a broker's fee not even for the smallest (round 26, right below).
The money has to be in one single stock for more than two weeks each time, someone has to tell the broker, and taxes aren't in it. And it's a past-data test, so nobody can promise it.

**Twenty-sixth round: what the broker takes. The rule for it failed, but the fee itself matters a lot** (`engine/lab_fee.py`, 1 try). All tests above had left out what a broker takes for handing the shares in. Some take nothing. One
large broker's price list says $38 for each offer, another one $100. 99 shares in an offer of money brought $142 more than the fund on average, and $53 in the middle case. So with $38 for each offer the same table says:

| At most in one offer | $1,000 | $2,500 | $5,000 | $10,000 | $20,000 |
|---|---|---|---|---|---|
| 10% of the money | −32.3% (−21.5%, −10.5%) | −11.4% (−9.2%, −5.6%) | −3.8% (−3.7%, −2.6%) | +0.1% (−0.8%, −0.9%) | +1.4% (+0.3%, 0.0%) |
| 25% | −28.4% (−22.9%, −13.9%) | −5.4% (−5.9%, −4.4%) | +1.6% (−0.7%, −1.3%) | +3.6% (+1.1%, +0.3%) | +3.2% (+1.5%, +0.9%) |
| 50% | −19.1% (−17.1%, −12.9%) | +1.8% (−1.0%, −2.7%) | +6.0% (+2.3%, +0.6%) | +6.3% (+3.1%, +1.8%) | +4.7% (+3.1%, +2.8%) |
| All of it | −2.7% (−6.9%, −7.7%) | +9.8% (+5.2%, +2.0%) | +10.6% (+7.3%, +4.1%) | +9.1% (+6.5%, +5.9%) | +7.0% (+6.5%, +6.8%) |

The rule that was tried counts the fee as a part of the price, so a small account leaves out the offers that don't pay for it. With half in one offer it saved small accounts from the loss: +1.0% a year instead of −17.1% in the last 10
years with $1,000, and +2.6% instead of −1.0% with $2,500. But from $10,000 on it made a little less than simply taking part in everything, and with $1,000 it was ahead in only 13 of 18 years. So it isn't built in. The app warns now next to every
offer: what 99 shares should bring in dollars, and that the fee comes off it. Its table shows the lead with a fee too. The third practice account pays no such fee, and says so.

**Set aside before any price was looked up: companies with happy workers.** Researchers found that the companies on Fortune's yearly list of the 100 best to work for made 2 to 2.7% a year more than they should have, from 1984 to 2020
([the study](https://rpc.cfainstitute.org/research/financial-analysts-journal/2022/employee-satisfaction-long-run-stock-returns)). No free copy of the old lists was found that this program clearly may use. But many companies say in their papers for
the SEC that they are on it, and the program could go on reading those by itself. So the papers were counted first: 2,597 since 2001, from 220 companies. On an average report day only 13 of them were in the S&P 500 (4 in 2002, 22 in 2022),
and some only because one of their directors had worked for such a company. With so few stocks, 25 years aren't enough to tell a lead of 2% a year from luck, so there was no test.

**Twenty-first round: a better guess of what the company will pay. It passed too** (`engine/lab_guess.py`, 1 try). In an offer with a price range hardly anybody asks for less than the market pays, so the final
price is often near the top. The old rule guessed the middle of the range and called many good offers too expensive. The new guess is the middle between what the stock costs and the top of the range. Its exam
were the offers that only the new guess buys, before 2023, because those since then had given the idea:

| New offers, 2004 to 2022 | Better than the fund | Average lead, in about 2 weeks | t (2 was needed) | The worst | Without the 5 best | Since 2023, for information |
|---|---|---|---|---|---|---|
| 76 | 78% | +2.2% | 5.0 | −10.9% | +1.7% | 6 offers, −0.2% |

An account did better with it in all six sizes that were in the rule, from 2001 to 2022 and also from 2013 to 2022. In 86% of the new offers the company paid at least the market price, and in half of them the very
top. So the lookout and the third practice account use it now. It doesn't bring back the good years: since 2023 it adds 6 offers that made no more than the fund.

**Twenty-fourth round: the offers that the program had missed. It passed too** (`engine/lab_missed.py`, 1 try). Round 23 turned up an old offer that never says "odd lot", only that it takes all shares of owners
with "not more than 99 shares". So all 12,183 old offer papers were searched for other words for the same promise. 16 real offers had been missed: some call it "small lots" (Nathan's, GAMCO, Steel
Partners), some only give the number, and one paper had a wrong label. 13 of them paid more than $5.50. For the 4 oldest there are no prices, the price of a fifth can't be trusted, 2 were too expensive and one was
called off. That leaves 5, bought by the same rule:

| Offer | Bought | Against the fund |
|---|---|---|
| Evergreen Utilities & High Income, January 2005 | $20.49 | +7.6% |
| Evergreen Utilities & High Income, April 2005 | $20.51 | +12.1% |
| Nathan's Famous, January 2012 | $21.22 | +0.1% |
| Steel Partners, April 2014 | $16.75 | −4.3% |
| Morgan Stanley India, July 2020 | $16.96 | +12.9% |

4 of 5 were ahead, by 5.7% on average. Five are too few to prove anything alone, but they speak for the rule and not against it, and all numbers here count them. The reader knows the other words now: on the morning
of the day to buy it had the right price and the right day for all 13, and nothing changed in how it reads the 1,032 lines of the old table.

**A mistake found on the way: Canada's cut** (`engine/lab_tax.py`). When a Canadian company buys back its shares, nearly all of the money counts as a dividend there, and Canada keeps 15% of it if the owner lives in
the U.S. The tests had missed that. 5 of the 240 offers of money that they had bought lose 5 to 12% this way, among them XBiotech (2020), the best one of all. The words stand in the first paper, so the
program leaves such offers out now, and all numbers here are corrected. Rounds 17 and 21 still pass. The offers of today, Gran Tierra (a company from Delaware with its offices in Canada) and BARK, don't have this problem, and
the swaps don't either: only Medtronic (2026) and Eaton's planned one come from abroad, from Ireland, and both papers say that owners elsewhere have no such tax to pay. A
twenty-second round was meant for 16 old offers of Canadian companies that no test had used. It was set aside for the same reason, before any price was looked up.

**Seventeenth round: the offers that nobody could check before. It passed** (`engine/lab_lost.py`, 1 try). Round 11 had no prices for 467 of its 797 offers, mostly because the companies are gone. The SEC's
lists of shares that weren't delivered in time name old closing prices from 2008 on, and with them 95 of these offers could be checked. Nobody had seen how they went, so it was a fair exam for the rule
"buy 5 trading days before the end, if the stock costs at least 1% less than what the offer should pay":

| Offers bought | Better than the fund | Average lead, in about 2½ weeks | t (2 was needed) | 2008 to 2012 | 2013 to 2024 | The worst | Without the 3 best |
|---|---|---|---|---|---|---|---|
| 54 | 78% | +4.7% | 6.6 | +3.3% | +6.3% | −5.4% | +4.0% |
| 51, corrected for Canada's cut | 80% | +4.9% | 6.7 | +3.4% | +6.6% | −5.4% | |

If every purchase had cost 1% more, they would still be almost 4% ahead. But 48 of the 51 are from 2008 to 2016. Every paper was read a
second time for this round, by hand and by the program that now reads the new ones. That corrected 50 of the table's 1,032 lines, 9 of them after the first run (it said 53 offers, +4.8%, 77%). No verdict
changed.

**Sixteenth round: swaps with a rule for small owners. It passed too** (`engine/lab_swaps.py`, 1 try). About once a year a big company gives away its shares of a daughter company and takes its own shares
for them, usually $107 to $111 of new shares for every $100. Too many people want that, so everybody gets only a part, but in most of these swaps whoever owns fewer than 100 shares goes first and
completely. The papers at the SEC have 36 since 2001. 33 have that rule, 29 have prices, and 26 were still worth it on the day to buy, 5 trading days before the end. After costs:

| Swaps bought | Better than the fund | Average lead, in about 2½ weeks | t (3 was needed) | Until 2009 | 2010 to 2017 | 2018 to 2026 | Without the 3 best |
|---|---|---|---|---|---|---|---|
| 26 | 23 | +10.4% | 4.2 | +17.4% | +11.5% | +5.1% | +7.9% |

How far a whole account would have been ahead of the fund each year since 2001, years without a swap included, and in brackets in the last 10 years. Never more than 99 shares:

| In each swap | $5,000 | $10,000 | $20,000 |
|---|---|---|---|
| 10% of the money | +0.9% (+0.5%) | +1.0% (+0.6%) | +1.0% (+0.6%) |
| 25% | +2.5% (+1.6%) | +2.5% (+1.7%) | +2.3% (+1.6%) |
| 50% | +5.1% (+3.3%) | +4.5% (+3.3%) | +3.5% (+3.0%) |
| All of it | +9.0% (+6.6%) | +7.0% (+5.9%) | +5.1% (+5.5%) |

**What speaks against leaning on it:** there's only about one a year. Until 2016 all 15 were ahead, and since then 8 of 11, by 6.1% on average (t 1.3), so the last ten years alone prove nothing. The
money is in one single stock for more than two weeks: McKesson fell 46% in March 2020, 24% more than the fund. Taxes and a broker's fees aren't in it, and not every broker offers it.

**The lookout for the next one** (`engine/special.py`) goes through the SEC's new papers every morning, and the app says in plain words what to do and when. It was tried on all 33 old swaps, morning by
morning, with their real papers: it found all 33, with the right last day and the right limit in all 33, the final number of new shares in 32, and the same day to buy as the tested rule in 32. (Once a
new last day was in the news a day before it was at the SEC.) Of 12,183 old offer papers it takes 74 for swaps, all 36 real ones among them. In the others it finds no terms, so they only say "needs a
look". On the real SEC it found Medtronic's swap the morning after it came out, and followed both new last days of Lennar's. Nothing that decides, grades or trades reads it.

For offers that pay money it was tried on the papers of all 426 old ones with a known price, each on the morning of its day to buy. It shows 424 of them, with the right price in 418, the right day in 422,
and all 7 that were called off. Four have two prices for two kinds of shares, one has a fund's value that it doesn't find, and one stock was split on the way, and for these it says "needs a look". What was paid in
the end it read in 375 of 405, all of them right. The app then says one thing for each day: wait for the day to buy, buy for at most so much, too expensive, tell the broker, sell on the market instead, or wait
for the money. A test checks the day, the highest price and the later days against the tested rule for more than 400 lines of the old table.

**The third practice account** (`engine/offers.py`) does nothing but these offers: $5,000 of its own, never more than 99 shares, and the rest in the fund. **The owner started
it on December 25, 2026, with at most half of its money in one offer.** Its first day is Monday, December 28. The first offer that it can buy is Gran Tierra on January 11. Tried on the old offers as if it had run every morning since 2001: of the 265 that were worth buying it bought 264 (one has no earlier price in our files), and all
264 ended the same way as in the tests, at most 0.06% apart. Here the account keeps what it earns, so it's soon so big that 99 shares hardly matter any more. That's the honest picture for an account that grows:

| Most in one offer, $5,000 at the start | Lead a year since 2001 | Last 10 years | Since 2023 | Years ahead |
|---|---|---|---|---|
| 10% | +3.7% | +1.4% | +0.9% | 23 of 26 |
| 25% | +6.3% | +2.1% | +2.0% | 23 of 26 |
| 50% | +7.7% | +2.2% | +1.5% | 24 of 26 |

**Three other ways to get more out of such offers failed, so everything stays as it is.** (Canada's cut isn't taken off in the first two. It would only make them worse.)

| | Offers | Better than the fund | Average lead | Why it failed |
|---|---|---|---|---|
| Nineteenth round (`engine/lab_first.py`, 1 try): buy on the first good day, not on one fixed day | 155 | 79% | +4.5% | The money is away for 23 trading days, not 11, and only 23 offers more came. $5,000 with a quarter in one offer: +3.6% a year in the last 10 years, +4.9% with the old rule |
| Twentieth round (`engine/lab_more.py`, 1 try): more than 99 shares, if the company picks the price from a range | 68 | 60% | +1.4% | Such a share isn't first. The companies took 71% of them on average, and the rest was sold for 5% less. In the same offers a share that goes first made +3.7% |
| Twenty-third round (`engine/lab_part.py`, 1 try): funds that buy back a part of their own shares for almost their full value, without a rule for small owners | 42 | 57% | +0.8% | The gap was smaller by the day to buy (5% instead of 7%), the funds took 70% of the shares, and the rest lost 3.3%. In 2014 to 2019 it was −0.2% |

An eighteenth idea was put aside before any price was looked up: companies that go private and pay owners of few shares a fixed price. Of 367 such deals since 2001 only 7 since 2012 could have been bought.

**Are there other promises to small owners?** The SEC's text search was asked for all of them since 2001 (`engine/lab_search.py`). No other kind of paper has them often enough. Mergers that pay small owners in
cash come closest, with about 45 in 26 years. The table of 36 swaps is nearly complete: one is possibly missing (CVR Energy for CVR Refining, 2018).

**But the search found the next big swap.** Eaton wants to give its owners shares of its car and truck parts business for Eaton shares, and that business then joins with Dana. The draft of November 30, 2026 has the
rule for owners of fewer than 100 shares, and expects it in the first four months of 2027. `offers.toml` holds such announced swaps, written down by hand with their source, and the app shows them until the real
papers come. A rehearsal with that draft and made-up numbers in its blanks found a mistake in the reader: it couldn't find a new company whose name ends with a bracket, like "Mobility (USA) Corp", so it would
have missed the terms. It's fixed, and a test keeps it that way.

A twenty-ninth idea was put aside too, before any result was looked at: funds like these that an outside investor pressures to pay out their full value (`engine/lab_attack.py`). The SEC has 197 usable cases since 2002, but only 44 with
funds that move like the S&P 500. One such fund swings by 15% a year against it, so even a real 5% couldn't have been told from luck, and funds of this kind made about 4% a year less than the S&P 500 since 2011.

**Twenty-seventh and twenty-eighth round: funds that people sell for the tax in December** (`engine/lab_yearend.py`, `engine/lab_alike.py`, 1 try each). Closed-end funds belong mostly to small savers. Whoever sells one at a loss before
New Year pays less tax, so the losers can get too cheap in December, and three studies saw them recover in January. The rule: buy 10 of them on the fourth-last trading day of the year, sell them on the last one of January, and leave the
money in the S&P 500 fund for the rest of the year. 24 turns of the year, from December 2002 to January 2026, after costs, against the S&P 500 fund:

| Which 10 | Lead on average | t | Years ahead (18 were needed) | Bought 2002 to 2009 | 2010 to 2017 | 2018 to 2025 | The worst | The best |
|---|---|---|---|---|---|---|---|---|
| The biggest losers of the year | +3.6% | 3.7 | 16 of 24 | +4.7% | +3.7% | +2.5% | −4.4% | +15.4% |
| Those that move most like the S&P 500 | +0.5% | 1.5 | 13 of 24 | +1.1% | +0.2% | +0.2% | −1.9% | +3.3% |

**Both failed.** The first one is the closest miss of all rounds: the lead is real on average, but it isn't steady. Most of these funds hold bonds, so it hangs on what the S&P 500 does in January, and in these 24 years that was nearly nothing on
average (+0.1%). It also isn't only the losers: all such funds together were 2.9% ahead without costs. The second form was made to take the luck out, and most of the lead went with it. What both rules would buy on December 28, 2026 is written
down in `engine/lab_yearend.csv`, and the result comes in February (Lab workflow, `what` = yearend). That's one fresh year, and nobody buys anything because of it.

Not worth a round: buying what activist investors buy, the day after they report it. A real fund (DDDIX) has done just that since 2011, and a price site showed it at 7.7% a year over ten years, against 10.5% for the S&P 500.

**Twenty-fifth round: companies that split their shares** (`engine/lab_splits.py`, 2 tries). Old studies found that such stocks do better, on the days around the split and in the year after. A split is known at least ten days before, so it could
have been a lead with many separate bets:

| | Cases | Lead | Until 2004 | 2005 to 2014 | Since 2015 | t (3 was needed) |
|---|---|---|---|---|---|---|
| Own the stock from 5 trading days before the split to the day after | 1,151 | +0.5% each | +0.9% | +0.3% | −0.3% | 2.1 |
| Own it for the year after (S&P 500 companies, the failed ones too) | 2,001 | +1.0% a year | +0.1% | +4.0% | −0.8% | 0.7 |

**Both failed.** The first one was real once and is gone. For the second one there are only 1 to 17 such companies at a time since 2009, too few to tell a lead from luck.

**Twelfth round: hundreds of small bets around days that are known long before** (`engine/lab_dates.py`, S&P 500 companies, 2007 to 2026, 3 tries):

| Own a stock only | Lead a year before costs | The trades cost | What's left | t (3 was needed) |
|---|---|---|---|---|
| around its earnings report | +4.2% | 4.2% | −0.0% | 2.2 |
| before it pays a dividend | +1.4% | 3.4% | −1.9% | 1.4 |
| in the month that was good for it in earlier years | +2.0% | 2.4% | −0.4% | 1.3 |

**All three failed.** The one around earnings reports is probably real, but moving all the money 21 times a year costs exactly what it brings.

**Thirteenth round: closed-end funds that fell behind their twins** (`engine/lab_funds.py`, 426 funds, 2 tries). These funds can cost less than the stocks inside them. Each year's
return, the middle of 4 start days:

| | 2003 to 2010 | 2011 to 2018 | 2019 to 2026 |
|---|---|---|---|
| The 10 that fell behind the most | 16.8% | 4.5% | 5.6% |
| The same, only funds that move like the S&P 500 | 9.7% | 5.3% | 10.4% |
| All funds on the list | 9.7% | 6.2% | 7.4% |
| S&P 500 fund | 6.1% | 11.3% | 15.7% |

**Both failed.** It worked until 2010 and hasn't since, and these funds own many bonds, which grew far less than the S&P 500.

**Eleventh round: offers with a rule for small owners** (`engine/lab_offers.py`, 2 tries). Now and then a company offers to buy back its own stock until a fixed day. Many of these
offers say: whoever owns fewer than 100 shares is bought first and completely. So a $20,000 account gets something that a big fund can't use. 12,183 offer papers were read, 1,032 name
such a rule, 797 count, and 330 of them have the right prices. (Most of the others are companies without a stock market price, or companies that no longer exist.)

| At most $2,000 in each offer | Offers bought | Lead over the fund for each | t (3 was needed) | Lead a year for the account | Years ahead |
|---|---|---|---|---|---|
| Buys the day after the offer comes out | 106 | +3.4% | 4.3 | +1.0% | 21 of 26 |
| Buys 5 trading days before it ends | 102 | +3.9% | 5.2 | +1.1% | 19 of 26 |
| The same, corrected for Canada's cut (`engine/lab_tax.py`) | 101 | +3.6% | 5.2 | +1.0% | 18 of 26 |

**Both failed, because there are too few of them:** 3.2 a year in the last 10 years, and the rule asked for 5. The early way passed the other three parts of the rule, and the late one was ahead in 73% of
the years, where 75% was asked for. With at most a tenth of a $20,000 account in each offer the lead is small, and since 2023 there was almost nothing: +0.2%, −0.8%, +0.1% and +0.2% of the account a year.
Some lines of the table were wrong and are corrected (Herbalife split its stock in two during its offer of 2018, and 13 more), and the verdict was the same each time. Round 17 above tested the late way
again, on offers that this round couldn't check.

**Fourteenth round: stocks that were thrown out of the S&P 500** (`engine/lab_dumped.py`, 2 tries). When a company leaves the S&P 500, every index fund has to sell it, so its price can fall too
far. This is the first test here with the failed companies in it. The prices come from the official reports of Vanguard's index funds, 1994 to 2026: 363 stocks that were thrown out and went on,
301 of them from $5.50 on. What happened to each one that disappeared was looked up in its filings (19 were bought, 6 failed, 7 were dropped by all funds). 171 stocks could be compared with a
second price source, and they fit. All numbers are after costs and without dividends, on both sides:

| Keeps each stock for | Lead over the fund per stock | Bought until 2004 | 2005 to 2014 | From 2015 on | The middle stock | Without the 10 best | The account a year, and the fund | Years ahead |
|---|---|---|---|---|---|---|---|---|
| 1 year | +2.7% | +10.4% | −0.4% | −0.9% | −4.7% | −5.1% | 7.9%, 9.2% | 16 of 32 |
| 3 years | −10.9% | +7.3% | −6.4% | −31.7% | −22.3% | −22.3% | 8.6%, 9.2% | 15 of 32 |

**Both failed.** It worked until 2004 and hasn't since, and ten big winners made more than all of the lead. Researchers had found that such stocks beat the ones that come in by over 22% in a year.
Here they did too, but by far less: the 727 stocks that came in were about 1 to 4% behind the fund after their first year (read by the program, which misses some splits). Better than the
newcomers isn't better than the fund.

## Does the time of day matter? (past-data test, December 23, 2026)

The plan and the pass rule were committed before the first result (`engine/lab_times.py`). 38 of 40 stocks drawn at random, 500 trading days, 121 recipes. Cheaper than the day's average price, less the same for the fund:

| Recipe | First year, practice | Second year |
|---|---|---|
| Best of 121: always at 10:45 AM | +0.070% (t 3.8) | +0.007% (t 0.5) |
| Always at 12:45 PM | +0.022% (t 1.7) | +0.032% (t 2.9) |
| Wait for a dip or a rise, looking every 15 minutes, average of 32 | +0.032% | +0.017% |
| The same, looking once an hour | +0.028% | +0.018% |

- **Nothing passed.** The best of the first year had to be at least 0.02% cheaper in the second year too.
- **Looking more often than once an hour gained nothing.** So there's one visit an hour, and an order is bought at the first visit from 10:45 AM on, unless the price is above its limit.
- This score leans a little to the good side: any random moment gets about +0.01% to +0.02%. The live score on the Report screen is measured the other way round, without that lean.

## At what hour should it sell? (past-data test, December 23, 2026)

The plan and the pass rule were committed before the first result (`engine/lab_sells.py`). The same 38 stocks and 500 days, 145 more recipes.

| Question | Best recipe on the first year | First year | Second year |
|---|---|---|---|
| A sale that is ordered: which hour? 121 recipes | Always at 3:15 PM | +0.005% (t 0.4) | −0.033% (t −2.6) |
| Sell by itself after a big move? 24 recipes | After a fall of 3 usual daily moves, out for 5 days | −0.146% a day (t −0.4) | −0.302% a day (t −1.1) |

- **Nothing passed.** Selling after a big fall or jump was worse than keeping the stock in the first year, with every one of the recipes that sold often enough to judge.
- So sales happen in the same minute as buys, the first visit from 10:45 AM on. That way the money moves over in one go.
- The one sale that a visit decides by itself is the emergency rule from before (25% behind the market since the buy). It wasn't tested again: it is the same rule, checked every hour in place of once a night.

## Famous companies that are about to open (asked for on December 24, 2026)

`ipos.toml` lists them, and `engine/ipos.py` looks them up every morning: papers at the SEC, the calendar of openings at Finnhub, one headline from Hacker News, and our own prices once a stock trades. Tried for real on December 24: the SEC and Hacker News answered for all 15. It found the papers of Anthropic, SpaceX and Cerebras (24, 23 and 27 days before their first day) and none yet from the 12 that are still on their way. The calendar needs the Finnhub key, so its first real try is on GitHub. What people said in the news is typed in by hand, each with its day and link, and gets old: check it when a company makes news.

### Buy a new stock on its first day, or wait? (past-data test, December 24, 2026)

The ninth round, plan and rule committed first (`engine/lab_new.py`), 4 ways to wait. Every company that opened since January 13, 2025 with at least $100 million traded on its first day. The price later against the end of the first day, both measured against the S&P 500 fund:

| Wait | Cheaper, opened in 2025 | Cheaper, opened in 2026 | The middle one | 200 most traded other stocks | Answer |
|---|---|---|---|---|---|
| From the first trade to the end of that day | 25 of 53 | 21 of 43 | the same | 52%, the same | Not clear |
| 1 month | 37 of 53 | 25 of 43 | 8% cheaper | 52%, the same | Not clear |
| **3 months** | **39 of 53** | **30 of 41** | **21% cheaper** | 57%, 3% cheaper | **It paid to wait** |
| **6 months** | **41 of 53** | **26 of 36** | **24% cheaper** | 59%, 5% cheaper | **It paid to wait** |

- The IPO screen says so, and the first screen does on the days when one opens. Counting the few big winners doesn't change it: on average the price was 15% lower after 3 months.
- The middle new stock got as low as 62% of its first day's end within 6 months.
- Two years are a short time, and all of these companies lived through the same markets.
- The first run had 3 empty shells in it, because our own list was missing their code. The table is without them, and the answers are the same.

## Sources, tried on December 23, 2026

| Source | State | What that means |
|---|---|---|
| Massive | No key yet | Without it there are no live S&P 500 fund prices, so no decisions |
| Backup prices | Works | 2,020 stocks up to December 21, but its fund prices stop on November 20 |
| SEC company data | Works | 677 companies loaded |
| SEC ticker list, search, insider files | Refused without an email | Set `CONTACT_EMAIL` |
| Bluesky, Hacker News, arXiv, USAspending | Work | |
| ZipLime on Hugging Face | Answered | Purchases by members of Congress and the 10 biggest stocks of 26 famous investors, new every night. From official filings |
| FINRA, FRED | Off since December 24 | They work, but their terms don't allow programs that predict trades, or AI. So no count of shares sold short, and no bond spread |
| FinBERT | Works | Runs on your computer only |
| Finnhub | No key yet | No company news |
| GDELT | Didn't answer | Not needed. It adds coverage |
| Wikipedia | Refused this shared cloud address | Probably works at home |
| X, Stocktwits | Off | X costs money. Stocktwits blocks scripts |

Sources without a real answer yet are tested with small answers written by hand in the real shape (`tests/test_sources.py`).

## Choices I made

- A price-fall emergency only sells the analysts' half. The Rider keeps its own rules.
- A stock sold after a 25% fall can be bought back on a later Saturday if it qualifies again, but never in the same run.
- A form that only registers shares for some later sale (S-3) doesn't count as a share offering. A real sale does.
- The Rider's and short term's brakes stay on until you type `carbon resume`.
- "Me" on the scoreboard starts at 100 on your first copy. Money you haven't used counts as the fund, or as cash if you change that in Settings.
- If you hold a stock that the AI doesn't, you get a sell ticket, because nobody is watching it for you.
- Tickets for a new round stay open for 5 trading days.
- If the shadow brain takes over, the voting analysts become the shadow.
- 34 of 589 past index members have no filings here, because their old symbol or number couldn't be traced.

## The final review

A second reviewer compared the code with `SPEC.md`. Fixed, each with a test:

1. If the computer died in the middle of a run, that day's trades could be lost. Now everything is saved in one step at the end.
2. Auditor, delisting, merger and fraud filings are read for every stock. Before, only for the top 150.
3. Moving to another stock exchange no longer counts as a delisting.
4. A company that buys another one is no longer marked as being bought. A lawsuit by shareholders is no longer a fraud charge.
5. A stock sold in an emergency can't be bought back in the same run.
6. What blocks a new buy, or pauses buying, now also stops adding to a stock already held.
7. Bank notes no longer count as share offerings.
8. Insider trades since the last quarter are read for the best ideas and everything held. Other stocks show them as missing.
9. Posts and news read this morning count this morning.
10. For news after 4 PM, "already priced in" starts at that day's close.
11. SEC times are UTC, and are now turned into New York time.
12. The radar shows share offerings and insider sales as counts, not as growth.
13. Banks and landlords get a true reason about return on their owners' money.
14. Emergency money goes into the fund at once. The economy reader is only judged on cash it asked for. Sell tickets show the practice period too. The radar now counts posts and new theme funds, skips the excluded phrases, and learns each company's share of a theme from its yearly report.

Still open:

- When two companies merge, the buyer sometimes files a DEFM14A too. The skeptic then blocks the buyer as well. That's too careful, and never causes a buy.
- Theme shares are half my starting estimate and half how often the yearly report names the theme. That's a rough guess.
- How much of a filing search counts a phrase next to an excluded phrase is an estimate, because search sites only give totals.
- In 36 of the 1,750 companies outside partners own more than 30% of the business, like Interactive Brokers or Blackstone. Their sales and cash count for all owners, and the price only for the listed part, so they look cheaper than
  they are in two of the four parts of "value". That clue has 3 of 100 points, so it moves almost nothing.
