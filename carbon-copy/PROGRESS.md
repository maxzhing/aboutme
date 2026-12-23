# Progress

Every phase is built. What still needs you: free keys, a contact email for the SEC, and a passphrase if you want the page on your phone.

| Phase | State | Proof |
|---|---|---|
| 0 Setup | Built. No keys yet | `carbon setup` makes one real call per source. The starter time machine gives every number in section 13 |
| 1 Data | Built, and checked on real filings | Apple, Microsoft, Walmart, Johnson & Johnson, Exxon and Nvidia: sales, profit and free cash flow all match their yearly reports, as of the day after filing. Market values match 14 of 15 known ones within 4% |
| 2 Rider, short term, analysts | Built | Same 10 and 5 stocks as the starter kit on 12 month ends. The exact-answer and no-peeking tests pass |
| 3 Skill test, time machine | Built and passing | Tables below |
| 4 Accounts, brakes, ledger | Built | A demo year runs in 50 seconds, and changing one old byte is detected |
| 5 App | Built | 33 states, each on phone and desktop, light and dark: `node tests/app_check.mjs` |
| 6 News, Ripple, Crowd, Candles, X | Built | 48 hand-labeled headlines. FinBERT gets the tone right on 20 of 21 clear ones. X stops exactly at its cap, and spends nothing at 0 |
| 7 Boom radar | Built, tested on hand-written answers | Every theme gets a stage with evidence. arXiv, Hacker News and USAspending answered for real |
| 8 Learning | Built | A made-up year matches the trust formula. `engine/starter_brain.json` lists every exam |
| 9 Schedule, locked page | Built. No real morning run yet | It needs your computer and your keys |
| 10 Review | See the end | |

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
| 2001 to 2012 | $41,474 | $33,572 | $27,112 | $38,517, $33,521 |
| 2013 to Nov 2020 | $58,319 | $115,587 | $56,522 | $44,761, $43,999 |
| 2021 to Nov 2026 | $42,152 | $53,251 | $40,245 | $36,479, $34,700 |

With company clues from real SEC filings:

| Period | Long term | Short term | S&P 500 fund | Typical random picker (long, short) |
|---|---|---|---|---|
| 2010 to 2016, practice | $41,614 | $48,600 | $45,504 | $42,316, $42,908 |
| 2017 to Nov 2020, sealed | $31,459 | $59,885 | $33,615 | $28,956, $27,296 |
| 2021 to Nov 2026, second exam | $33,867 | $50,098 | $40,245 | $35,124, $35,305 |

What this says, good and bad:

- **Long term with company clues trailed the fund in all three periods.** In two of them it also trailed a typical random picker.
- **The analysts have no proven skill.** Their scores were +0.000, +0.030 and +0.018 on a scale where 0 is a coin flip. None is far enough from 0 to rule out luck.
- **Short term did better, with wild swings.** Its worst fall was 60%, and it was up to 42% behind the fund. Five stocks at a time is mostly luck.
- **The 2017 to 2020 short-term result is "too good",** so it was treated as a leak. Replacing every price after a day changed nothing before it. Week-old information gave $66,180 and two-week-old $47,497. So it isn't a leak.
- Dead companies are missing from the old prices: 74% of the index has prices in 2001 to 2012, 84% in 2010 to 2016, and 92% or more later. That flatters every result.
- Recipes tried: 9 here and more than 22,000 in the starter kit. The best of many tries is usually luck.

Final training after the exams moved the votes: Quality 13 to 21.6, Growth 12 to 16.1, Ripple 5 to 12.2, Owners 25 to 20.9, Trend 18 to 16.7, and Value 18 to 0.5. Value did badly in 2017 to 2020. That's what the formula says, and it's a big move on weak evidence.

## Sources, tried on December 23, 2026

| Source | State | What that means |
|---|---|---|
| Massive | No key yet | Without it there are no live S&P 500 fund prices, so no decisions |
| Backup prices | Works | 2,020 stocks up to December 21, but its fund prices stop on November 20 |
| SEC company data | Works | 677 companies loaded |
| SEC ticker list, search, insider files | Refused without an email | Set `CONTACT_EMAIL` |
| FINRA, Bluesky, Hacker News, arXiv, USAspending | Work | |
| FinBERT | Works | Runs on your computer only |
| Finnhub, FRED | No key yet | No company news, no bond spread |
| GDELT | Didn't answer | Not needed. It adds coverage |
| Wikipedia | Refused this shared cloud address | Probably works at home |
| X, Stocktwits | Off | X costs money. Stocktwits blocks scripts |

Sources without a real answer yet are tested with small answers written by hand in the real shape (`tests/test_sources.py`).

## Choices I made

- A price-fall emergency only sells the analysts' half. The Rider keeps its own rules.
- A stock sold after a 25% fall can be bought back if it qualifies again.
- The Rider's and short term's brakes stay on until you type `carbon resume`.
- "Me" on the scoreboard starts at 100 on your first copy. Money you haven't used counts as the fund, or as cash if you change that in Settings.
- If you hold a stock that the AI doesn't, you get a sell ticket, because nobody is watching it for you.
- Tickets for a new round stay open for 5 trading days.
- If the shadow brain takes over, the voting analysts become the shadow.
- 36 of 594 past index members have no filings here, because their old symbol or number couldn't be traced.
