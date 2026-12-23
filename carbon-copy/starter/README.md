# Starter kit: 98 years of past markets, and what they taught

- `starter_brain.json`: the first round of training. Starting votes, the recipes for the Rider and short-term mode, the odds for every length of time, and a trained challenger.
- `timemachine/`: working code that replays the past without telling the AI the answer.

```
pip install numpy scipy scikit-learn numba
python timemachine/run.py all      # about 500 MB of downloads the first time
python timemachine/run.py train    # refits the price brain
python timemachine/cleandata.py    # 63 years of company clues, dead companies included
python timemachine/rider.py        # riding winners: 81 years in big groups, then 20 years with 10 real stocks (run `run.py all` first)
python timemachine/modes.py        # short-term and long-term mode with real stocks, 2001 to November 2026, and the odds
python timemachine/modes.py stops  # why there is no stop-loss
```

What it covers: the price clues only (trend, stability, candles and 14 more), on S&P 500 companies from 2001 to November 2020, plus 1,455 Nasdaq stocks up to May 2023. It can't test news or posts. `cleandata.py` covers company clues in a different way: groups of stocks from 1963 to 2026 (profitable, cheap, winning, buying back shares and so on), from Ken French's data library, with the companies that died included. The starting votes come from there.

What was learned from more than 22,000 versions:

- The ones that crushed the S&P 500 because they were tuned on the past mostly lost on later years.
- Riding winners (`rider.py`) is the one idea that beat the market in all three eras tested, 1945 to 1963, 1963 to 2012, and 2013 to September 2026. It also worked in Europe and a little in the rest of Asia, but not in Japan.
- Its lead since 2013 is small enough to be luck, and from July 2008 it is still behind.
- On a sealed exam with real stocks, January 2021 to November 2026, the Rider and the whole long-term machine beat the S&P 500 fund on all 4 start days.
- Trading faster did worse on 100 years of daily prices and in the sealed exam. Holding only 5 stocks and checking once a month did better, with bigger drops. That is short-term mode.
- Over 3 months, short-term mode beat the fund 51% of the time. Its average gain was almost double because its wins were bigger than its losses, and most of the lead came from a few giant winners.

Known flaw: companies that failed or were bought are missing. In the older prices, 69% of the S&P 500 is there in 2001, 85% in 2013 and about 100% in 2020. In the newer prices it is about 83% in 2021 and nearly all of it by 2026. That makes every strategy look better than it was, so always compare with the random pickers and not only with the S&P 500 fund.

Sources: stock groups from Kenneth R. French's data library (Dartmouth), built from CRSP. If his site can't be reached, copies on GitHub are used. Prices up to 2020 from Microsoft's Qlib project (collected from Yahoo Finance), prices from 2018 to 2026 and the member list from akane-cooo/us-stock-data (MIT licence), S&P 500 fund returns from Racuden28/30-quant-research-projects, sectors from FinanceDatabase, VIX from the `datasets` project, Nasdaq prices from skfolio. For personal research.
