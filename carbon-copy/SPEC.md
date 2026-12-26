# Build Carbon Copy: a stock AI that trades practice money, so I can copy its best trades

Build everything in this file, start to finish, in this folder. Be ambitious: I want the full version with real data, a polished app, empty and error states, and tests that pass.

**How to work**

- Read this whole file before you write code. Copy it to `SPEC.md` and build against that.
- If this folder already has an older stock-analysis prototype or trading bot, read it first and reuse the parts that work.
- The `starter/` folder has working code that replays 20 years of real prices, and a first round of training. Read `starter/README.md`, run it once, and reuse it. If the folder is missing, ask me for it before you go on.
- Follow the build order in section 18. Commit after each phase. Keep a short `PROGRESS.md` so a new session can pick up where you stopped.
- Show me evidence for each phase: the command you ran and its real output, or a screenshot.
- Make sensible choices on your own. Stop and ask me only about API keys, the page passphrase, publishing, or spending money.
- Explain things in plain words. I'm not a finance professional.
- Prices and limits in this file were checked in December 2026. If the live docs disagree, trust the docs, tell me, and update `SPEC.md`.

---

## 1. What it is

Carbon Copy has two parts.

1. **The engine** is a Python program on my computer. It gathers data, scores about 1,300 US stocks, and trades two practice accounts, one for each mode. Each starts with $20,000 of pretend money. It runs by itself. Its brain is math plus a small language model stored on the computer, so it never needs a paid or cloud AI service.
2. **The app** is one HTML file. It shows each practice trade as an order ticket. I copy the ones I like by hand in my own brokerage app, scaled down to my own budget (default $100).

**I pick a mode with one switch at the top of the app:**

- **Short term** holds only 5 stocks and is for rounds of 1 to 12 months. Money moves faster, up and down.
- **Long term** holds more stocks and is for years. Half of it belongs to the Rider, which rides the strongest industries and stocks. The other half belongs to eleven analysts.

Both modes run all the time, so switching never resets a record. Everything in this file is about long term unless it says short term.

In long term, how big each practice trade is depends on how sure the AI is. Trades run from about $300 up to 10% of the account, which is $2,000 at the start and more as the account grows. In short term, every trade is a fifth of the account.

The program never connects to a brokerage and never places a real order.

**The goal** is to beat an S&P 500 index fund after costs, over years, and to know honestly whether it's doing that. Any money the AI isn't sure about stays in the S&P 500 fund, so a week with no good ideas costs almost nothing.

---

## 2. Rules that can't bend

1. **No peeking at the future.** Every number is stored with the time it became public. A decision uses only what was public before that decision.
2. **No made-up data.** If something is missing, show it as missing and lower that stock's data score. Sample data appears only in a mode clearly labeled Demo.
3. **No promises.** Never show an accuracy, win rate or profit that wasn't measured on live practice predictions. Label anything from old data "past-data test".
4. **The record is permanent.** Predictions and practice trades go into an append-only ledger. Each day's file includes the SHA-256 of the file before it. No resets, no edits, no back-dated trades.
5. **The risk limits are plain code.** The learning part can never change them.
6. **Private things stay private.** API keys live in `.env`, which is gitignored and which you never read (add a deny rule for it in `.claude/settings.json`). My real trades and budget live only in the app on my device. Never write my name, my brokerage or my account type in the repo.
7. **Respect every source's terms and rate limits.** No scraping X or Reddit.
8. **It costs $0 a month by default.** Anything paid is off until I turn it on, and has a hard monthly cap in code.

---

## 3. How it fits together

```
carbon-copy/
  SPEC.md  PROGRESS.md  README.md  CLAUDE.md        (keep CLAUDE.md under 60 lines)
  config.toml  .env.example  pyproject.toml
  engine/
    sources/     one small adapter per data source
    analysts/    one file per analyst
    rider.py  short.py  score.py  odds.py  sizing.py  picks.py  skeptic.py
    text.py  themes.py  account.py  learn.py  review.py
    run.py  cli.py
  app/template.html
  starter/       already here: the time machine and starter_brain.json
  tests/
  data/          gitignored: carbon.db, ledger/, models/, cache/
  out/           carbon-copy.html (for this computer), index.html (locked, for online)
```

**Tech:** Python 3.12+ with `uv`, numpy, pandas, scikit-learn, httpx, onnxruntime, tokenizers, pytest, SQLite. The app is plain HTML, CSS and JavaScript in one file: no frameworks, no CDN, no outside requests.

**Commands:** `carbon setup`, `carbon run`, `carbon open`, `carbon backtest`, `carbon skilltest`, `carbon publish`, `carbon status`, `carbon pause`, `carbon resume`.

### Schedule (US Eastern time, after trading days only)

| When | What happens |
|---|---|
| Tuesday to Saturday, 6:15 AM | Load the last trading day, rescore every stock, grade old predictions, fill practice orders, check held stocks for emergencies, rebuild the app |
| Saturday run | The weekly decision, using Friday's close. New tickets are for Monday |
| First Saturday of the month | New picks for short term and for the Rider, learning update, mistakes report, search for new themes |

- It runs in the morning because the free price plan only unlocks a day's prices after midnight Eastern.
- It decides once a week because, in a simulation of these rules, going from daily to weekly decisions cut the trades I'd have to copy from about 17 a month to about 10, with results at least as good. The Rider adds about 7 a month.
- Install the schedule with launchd on Mac, Task Scheduler on Windows, or systemd on Linux. A missed run must start when the computer wakes up.
- To catch up, process missed days in order. Orders already written down before the gap fill at their proper day's price. If a Saturday decision was missed, decide now for the next trading day. Never pretend a decision was made while the program wasn't running.
- Running twice on the same day must change nothing the second time.
- Handle market holidays, half days and daylight saving time.

### The funnel (this keeps it fast and free)

| Stage | Which stocks | Work done |
|---|---|---|
| 1 | Every eligible stock, about 1,300 | Price and company math, every run |
| 2 | Top 150, plus anything held | News, filing text, customers and suppliers |
| 3 | Top 30, plus anything held | Tweets and posts, the skeptic's checks |
| 4 | Long term: the Rider's 10, plus up to 8 from the analysts. Short term: 5 | The practice accounts |

**Eligible stocks:** US-listed common stocks above $5.50, with typical trading of at least $20 million a day (63-day median of close × volume) and at least 252 trading days of history. Leave out ETFs, funds, SPACs, units, warrants, and companies with a signed buyout. My brokerage account can't buy stocks at $5 or less, leveraged or inverse funds, options, crypto or IPOs, and can't short or use margin, so the AI can't either.

---

## 4. Settings

Put every number in `config.toml` with a comment in plain words. No magic numbers in the code.

```toml
[account]                     # long term, unless it says short
practice_start    = 20000     # pretend dollars, for each mode
max_position      = 0.10      # most in one stock: $2,000 at the start, more as the account grows
max_theme         = 0.20      # most in one theme, like quantum
max_sector        = 0.30
max_active        = 0.50      # most in the analysts' picks; what they don't use sits in an S&P 500 fund
max_holdings      = 8         # for the analysts
min_position      = 0.015     # smaller targets become zero
min_change        = 0.03      # ignore smaller changes to a stock already held
kelly_fraction    = 0.25
cost_per_side     = 0.0010    # 0.10% for spread and slippage
fund_cost         = 0.0001    # 0.01% for the S&P 500 fund

[decisions]
main_horizon      = 63        # trading days, about 3 months
other_horizons    = [21, 252]
enter_score       = 1.75
exit_score        = 0.25
min_edge          = 0.004     # expected edge must beat 4 x cost_per_side
held_head_start   = 0.5       # ranking bonus for stocks already held, cuts pointless swaps
practice_days     = 63        # tickets say "practice period" until then

[rider]
share             = 0.50      # its part of the account
industries        = 5         # hottest industries, one company from each
winners           = 5         # companies from the strongest 10% of stocks
wait_months       = 24        # waits in the fund if the S&P 500 fund is lower than this long ago
min_change        = 0.015     # don't resize a holding this close to its slot
behind_sp500      = 0.40      # its only brake

[short]                       # short-term mode
industries        = 3         # hottest industries, one company from each
winners           = 2         # companies from the strongest 10% of stocks
wait_months       = 24        # same crash check as the Rider
min_change        = 0.03      # don't resize a holding this close to its slot
behind_sp500      = 0.50      # its only brake
rounds            = [1, 3, 6, 12]   # how many months a round can last

[trust]
prior_mean        = 0.02
prior_sd          = 0.03
ic_sd_floor       = 0.10

[brakes]
drop_from_peak    = 0.20
behind_sp500      = 0.20

[paid]
x_monthly_usd     = 0         # 0 = tweets from X are off
```

---

## 5. Data sources

Write one adapter per source with the same shape: `fetch(since) -> rows`, with `value`, `about_date` and `public_at`. Each adapter has its own rate limiter, cache, retries with backoff, and a health status that shows in the app. If a source fails, the run continues without it.

| Source | Used for | Access |
|---|---|---|
| Massive (formerly Polygon), `GET https://api.massive.com/v2/aggs/grouped/locale/us/market/stocks/{date}` | Open, high, low, close, volume and average price (`vw`) for every stock in one call per day | Free key. 5 calls a minute, 2 years of history. A day's data returns 403 until after midnight Eastern |
| Massive reference data | Ticker types, splits, dividends, delisted tickers | Same key; confirm in the docs what the free plan includes |
| Past prices, 1999 to November 2020 | Testing and training | Free download through `starter/timemachine/getdata.py`, for personal research. S&P 500 members as they were on each date |
| Newer prices, January 2018 to now | Filling the gap, testing, and a backup if Massive is down | About 500 current S&P 500 companies, a new file after each trading day: `github.com/akane-cooo/us-stock-data`, MIT licence. Some split and dividend adjustments are wrong, so always clean it with the rules in `starter/timemachine/modes.py` |
| SEC EDGAR, `data.sec.gov` and `sec.gov` | Company financials with filing dates (`companyfacts`), 8-K news, insider trades (Form 4), share offerings, 10-K text | No key. At most 8 calls a second (their limit is 10). Send a User-Agent with my contact email from `.env` |
| SEC full-text search, `efts.sec.gov` | How many companies mention a theme, by quarter | No key |
| Finnhub | Company news (1 year), earnings calendar, past earnings surprises | Free key, 60 calls a minute |
| GDELT | Extra news coverage and volume | No key; one call every 5 seconds |
| FINRA short interest | Shares sold short, twice a month | Free |
| FRED | Interest rates, high-yield bond spread, VIX | Free key |
| Bluesky, `https://api.bsky.app/xrpc/app.bsky.feed.searchPosts` | Posts about a ticker | No login. Use `api.bsky.app`, because `public.api.bsky.app` refuses searches. No paging when logged out |
| Stocktwits symbol streams | Posts with bull or bear labels | Try it. If it blocks scripts, leave it off |
| X (tweets), recent search | Posts from people who matter, and crowd chatter | **Paid: $0.005 per post read. Off by default** |
| Wikipedia page views, Hacker News, arXiv, USAspending | Boom radar signals | No key |

- **First load** takes about 100 minutes, because 500 days at 5 calls a minute is slow. Show progress and make it resumable. For company history, use the SEC's bulk files (`companyfacts.zip` and the quarterly insider transaction data sets), not thousands of single calls.
- **Store raw prices** plus a table of splits and dividends, and compute adjusted prices when needed. Never overwrite history when a stock splits.
- **Financials** use the first filed value and its filing date. A later correction only counts from the day it was filed. Work out the fourth quarter as the full year minus the first three. Try several tags for revenue, because companies label it differently.
- **Match companies by CIK**, not ticker, because tickers change.
- **Keep dead companies.** If a stock is bought out or delisted, grade it at its last or cash-out price. Dropping it would make the results look better than they were. Save every day you download and never delete it: from now on this archive includes companies that later fail, which is what free history is missing.
- **Reddit stays off**, because its API now needs approval.

---

## 6. The eleven analysts

Each analyst turns its signals into one score per stock. Trend, Quality, Value, Owners and Stability start with votes learned from 63 years of data that includes the companies that died. The others are still guesses based on published research. The learning loop changes all of them slowly.

(+) means higher is better, (−) means lower is better.

| Analyst | Starting votes | Signals |
|---|---|---|
| **Trend** | 18 | Return from 12 months ago to 1 month ago (+, counts triple). Return from 6 months ago to 1 month ago (+). The same 12-month return after removing market and sector moves, divided by its wobble (+). Price ÷ 52-week high (+). Smoothness of the 6-month trend (+). Last 5 days' return (−, half weight) |
| **Growth and surprises** | 12 | Earnings per share versus the same quarter last year, divided by its usual swing (+). Sales growth (+). Change in sales growth (+). Price reaction in the 3 days around the last report (+, lasts 63 days). Guidance raised or cut, read from the 8-K press release (+/−) |
| **Quality** | 13 | Gross profit ÷ assets (+). Free cash flow ÷ sales (+). Net income minus cash from operations, ÷ assets (−). Change in operating margin over a year (+). Net debt ÷ operating income (−). Cash runway under 4 quarters (strong −). For banks, insurers and REITs use return on equity instead |
| **Value** | 18 | Earnings ÷ market value (+). Free cash flow ÷ market value (+). Sales ÷ enterprise value (+). Price-to-sales versus the stock's own history (−) |
| **Owners** | 25 | Number of different insiders buying on the open market in 90 days (+). Buybacks ÷ market value (+). Growth in share count over 12 months (−, counts triple, because companies that shrink their share count did best). Shares sold short ÷ shares outstanding (−). New activist stake, form 13D (+) |
| **Ripple** | 5 | Last month's return of its big customers, named in the 10-K (+). Last week's return of the industry's biggest companies minus its own (+). How the market reacted to competitors that already reported this season (+) |
| **Stability** | 0 | Size of daily swings not explained by the market (−). Biggest one-day jump in the last month (−). How far its market sensitivity is from 1 (−) |
| **News** | 5 | The news impulse from section 8 (+) |
| **Boom radar** | 3 | The theme score from section 9 (+) |
| **Crowd** | 1 | Change in the mood of posts (+). Chatter spike above 3 (−) |
| **Candles** | 0 | Engulfing, hammer, shooting star, morning and evening star, gap that holds, inside-day breakout, and a new 55-day high, each counted only on at least 1.5 times normal volume |

Stability and Candles start at 0. Calm stocks didn't beat random pickers before or after 2013, and candlesticks had a slightly negative score over 20 years. Keep scoring both every day. They can earn votes like any other analyst.

An **economy reader** doesn't vote on stocks. It moves part of the analysts' unused S&P 500 money into cash, 10 points for each warning that is on:

1. The S&P 500 fund is below its 200-day average.
2. Fewer than 40% of eligible stocks are above their own 200-day average.
3. The high-yield bond spread has risen more than 1 point in 3 months.
4. The VIX is above 30.

With three or more warnings, the analysts make no new buys. The Rider ignores all four, because it was tested without them. Track what the economy reader adds or costs as its own line on the report card.

---

## 7. The core algorithm

### The Rider (half of the account)
It rides whatever is already winning. That's also how it catches booms without guessing them. It's the best-tested part of the machine (section 13), so build it first. On the first Saturday of each month:

1. **Check for a crash.** If the S&P 500 fund is lower than it was 24 months ago, keep the Rider's half in the fund and stop here. After a crash, beaten-down stocks bounce the most, and riding winners loses badly.
2. **Find the 5 hottest industries.** Sort eligible stocks into about 70 industries, using the list that `getdata.py` downloads. An industry's heat is the 12-month return of its stocks, weighted by how much each one traded a year ago. Skip industries with fewer than 3 stocks. Buy the biggest company in each.
3. **Find the strongest 10% of stocks** by return from 12 months ago to 1 month ago. Buy the 5 biggest that aren't already picked.
4. **Give each of the 10 an equal slot,** 5% of the account. Sell anything that dropped off the list.

"Biggest" means the most dollars traded a day over the last 63 days. If the skeptic blocks a company for a signed buyout, a late filing, an auditor quitting or withdrawn financials, take the next one in line. Its other checks don't apply here, because this half buys stocks that have already gone up. The theme and sector limits don't bind the Rider either, but count its holdings when you size the analysts' picks, so the two halves don't pile into one theme. When both want the same stock and the limits allow it, add the sizes, up to 10% of the account. Working code is in `starter/timemachine/rider.py`.

### Short-term mode
It doesn't trade more often, because trading faster did worse on 100 years of daily prices and again in the sealed exam (section 13). It holds fewer stocks, so the money moves faster in both directions. On the first Saturday of each month:

1. Do the Rider's crash check. If it says wait, keep everything in the S&P 500 fund.
2. Buy the biggest company in each of the 3 hottest industries.
3. Buy the 2 biggest of the strongest 10% of stocks that aren't already picked.
4. Give each of the 5 an equal slot, 20% of the short-term account. Sell anything that dropped off the list.

Industries, heat, strength, "biggest" and the skeptic's trouble checks work exactly as they do for the Rider. The analysts and the theme and sector limits play no part here. Don't add a stop-loss or cash out early. Both were tested, and both made it worse overall. Working code is in `starter/timemachine/modes.py`.

Steps 1 to 9 are for the analysts' half of long term.

### Step 1: Score each signal
For each day and signal, rank all eligible stocks that have it. Turn the rank into a normal score: `z = inverse_normal((rank − 0.5) / n)`. Flip the sign for (−) signals. Subtract the sector average, using 11 sectors mapped from SEC industry codes (use the whole market if a sector has fewer than 10 stocks).

### Step 2: Score each analyst
Average the signals the analyst has. It needs at least half of them, or the score is missing. Rescale to mean 0 and standard deviation 1, then limit to −3 to +3.

### Step 3: Combine them
```
raw   = sum(votes[a] / 100 * score[a])        # a missing analyst adds 0
score = (raw − mean(raw)) / std(raw)          # across all eligible stocks that day
data_score = share of votes that had data     # 0 to 1
```
Use the full score for ranking. Limit it to −3 to +3 for the odds, edge and size.

### Step 4: Measure the normal wiggle
```
vol      = annualized standard deviation of (stock return − beta * market return), last 63 days,
           averaged half and half with its sector's median, limited to 0.18 to 0.80
wiggle_h = vol * sqrt(h / 252)
```

### Step 5: Edge
```
signal = trust_h * score            # trust is how good the AI has proven to be, see section 12
edge   = signal * wiggle_h
```
`trust_h` starts at 0.012, 0.02 and 0.03 for the 21, 63 and 252 day horizons. Only the 63-day one decides trades.

### Step 6: The buy, hold and sell ratio
- **Buy** is the chance that the stock beats the S&P 500 by more than half its wiggle over the period.
- **Sell** is the chance that it trails by more than that.
- **Hold** is everything between.

```
a = −inverse_normal(normal_buy)      # normal_buy and normal_sell are how often this really
b = −inverse_normal(normal_sell)     # happened to eligible stocks in the past data
buy  = Phi(signal − a)
sell = Phi(−signal − b)
hold = 1 − buy − sell
```
The real normal odds from 2013 to 2020 are in `starter/starter_brain.json`. For 63 days they are 28.5% buy, 40.3% hold and 31.2% sell. More stocks trail the S&P 500 than beat it, because a few big winners pull the average up. Always show the normal odds next to the ratio, because an honest ratio only leans a few points. If a stock ever shows 60% buy or more, treat it as a bug: stop and find the cause.

### Step 7: How sure, and how much
```
raw_size = max(0, kelly_fraction * trust_63 * min(score, 3) / wiggle_63)
size     = min(raw_size, max_position)
how_sure = round(10 * min(1, raw_size / max_position))      # 0 to 10
```
So a trade gets bigger when the score is higher, when the AI has earned more trust, and when the stock is calmer.

### Step 8: Pick (Saturdays)
1. If `trust_63` is 0.002 or less, the analysts hold no picks, and their half sits in the S&P 500 fund.
2. A **new** stock qualifies if `score ≥ 1.75`, `edge ≥ 0.004`, and the skeptic allows it. A **held** stock stays in the running while `score ≥ 0.25`.
3. Rank by score, with +0.5 for held stocks. Take the top 8.
4. Go down the list from surest to least sure and give each its full `size` until the analysts' half is used up. Cut a size to fit the theme and sector limits.
5. Turn any target under 1.5% into zero. For a held stock, ignore changes smaller than 3 points unless the target is zero.
6. Whatever the analysts don't use goes to the S&P 500 fund (use SPY prices), less any cash the economy reader asks for.

### Step 9: Sell reasons
Every sell ticket names its reason:
- its score fell below the exit line
- a surer stock needed the money
- it was trimmed to its new size
- an emergency

**Emergencies** are checked on every run, not just Saturdays: a filing that says past financials can't be relied on (8-K item 4.02), bankruptcy, a delisting notice, a fraud charge, or a fall of more than 25% behind the market since purchase. Sell all of it the next trading day.

---

## 8. The news and tweet reader

All of this runs offline with FinBERT (`ProsusAI/finbert`), exported to ONNX and made smaller (int8), on the CPU. It was trained on Reuters stories from 2008 to 2010 and phrases published in 2014, so it can't have memorized what stocks did recently. That makes it fair to test on past news. Its license is for non-commercial use, which this is.

For each story, filing or post:

1. **Merge copies.** Group near-identical stories, keep the earliest time, and count the outlets.
2. **Match the company.** Use names and tickers, and beware of tickers that are words (ALL, IT, ON, NOW). Set `about` to 1.0 if the company is the subject, 0.3 if it's one of a list, and 0 if only a keyword links them.
3. **Label the event:** earnings beat or miss, guidance up or down, contract, new product, trial or regulator decision, buyout, share offering, lawsuit or probe, recall, analyst rating, leadership change, insider trade, industry rule or standard, economy or policy, rumor, other.
4. **Tone:** FinBERT from −1 to +1.
5. **Size:** dollars in the story ÷ last 12 months of sales. Under 1% is 0.2, 1 to 10% is 0.6, over 10% is 1.0. Without a dollar figure, use a default for each event type.
6. **New:** 1 minus the similarity to that company's stories in the last 30 days.
7. **Source trust:** SEC filing 1.0, company release 0.8, major outlet 0.8, trade press 0.6, blog 0.3, crowd post 0.1.
8. **Already priced in:** compare the stock's move beyond the market since the story's first timestamp with its normal wiggle. If it already moved the story's way, shrink the effect.

```
impulse = about * tone * size * new * source_trust * (1 − min(1, move_already_made / 3))
```
`move_already_made` is in daily wiggles, and 0 if the stock moved the other way. The effect halves every 10 trading days, or every 30 for guidance and contracts. Add up a stock's impulses and limit the total to −3 to +3.

**A real case to test.** In early December 2026, quantum computing stocks jumped by double digits after warnings to adopt "post-quantum" encryption. That change is mostly new software, so it does little for companies that sell quantum computers. On headlines like those, the reader must say "industry rule or standard", keep `about` at 0.3 or less for the hardware makers, and keep the impulse under 0.2.

### Tweets and posts do two separate jobs

- **People who matter.** `voices.toml` lists official and company accounts: the Federal Reserve, the SEC, the White House, big-company CEOs, and the companies being held. Treat their posts as news with source trust 0.6 to 0.9. Important posts also show up in news coverage within hours, so weekly decisions still catch them when X is off.
- **The crowd.** For each stock, compare the number of posts with its own 60-day normal (`chatter_z`), and measure mood, number of different authors, and copy-pasted text. Drop bots and duplicates.

Crowd excitement is mostly a warning. In a Journal of Finance study (Barber and others, 2022), the stocks Robinhood users rushed into most fell 4.7% on average over the next 20 days, compared with the market. So a chatter spike makes a buy smaller, never bigger.

**If I turn X on:** count every post read in the database, stop at the monthly cap, and spend only on held stocks and the top 10 ideas. $2 a month buys 400 posts, or about 9 a week for each of 10 stocks.

---

## 9. The boom radar

Its job is to spot the next big theme early and to notice when a theme is already too popular.

**What past booms did next.** Since 1963, industries that had doubled in 12 months (83 cases) beat the market over the next 12 months only 45% of the time. So a boom alone is no reason to buy. The Rider handles booms that are already moving, under strict rules. The radar looks for ones that haven't moved yet.

**Starting themes** (`themes.toml`): quantum computing, AI chips and data centers, humanoid robots, nuclear and fusion power, space launch and satellites, gene editing, weight-loss drugs, new batteries, drones and defense tech, cybersecurity, self-driving vehicles, brain-computer interfaces. Each has search phrases, phrases to exclude, and its companies.

**Every month, for each theme,** measure growth over the last 12 months against the 12 before, as `log(1 + now) − log(1 + before)`, then compare it with the other themes as a z-score.

| Group | Signals |
|---|---|
| Early | Research papers (arXiv), developer talk (Hacker News) |
| Build | Government contracts (USAspending), companies mentioning it in filings, sales growth of its companies |
| Hype | News volume, Wikipedia views, crowd chatter, its stocks' 6-month return beyond the market, their price-to-sales versus history |
| Supply | New share offerings, insider selling, new theme funds launched |

| Stage | Rule | Stage score |
|---|---|---|
| Crowded | Hype ≥ 1.0 or Supply ≥ 1.0 | −1.0 |
| Fading | Hype falling two quarters in a row, and its stocks are below their 200-day average | −0.5 |
| Building | Build > 0.5 and Hype < 1.0 | +1.0 |
| Early | Early > 0.5 and Build ≤ 0.5 | +0.5 |
| Quiet | None of these | 0 |

Check the stages in that order. `theme score = stage score × how much of the company's business is in the theme`, estimated from its 10-K.

- Include suppliers, not just the famous names.
- The radar never buys by itself. A boom stock still has to pass every other step, and the analysts can never push a theme past 20% of the account.
- **New themes:** each month, find 2 and 3 word phrases that grew at least 3 times in new filings, across at least 5 companies. Show them in the app as suggestions. I approve them by adding them to `themes.toml`.

---

## 10. The skeptic

It argues against every buy. Its checks are plain rules, and each one that fires is printed on the ticket.

| Check | What it does |
|---|---|
| Data score under 0.6 | Block |
| Price under $5.50 | Block |
| Buyout already signed | Block |
| Late filing, auditor quit, or old financials withdrawn, in the last 12 months | Block |
| Share offering in the last 30 days | Block |
| Chatter spike above 5 | Block |
| Up more than 25% in 10 trading days with no earnings report | Block |
| Earnings report within 5 trading days | Half size |
| Chatter spike above 3 | Half size |
| Three or more officers selling in 30 days, outside preset plans | Half size |
| Shares sold short above 20% | Half size |

Half sizes stack, down to a quarter at most. Log every block and half, and later check whether each rule helped.

---

## 11. The practice account

- **Fills.** An order decided on Saturday fills at the next trading day's average price (`vw`), usually Monday's, plus or minus 0.10%. That's close to what I'd get copying it at some point that day.
- **Skip price.** For a buy it is `last close × (1 + the stock's usual daily move)`, with the daily move limited to 4%. If that day's average price is above it, the practice order doesn't fill either. The AI must never get a price I couldn't.
- **Everything counts:** dividends, splits, buyouts, delistings. The S&P 500 fund gets its dividends too, so the comparison is fair.
- **One account for each mode.** They never share money, ledgers or brakes.
- **Three scores** for each mode, all starting at 100: the AI's account, the S&P 500 fund, and what I actually copied.
- **Side scores** for the Rider's half, the analysts' half and a typical random picker, so I can see which part is working.

**Brakes**
- The Rider has one brake. If its half falls 40% behind the S&P 500 from its best point, move that half into the fund and tell me. Its worst stretch in tests was 36%. The other two brakes watch the analysts' half.
- Short-term mode has one brake of its own, at 50% behind. Its worst stretch in tests was 43%.
- If their half falls 20% from its peak, make no new buys for 20 trading days, then use half sizes until half the loss is recovered.
- If it falls 20% behind the S&P 500 from its best point, sell all picks and move into the fund. Keep predicting without trading until 6 months have passed and trust is 0.015 or more.

Don't tighten the last brake to 10%. In the simulation, even an AI with strong skill fell more than 10% behind from its best point in 94% of three-year runs, and more than 20% behind in 25% of them.

---

## 12. How it learns from mistakes

### Grade everything
Every run, write down a prediction for every eligible stock and horizon, including the ones it didn't buy. Store the time, data cutoff, model version, analyst scores, trust, and odds. When the time is up, grade it.

For each day, `IC` is the rank correlation between that day's scores and what the stocks then did beyond the S&P 500, divided by their wiggle. Zero means no skill. A steady 0.04 would be very good.

### Earn trust slowly (first Saturday of the month)
```
n     = graded_days / horizon                  # overlapping days aren't separate evidence
p0    = 1 / prior_sd^2
p1    = n / max(std_of_IC, 0.10)^2           # standard deviation of the daily ICs
trust = (prior_mean * p0 + average_IC * p1) / (p0 + p1)
sd    = sqrt(1 / (p0 + p1))
chance_of_real_skill = Phi(trust / sd)
```
Past-data tests count as half as many graded days. On real prices, the IC of the price analysts swung by 0.12 to 0.16 from quarter to quarter, so one good or bad quarter means almost nothing.

### Change votes slowly
Do the same for each analyst, with `prior_mean = 0.07 × its share of the starting votes`. New votes are in proportion to each analyst's result, with nothing below zero, and total 100. Any analyst's votes move at most 2 points a month and never pass 30. This is how tweets and candlesticks can earn a bigger say, or lose the one they have.

### Let the better half grow
After 126 trading days, compare the two halves every 3 months. Move 5 points of the account to the one that is further ahead of the S&P 500. Neither goes under 30%. Change `share` and `max_active` together, so they always add up to 100%.

### Try new brains safely
The first challenger is the trained price brain in `starter_brain.json`. Train a new one each quarter, with gradient-boosted trees on all the signals. A challenger runs in the shadows and never trades. It replaces the current one only if it had a better average IC on at least 126 new days, and a block bootstrap puts the 90% range of the difference above zero. One switch per quarter at most.

### Never stop searching, safely (`carbon research`)
On quiet nights, let the machine invent and test new ideas by itself, under these rules:

- Everything up to November 2026 is now practice data, because it has been looked at. The only fresh exam left is the future.
- Log every idea, including the failures, and show the total count. The more ideas are tried, the higher the bar.
- An idea moves on only with a t of 4 or more on data that includes dead companies, and with a reason why it should work.
- It then predicts in the shadows for at least 126 trading days. It gets votes only if it helps on those new days.

### Sort the mistakes
Tag each losing trade with the first rule that fits:

| Tag | Rule |
|---|---|
| Whole market or sector fell | More than 60% of the loss came from there |
| News shock | A move over 3 daily wiggles within 2 days of a new story |
| Already priced in | It had jumped over 1.5 wiggles in the 10 days before buying |
| Misread | The analyst that argued hardest for it changed its mind within 21 days |
| Too early | It lost over 3 months but was ahead at 12 months (retag later) |
| Normal bad luck | None of these, and the loss was within its normal wiggle |

The monthly report counts the tags and suggests at most three things to look at. It never changes a rule because of fewer than 30 examples. Most losses will be normal bad luck, and reacting to those makes the AI worse.

---

## 13. The time machine: testing on the past without telling it the answer

Replay history one week at a time. At each step the AI sees only what was known that day and makes its picks. Only then does anyone look at what happened next. Working code is in `starter/timemachine/`.

**Rules**

1. **One gate.** The engine gets data only through `as_of(date)`. What happened next is a separate answer key that the deciding code can't import.
2. **Practice years and sealed years.** Tune only on practice years. Write the exact recipe in `exams.log`, and only then open a sealed period. Each recipe gets one look. Always show how many recipes were tried next to a result, because the best of many tries is usually luck.
3. **1,000 random pickers.** Compare every run with random pickers that use the same stock list, sizes, holding times and costs. Beating the S&P 500 fund isn't enough.
4. **Count the dead.** Print the share of the real S&P 500 that has prices on each date next to every result. Don't trust a clue about size, trading volume, low prices or bouncing back from a low unless the data includes companies that failed.
5. **Clean first.** Remove broken price series by fixed rules before computing any result. In the free history, 27 series had fake jumps of thousands of percent in a day or belonged to the wrong company.
6. **Too good means broken.** Treat an average score above 0.08 over many years, or a lead of more than 15% a year, as a leak until you've proved it isn't. A test version that peeked turned $20,000 into trillions.

**What it has already shown** (`run.py all`, `cleandata.py`, `rider.py` and `modes.py` in `starter/timemachine/` repeat the main ones):

| Test | Result |
|---|---|
| Blind run, January 2001 to November 2020, from $20,000 | The AI made $113,045, the S&P 500 fund $80,267, and a typical random picker $115,765. The AI beat 44% of random pickers |
| Trained with a "smaller, less-traded companies" clue | Score of 0.042 on the practice years, then −0.003 on the sealed years, 2013 to 2020 |
| Trained without that clue | 0.017 on the sealed years, too small to rule out luck |
| Simple votes with no training | 0.019 on the same sealed years |
| Second exam, 2021 to May 2023, on Nasdaq stocks never used before | Simple votes 0.10, trained 0.02 |
| 10,000 versions tuned on 2001 to 2012 | The best made $427,934 against the fund's $28,425. On 2013 to 2020 that same version made $36,796 against $56,477, worse than 89% of random pickers |
| 216 versions that switch between funds | 75% beat the fund on 2001 to 2012. None did on 2013 to 2020 |
| Company clues, 1963 to 2012, dead companies included (`cleandata.py`) | Quality, value, 12-month winners and share buybacks each beat the market by 2.6% to 5.3% a year. A mix of the strongest turned $20,000 into $15.7 million, against $2.0 million |
| The same mix, 2013 to 2023 | $84,603 against the market's $81,384. Nearly a tie |
| **Riding winners, 1945 to September 2026.** Big groups of stocks, dead companies included, recipe picked again every January from the past only | Ahead of the market by 4.6 points a year, which adds up to 28 times its money. Beat all 5,000 random pickers |
| The same, 2013 to September 2026 | $160,942 against the market's $133,839 and $110,121 for a typical random picker. Beat 95% of them |
| The same, from its worst starting point, July 2008 | $154,081 against $168,634. Still behind after 18 years |
| **The whole machine with real stocks,** price clues only, 2013 to November 2020 | $63,451 against the fund's $52,808 and $45,508 for a typical random picker |
| The same, February 2001 to November 2020 | $121,412 against $70,188. A typical random picker made $153,944, because dead companies are missing |
| **Sealed exam with real stocks, January 2021 to November 2026.** Recipes written down before opening it, 4 start days | The Rider: $46,397 to $55,499 against about $43,000 for the fund, ahead on all 4 start days. The whole long-term machine: $46,294 to $49,388, also ahead on all 4 |
| The 5 short-term stocks checked every week | Failed the same exam. Ahead of the fund on 1 of 4 start days |
| **Short-term mode** (the same 5 stocks, checked monthly), money compared with the fund's | 1.40 times in 2001 to 2012, 1.87 in 2013 to 2020, 1.47 in 2021 to 2026. In the last two it beat 94% to 100% of random pickers. In the first it beat 6% to 24%, because dead companies are missing |
| Short-term mode over 3 months | Up 4.5% on average against the fund's 2.5%. Ahead of the fund 51% of the time. Lost money 34% of the time. 1 time in 20 it lost 15% or more |
| Short-term mode without its 2 best stocks | 1.17 times the fund's money in 2013 to 2020, and 0.99 in 2021 to 2026 |
| Short-term mode with a stop-loss at 10% | 1.40 times in 2013 to 2020, and 1.05 in 2021 to 2026 |
| 2,000 fast-trading versions on 100 years of daily prices, dead companies included | Since 2013, 97% of the ones that held for a day lost to the market. For a week it was 84%, for two weeks 73%, and for a month 61% |
| Buying last week's dips | The clue is real, but smaller than the cost of trading it |
| Winners in other countries, 2013 to October 2025 | Ahead by 3.2 points a year in Europe and 1.0 in Asia outside Japan. Behind by 1.4 in Japan |

**What to take from it**

- The AI beat the fund in the first test, but so did 99% of the random pickers. Companies that failed, like Lehman and Enron, are missing from the data, so everyone looks good. That's why rule 3 exists.
- **Riding winners has the best evidence.** It beat the market in all three eras tested. Since 2013 the lead is about 1.6 points a year, small enough to be luck, and it was ahead in only 55% of one-year stretches.
- **Short-term mode made almost double the fund's average gain, but no single round is safe from luck.** Over 3 months it's about a coin flip. The wins were just bigger than the losses, and most of the lead came from 2 or 3 giant winners in each period.
- **2021 to 2026 isn't a clean exam for short-term mode.** It was switched to monthly after the weekly version failed there. Its first clean exam is live.
- **Slower beat faster** on 100 years of daily prices and again in the sealed exam.
- **Keep trading cheap.** If each trade costs 0.25% and not 0.10%, the lead since 2013 is gone.
- The analysts' price clues alone picked no better than chance. Company clues had a real edge for 50 years, but it has shrunk a lot since they became well known. Buybacks and 12-month winners held up best.
- If a version wins by a lot on past years, look for the mistake first. Trying 337 versions on pure luck gives one that beats the market by 11 points a year since 2013 about 1 time in 3.
- More training didn't mean more accurate. It learned which companies survived, which nobody could have known at the time.

---

## 14. Training on the past

I want all the past data we can get inside this machine. Keep this order, because once the AI has trained on a period, that period can never be a fair test again.

1. **Load the history.**
   - Prices from 1999 to November 2020 come from `starter/timemachine/getdata.py`.
   - Filings from 2009 on come from the SEC's bulk files, with their real filing dates.
   - Prices for the last 2 years come from Massive.
   - `getdata.py` also downloads January 2018 to December 2026 for about 500 current S&P 500 companies, which fills the gap in between. Count each company only from the day it joined the index, which `members_2026.csv` lists.
2. **Blind test first.** Run every analyst that has history through section 13: Trend, Stability, Candles, Growth, Quality, Value, Owners and Ripple. Practice on 2010 to 2016 and seal 2017 to November 2020. Use 2021 to 2026 as a second exam for the company clues, which haven't been tested on it. How these clues did as groups is already known (section 13), so this mostly checks that the code works.
3. **Then train on all of it.**
   - Votes: use the formula in section 12, with past data at half weight.
   - Give early years less weight, `(share of companies with prices − 0.6) / 0.4`, because more dead companies are missing from them.
   - Measure the normal odds and the IC swings from real data.
   - Refit the challenger on everything.
4. **Save it** as `starter_brain.json`, with the exam results and the number of recipes tried stored next to it.
5. **Keep learning** from live practice results, as section 12 describes. Those count in full, because nobody could have peeked at them.

`starter/starter_brain.json` already holds the first round: starting votes from 63 years of clean data, the recipes for the Rider and short-term mode, the odds for every length of time, real normal odds, and a price brain trained on 393,871 weekly snapshots of S&P 500 companies. The price brain starts as the shadow challenger and not in charge, because it scored lower than the simple votes on years neither had seen.

---

## 15. The app (one HTML file)

`app/template.html` becomes the finished file, with the newest data stored inside it. That's what makes it work offline: double-click it and everything is there. Keep it under 3 MB with no outside requests.

**Two versions of the same file**
- `out/carbon-copy.html` is for this computer and opens with a double-click.
- `out/index.html` is for online. `carbon publish` puts it on GitHub Pages in its own repo, so that I can open it on my phone. Its data is locked with a passphrase (AES-256-GCM, with the key from PBKDF2-SHA-256 and at least 600,000 rounds, using the browser's WebCrypto). It can remember the unlocked key on my own device. The lock isn't optional: the free price license only covers data that I alone look at. Add `noindex`.

When online, check for a newer published version and offer to load it. When offline, show how old the data is.

### Choosing short term or long term
- One switch at the top of every screen: **Short term** and **Long term**. It changes the tickets, scoreboard, holdings and odds that I see.
- The first time I open the app, it asks which one I want, with the two odds cards side by side. Don't pick for me and don't push either one.
- **The odds card** uses `odds_by_time` in `starter_brain.json`. For the mode and length of time I choose, show: the chance of beating the S&P 500 fund, the chance of losing money, the average gain next to the fund's, and what 1 time in 20 looks like. Show it in dollars of my budget too. When the chance of beating the fund is between 45% and 55%, say "about a coin flip". Label it "past-data test", and say that real results can be lower or negative.
- **Short-term rounds.** When I start one, ask how long: 1, 3, 6 or 12 months, or no end date. Give me buy tickets for the AI's 5 current stocks. On the last Saturday before the end date, make sell tickets for everything I copied in that round, and no new buys. Then show how the round went: me, the AI and the fund. A round only changes my tickets. The AI's practice account keeps going. Short-term tickets leave out "How sure", because every slot is the same size.
- Switching never sells anything. If I still hold stocks I copied from the other mode, their sell tickets keep coming, marked with that mode, and new tickets are sized from the part of my budget that isn't in use.

### Screens
1. **Tickets** (home). New trades to copy, sells first. Each says whether the Rider or the analysts made it. Below them, past tickets marked copied, skipped or expired.
2. **Scoreboard.** The AI, me and the S&P 500 on one chart, the biggest drop for each, the side scores, and current holdings with reasons.
3. **Ideas.** The top 30, plus a search box for any stock it scores. Each shows the ratio for all three periods, how each analyst voted, the skeptic's notes, and when each fact was public. I can pin stocks I already own.
4. **Booms.** Each theme's stage, the evidence, its companies, and suggested new themes.
5. **Report card.** Chance of real skill (it starts at 75%, labeled "starting guess"), days graded, whether stocks given a 30% buy chance really won about 30% of the time, votes over time, the past-data exams with how many recipes were tried, the mistakes list, and source health.
6. **Settings.** My budget, my mode, how long my round lasts, theme, backup and restore, and what the AI is not allowed to do.

### Copying a trade
- My amount is `my budget × the trade's share of the AI's account`. A $1,167 practice trade in a $20,000 account is $5.83 of my $100.
- **"I copied it"** asks for the price I got, filled in with the ticket's price. **"Skip"** asks for nothing. Both can be undone.
- For a sell, show the share of my own holding to sell, not the AI's dollars. If I never copied the buy, the ticket says there's nothing to do.
- Sell tickets stay at the top until I mark them.
- Below the tickets, show the part of my budget that isn't in picks, and say that it can stay in cash or an S&P 500 fund.
- During the first 63 trading days, every ticket says "Practice period, day 12 of 63. The AI hasn't been graded yet."
- My marks live in this browser only. Remind me once a month to save a backup file. Safari can erase a site's saved data after 7 days without a visit, so on iPhone ask me to add the app to the Home Screen.

### States to build
First run with no data. Choosing a mode. A round that just ended. Loading history, with progress. No trades this week. Data more than 3 trading days old (no new tickets, with the reason). A source that is down. A brake that is on. Wrong passphrase. Demo mode.

---

## 16. The design

**The idea: carbon-copy order pads.** Trading desks used to write orders on three-part paper forms: a white original, a yellow copy and a pink slip. Here, white is the AI's trade, yellow is my copy, and pink is one I skipped. Paper color always means status and is never decoration.

**The one memorable moment:** when I tap "I copied it", a yellow sheet slides out from under the white ticket with my smaller amount already written on it. Everything around the tickets stays quiet.

**The two modes are two order pads on the desk.** Tapping one brings it to the front. They use the same paper, because paper color only means status.

**Colors**

| Name | Light | Dark |
|---|---|---|
| Desk (page background) | `#DCE3E8` | `#121735` |
| Panel | `#FDFEFF` | `#1C2350` |
| White ticket | `#FDFEFF` | `#DDE2EE` |
| Yellow copy | `#FBEA8C` | `#E8D675` |
| Pink slip | `#F6D3DA` | `#DDB7C0` |
| Carbon ink (text and buttons on paper) | `#27306B` | `#27306B` |
| Text on the desk | `#27306B` | `#E6EAF6` |
| Quiet text | `#4C5780` | `#A9B3D6` |
| Up, on paper | `#12694A` | `#0F5A3F` |
| Down, on paper | `#A32A24` | `#8E211C` |
| Up and down on dark panels | | `#6FD3AC`, `#FF9C93` |
| My line on charts | `#7A5C00` | `#E8D675` |

In dark mode the tickets stay paper-colored on a dark desk.

**Type:** Archivo, the variable version with the width axis, cut down to the characters used and stored inside the file. Slightly narrow for ticket fields, normal width for reading, wide and bold only for the dollar amount. Use tabular numbers. The smallest text is 13px.

**A ticket**
```
+------------------------------------------------+
|  Buy EXMP                  Copy by Monday 4 PM |
|  Example Robotics                              |
|                                                |
|  $5.83 of your $100                            |
|  The AI put in $1,167 of its $20,000           |
|  Skip it if the price is above $43.10          |
|                                                |
|  How sure   ######----   6 out of 10           |
|  Buy 30   Hold 40   Sell 30                    |
|  Normal is 29, 40, 31                          |
|                                                |
|  Why    Profit beat by more than usual. Sales  |
|         are speeding up. Three insiders bought |
|  Worry  Reports earnings in 3 weeks            |
|                                                |
|  [ I copied it ]    [ Skip ]    See the facts  |
+------------------------------------------------+
```
Ticket corners are square, with a fine perforated line above the buttons. The reasons come from the real signal values through text templates, never from a language model.

**Layout:** phone first, one column, tickets at full width, five tabs at the bottom with settings behind a gear. On a computer, tickets sit on the left and the scoreboard on the right. Left-align text and right-align numbers.

**Motion:** only when I do something, 200 to 300 ms, and none when the device asks for reduced motion.

**Words:** short and plain. A button and its result use the same words: "Skip", then "Skipped". For an empty week: "No trades this week. Nothing looked strong enough, so the AI's money stays in the S&P 500 fund." For old data: "Prices are 4 days old. The computer that runs Carbon Copy hasn't been on since Friday."

**Charts:** three lines at most, labeled at their ends. The AI's is solid, mine is dotted and the S&P 500's is dashed, so they don't depend on color.

**Leave out:** gradients, glowing green, rows of identical rounded cards with soft shadows, all-caps labels, dots between bits of text, arrows on buttons, confetti, rockets, and any wording that hypes a trade.

**Everyone can use it:** contrast of at least 4.5 to 1, 44px touch targets, visible keyboard focus, labels for screen readers, a data table behind every chart, and plus or minus signs along with red and green.

---

## 17. Tests that must pass

### Exact answers

**Odds** (normal odds 30.85 / 38.29 / 30.85)

| signal | buy | hold | sell |
|---|---|---|---|
| 0 | 30.85% | 38.29% | 30.85% |
| 0.06 | 33.00% | 38.23% | 28.77% |
| 0.12 | 35.20% | 38.04% | 26.76% |

With the real 63-day normal odds (28.5 / 40.3 / 31.2), a signal of 0.035 gives 29.7 / 40.3 / 30.0.

**Size** ($20,000 account, $100 budget)

| trust | score | vol | size | how sure | my copy |
|---|---|---|---|---|---|
| 0.02 | 3.0 | 0.30 | $2,000 | 10 | $10.00 |
| 0.02 | 2.0 | 0.30 | $1,333 | 7 | $6.67 |
| 0.02 | 1.75 | 0.30 | $1,167 | 6 | $5.83 |
| 0.02 | 3.0 | 0.60 | $1,000 | 5 | $5.00 |
| 0.03 | 2.5 | 0.45 | $1,667 | 8 | $8.33 |
| −0.01 | 3.0 | 0.30 | $0 | 0 | $0.00 |

**Trust** (63-day horizon)

| average IC | graded days | trust | chance of real skill |
|---|---|---|---|
| none yet | 0 | 0.0200 | 75% |
| 0.05 | 252 | 0.0279 | 86% |
| 0.00 | 252 | 0.0147 | 72% |
| −0.05 | 252 | 0.0015 | 52% |
| 0.05 | 756 | 0.0356 | 96% |

**Picking, when the money runs out** (analysts alone, `max_active` 0.80, `max_holdings` 12, trust 0.03, no theme or sector limits). Inputs are score / vol: A 3.2/.30, B 2.6/.25, C 2.2/.45, D 1.9/.60, E 1.7/.30, H 2.9/.18, I 2.5/.20, J 2.4/.22, K 2.3/.24, L 2.1/.20, M 2.0/.21, and held F 0.4/.30 at 6% and held G 0.1/.30 at 5%.
Expected: A, H, B, I, J, K and L get $2,000 each, C gets $1,467, M gets the last $533, D and E get nothing, and F and G are sold.

### The skill test (`carbon skilltest`)
This proves that the AI can't fool itself. Build fake markets where the true skill is known, feed a planted score into the real sizing, picking, cost and trust code, and check the results. For this test, turn off the Rider, the skeptic, the brakes, and the theme and sector limits, and set `max_active` to 0.80 and `max_holdings` to 12.

- 800 stocks and 756 trading days per run, yearly wiggle around 32% (from 18% to 80%), fat-tailed daily noise, and six hidden style factors, so that the 63-day IC swings by about 0.12 between separate windows, close to what real prices showed. Scores fade with a half-life of about 60 days, and decisions come every 5 trading days.
- Check that the average measured IC equals the planted skill before trusting a run.
- Use at least 200 runs per level. Put the main loop in numba or C so it finishes in minutes.

Reference results from 600 runs per level:

| Planted skill (IC) | Ahead of the S&P 500 after 1 year | After 3 years | Average lead after 3 years | Final trust |
|---|---|---|---|---|
| 0.00 (none) | 45% of runs | 39% | −2% | 0.010 |
| 0.02 (a little) | 51% | 50% | +6% | 0.019 |
| 0.04 (strong) | 63% | 70% | +17% | 0.029 |
| 0.06 (exceptional) | 71% | 82% | +27% | 0.037 |

It passes if:
- with no skill, the average 3-year lead is between −7% and +3%, and final trust is under 0.014
- with 0.04 skill, it's ahead after 3 years in at least 60% of runs, and final trust is over 0.024
- the biggest trades reach at least 9.5% of the account

If the no-skill AI looks good, something is peeking at the future. Stop and find it.

### Everything else
- **Time machine:** the starter code gives the numbers in section 13, and the finished engine passes the same checks.
- **Modes:** the engine's short-term picks match `modes.py` on 12 different month ends. Switching modes 100 times changes no ledger, account or sell ticket. A round that ends gives a sell ticket for every stock I copied in it and nothing else.
- **Rider:** on the starter data, it picks the same 10 stocks as `rider.py` on 12 different month ends, and it waits in the fund after a 24-month market fall.
- **No peeking:** scramble all data after a date, and every decision up to that date stays exactly the same.
- **Run twice, catch up:** the same day twice changes nothing. Five missed days processed together match five separate daily runs.
- **Splits, buyouts, delistings:** the account value is right through each one.
- **Limits:** thousands of random inputs never break a cap, go negative, or use more than 100% of the account.
- **Ledger:** changing one old byte is detected.
- **Spending:** X stops exactly at its cap, and nothing is spent at 0.
- **Secrets:** no key, passphrase, name or real trade is ever in git or in either HTML file. The online file shows nothing without the passphrase.
- **News reader:** at least 40 hand-labeled headlines, including the quantum case.
- **App:** screenshots at 390×844 and 1280×800 in light and dark, for every state in section 15. Look at each one. No cut-off text, no sideways scrolling, and it works with only a keyboard.

---

## 18. Build order

| Phase | Build | Done when |
|---|---|---|
| 0 | `carbon setup`. Tell me exactly where to click for each free key, and have me put them in `.env` myself. Make one real call to each source. Run the starter time machine | A table shows each source's status, limits and what's missing. The time machine's numbers match section 13 |
| 1 | Storage, calendar, prices, splits, dividends, company financials | Five well-known companies match their real filings, with correct public dates |
| 2 | The Rider and short-term mode. Then Trend, Growth, Quality, Value, Owners and Stability, with scores, odds, sizes and picks | The Rider, exact-answer and no-peeking tests pass |
| 3 | The skill test. Then the time machine on Trend, Stability, Growth, Quality, Value and Owners, with practice and sealed years | The skill test passes. Show me every exam result, good or bad |
| 4 | Practice account, brakes, ledger, skeptic | The account tests pass. Demo mode runs a full year |
| 5 | The app with the mode switch, rounds, all screens and states, in the section 16 design | You've looked at every screenshot and fixed what was off |
| 6 | News reader, Ripple, Crowd, Candles, and X behind its cap | The headline tests pass and the spending test passes |
| 7 | Boom radar | Every starting theme has a stage, with its evidence |
| 8 | Learning, challenger, mistake tags, monthly report. Then the final training on all past data | A simulated year of learning matches the trust formula. The new `starter_brain.json` lists its exam results |
| 9 | Schedule, catch-up, desktop notification, locked online page | A real morning run works by itself, and the page opens on a phone |
| 10 | Review: have a subagent compare the code with `SPEC.md` and report gaps that affect correctness, skipping style | Every gap is fixed or listed for me |

If a phase can't be finished because a source is down or a key is missing, build it against saved sample responses, say so in `PROGRESS.md`, and move on.

---

## 19. When you're done

Give me a short summary in plain words:

1. How to open it, and how to turn it on and off.
2. The skill-test and time-machine results, including anything bad.
3. Which sources work, which don't, and what that means.
4. What I do each weekend, in five steps or fewer.
5. The three weakest parts of the build.

Remind me that it's a learning project and not financial advice, that the practice account proves nothing in its first months, and that I should only copy trades with money I can afford to lose.

Start with phase 0.

---

## 20. Corrections found while building

These replace what the sections above say.

- **Old prices and the $5.50 floor (sections 4 and 13).** The "raw" old prices in the starter data were already changed for later stock splits. A price floor on them would peek at the future: a company that split later looks cheap before. So the floor is off in past-data tests and stays on for live prices.
- **Short-term mode's worst fall (section 13).** The starter kit's own log shows 61%, against 53% for long term and 55% for the fund. With the right list of S&P 500 companies (last point) it's 56%, 54% and 55%. The odds card shows it.
- **Share counts (section 10).** The count on a filing's cover can be typed 1,000 times too big, or cover only one kind of share. It now has to agree with the average share count, or with profit divided by profit per share. If nothing agrees, it's missing.
- **SEC numbers.** A company that reorganizes can get a new one (BlackRock in 2024, Exxon Mobil in 2026). Its older filings are carried over.
- **The SEC and a contact address.** Company data at data.sec.gov answers a plain program name. The ticker list, full-text search and insider files on www.sec.gov refuse one without an email address, so `CONTACT_EMAIL` is needed for those.
- **`tokenizers` 1.0 (December 2026)** dropped functions that FinBERT's reader uses, so the version is held below 1.
- **A new shadow brain each quarter (section 12).** A shadow brain needs 126 new graded days to win, and a day takes 63 trading days to grade. Replacing it every quarter would mean that none could ever win. So a new one is trained at the start of a quarter only after the last one's trial is over.
- **SEC filing times.** The SEC's data service gives acceptance times in UTC, so 4:30 PM in New York shows as 21:30 in winter. They are turned into New York time.
- **Share offerings (section 10).** Banks file note sales every day on the same forms as share sales, and an S-3 only registers shares for some later sale. Only a filing that really sells shares counts.
- **Radar counts (section 9).** Bluesky stops counting at 10,000, so posts are counted on 3 days out of every 30. Government contracts are measured in millions of dollars. Share offerings and insider sales are counts over 6 months, compared between themes.
- **Running without your own computer (asked for after the build).** GitHub Actions does the morning run in a private repository, and Vercel shows the locked page. There, the keys are GitHub secrets that you fill in yourself, in place of `.env`.
- **The name.** The app is called StockPrediction now. The command is still `carbon`, and "I copied it" stays, because that's what you do with a ticket.
- **The look (section 16, redesigned on request).** The desk is now green linoleum (`#3B5C50`, dark `#16231E`) and everything on it is paper that does its own job. Tickets are ruled three-part order forms with the yellow and pink sheets waiting under them. My copy is filled in by hand. The scoreboard is a chart-recorder strip, Ideas is a ledger page, and the booms sit on a hill from quiet to fading. In the dark, the big sheets are carbon paper. White, yellow and pink still mean only the AI's trade, copied and skipped. The two buttons have the colour of the sheet they produce.
- **Motion (section 16, asked for).** Paper also moves when a screen opens: tickets are dealt, the pen draws the chart, ink lines grow. Nothing loops, nothing lasts longer than 1.5 seconds, nothing blocks a tap, and none of it runs when the device asks for less motion.
- **Beating the market by a lot (asked for).** 3,512 more recipes were tried under a rule written down first. None passed, so the engine is unchanged. `PROGRESS.md` has the numbers.
- **Trading while the market is open (asked for).** Every hour the AI looks at the open market with Finnhub's free quotes. What is due that day is sold and bought at the price of that minute (plus the same 0.10%), sales first, at the first visit from 10:45 AM on. A buy never pays more than the skip price: then it waits for the next visit. What the last visit can't buy isn't bought, and what it can't sell waits for the next day. The fund changes hands at that same minute. Every trade is written into the ledger at once. A price that doesn't fit the day's real range is refused the next morning. The day's average price of section 13 only counts if no visit worked that day. The visits never choose stocks.
- **Selling at any hour (asked for).** The emergency rule of section 12 (25% behind the market since the buy, the analysts' stocks only) used to be checked overnight. Now every visit checks it, and sells at the price of that minute. No other rule for selling in the middle of the day passed its test.
- **The hourly graph (asked for, and it has to be exact).** Every visit adds a point: what both accounts are worth at that minute, with every trade at its real price, the day's splits and dividends, and each stock at its last price. The official code works it out, on a copy. One visit after the close (4:46 PM) ends the day. All hours are kept, with the sales and buys marked on the line and listed in words. The next morning the official closing prices are compared with the last point, and the page shows the difference. `tests/test_daytime.py` runs three weeks through the real engine and wants every closing point to match to the cent. No decision, grade or score uses the graph. A page that stays open takes in new points by itself. December 23, 2026 is only a rough guess, because its buys still followed the old rule.
- **Does the hour matter?** `engine/lab_times.py` (buying) and `engine/lab_sells.py` (selling) test that on 2 years of prices. Both plans were committed before the first result. `PROGRESS.md` has the answers. The Report screen measures the AI's real hours against the day's average.
- **What it did last (asked for).** The Report screen counts what the newest run really used: stocks scored, financial reports, filings, insider trades, news and posts.
- **Who starts the mornings.** GitHub's own timer can be hours late or skip a day on a new repository, so something outside GitHub can press the same button. A second start on the same day finds nothing to do.
- **Phones (asked for).** The online page has to work on any phone from 2021 on. Older browsers that can't unzip or open a dialog get a plain version of both. If a phone's storage never answers, the page goes on without it. The passphrase can be shown while typing, a space at its end doesn't matter, and a message always says whether the passphrase or the browser is the problem. `tests/app_check.mjs` opens the locked page as nine kinds of phone and browser trouble.
- **No untested page online.** From the evening of December 23 to noon on December 24, 2026 the online page crashed for everyone after unlocking: the hourly points lost their clock time on the way to the page, and the browser tests used made-up points that had it. Now `engine/tour.py` opens the real page in Chrome before every upload and goes through every screen of both accounts. If anything breaks, the page from before stays online and the run fails. The three-week test does the same with the engine's own numbers. One broken panel also no longer takes the rest of the page down.
- **Short term only picks S&P 500 companies (asked for: keep improving it).** Section 7 lets it pick from every eligible stock. In a test with a rule written down first, S&P 500 companies did better, but that test used a wrong list of old members (last point). With the right one it fails. It stays that way from January 2027's list on for one reason only: the deepest falls were smaller in 3 of 4 periods (`engine/lab_fresh.py`). No test speaks for more money. The weekly file with the list also has Baidu and Shopify in it, which aren't in the index, so `not_sp500` in `config.toml` takes them out. The Rider keeps the long list. Both rules lost to a random picker on Hong Kong stocks, so neither may get a bigger part of the money.
- **Backup copies (asked for).** The memory is kept for the newest 7 saves, 5 weeks and 12 months. Each version of the code that showed the page without a problem gets a permanent tag, `works-` and the date.
- **A reused ticker starts over.** When a ticker comes back after 5 trading days of silence, or at 8 times its last price without a split, it belongs to another company, so older prices don't count for it. The backup file fills in the new owner's older prices if it has them.
- **The first page starts with what to buy (asked for twice, the second time shorter).** Under the switch between short and long term it has three parts, for the version that the switch shows. First the list of stocks to buy, in dollars that add up to the owner's money, with marks for what is new and with what to sell. Then the graph of the AI's money since the first dollar, next to the S&P 500 fund, with the gap for every $100, the stocks that explain most of it, and the day until which the stock market is closed. Then what each of its stocks is worth now, and all of them together. The special offers, the famous companies, both versions next to each other with the stocks that explain the lead or the gap, and how good it is stand below that, and the tickets below them. The page, the tickets and the email use the same functions, so they can't disagree (`tests/app_check.mjs`).
- **Famous companies that are about to open (asked for).** A sixth screen follows OpenAI and others on their way to the stock market: secret papers, public papers, a date, the first day. `ipos.toml` says whom to watch. What a person read in the news stands there with its day and link, and the rest is looked up every morning (`engine/ipos.py`). Nothing that decides, grades or scores reads it, and it can never stop a run. The AI itself can only pick a new company after a year of its own prices.
- **Calmer stocks only: tried and left out.** The eighth round tested whether both rules do better without the wildest half of their list (`engine/lab_calm.py`). They fell less and earned less, and failed the rule that was written down first.
- **The SEC's text search moved.** It answers at `efts.sec.gov/LATEST/search-index` now. Phrases suggested as new themes must be words, not codes from inside the filings.
- **Two sources are off because of their own terms (rule 7).** Section 5 lists FINRA and FRED. But [finra.org's terms](https://www.finra.org/terms-of-use) (point m) forbid using the site together with programs that predict trades, and [FRED's legal page](https://fred.stlouisfed.org/legal/) forbids using its data to develop software or AI. Both stay off (`finra_on` and `fred_on` in `config.toml`), and the short-sale counts that were already saved aren't used. Owners has 4 clues instead of 5, and the economy reader 3 warnings instead of 4: the VIX comes from the backup file.
- **Two new clues in Owners (section 6).** How many of 28 famous investors have a stock among their 10 biggest (form 13F, public about 45 days after each quarter, too old after 200 days), and how many members of Congress reported buying it in the last 90 days. Each counts once. They passed a rule that was written down first (`engine/lab_people.py`). Copying either of them outright didn't pass, so the AI doesn't. Both come from ZipLime's open copies of the official filings on Hugging Face (Apache-2.0 and CC0), read once each morning. If Congress's list has nothing new for 14 days, or every investor's report is too old, the clue counts as missing.
- **Which numbers count (section 5).** Numbers from proxy statements never count. A number that is missing from the newest report, and from the one before, is no longer today's number. A quarter with the same number as the whole year is worked out from the year. A company can't have bought back more than 30% of itself in a year, and an odd "split" like 1.276 is a spin-off. Reports that the SEC's list of numbers leaves out are read one by one. Once a week the prices are compared with the backup file: where the backup did 3% better on a day and the gap stays, a spin-off or special dividend had been forgotten, and an account that held the stock gets its value like a late dividend. A 13D counts for the company it is about, not for the one that filed it. The profit of all owners is compared with the money of all owners, and a company whose own money is less than 2% of everything it has gets no return on it. A quarter whose profit is more than 3 times as large as the biggest of the 8 before it is mostly a one-time gain, like the sale of a building. Until it's a year old, the company's profit of a year counts as missing (`engine/lab_once.py`). An insider who also bought a quarter earlier follows a plan, so that purchase doesn't count.
- **How good is it? (asked for).** The first screen counts how often the AI is right: the stocks it owns and sold, and its 30 best ideas of each morning, checked after 1 month, 3 months and a year (`tests/test_right.py`). What old prices say stands below that under its own heading, labelled past-data test, with the number of recipes tried. The fund's side of every count includes its dividends, like the stock's side.
- **Buy a new stock on its first day, or wait?** A past-data test with a rule written down first (`engine/lab_new.py`): of 94 big openings since January 2025, 69 were cheaper 3 months later, measured against the fund. The IPO screen shows it. It changes nothing that the AI does.
- **5 to 10% a year ahead with little to no luck (asked for).** Four more rounds looked for that: special offers for owners of fewer than 100 shares, hundreds of small bets around known days, closed-end funds that fell behind, and stocks thrown out of the S&P 500 (`engine/lab_offers.py`, `lab_dates.py`, `lab_funds.py`, `lab_dumped.py`). Every plan and pass rule was committed first. None of the four passed, so the engine is unchanged. But the special offers had a real lead and failed only because there are few of them, so two more rounds followed them, and both passed (the two points below). `PROGRESS.md` and the Report screen have the numbers.
- **Prices of companies that failed.** The free price files leave most of them out. `engine/lab_reports.py` reads the official reports of Vanguard's index funds in place of them, from 1994 on: every stock with its number of shares and its value, so value divided by shares is the price. Tests that use them say so.
- **The fair exam of the main idea.** The older tests of riding winners miss many companies that failed. `engine/lab_fair.py` tests it once more with all 1,326 companies that were in the S&P 500 from 1994 to 2026, under a rule written down first. It failed: 10.3% a year with the 5 biggest winners and 11.6% with the 20 biggest, the fund 9.3%, ahead in 13 and 16 of 28 years. So the first screen says that the main idea isn't proven, next to the older and better-looking numbers. The program goes on, because the live record is the real exam. Short term's whole rule, with the hottest industries too, got the same exam (`engine/lab_short.py`): 9.2% a year, the fund 9.3%, ahead in 13 of 28 years. It failed as well, and the first screen and the odds card show it.
- **Swaps for owners of fewer than 100 shares: the first test that passed.** About once a year a big company gives shares of a daughter company for its own, with 7 to 11% on top, and small owners go first. 23 of the 26 since 2007 that were worth it did better than the fund, by 10.4% on average, under a rule that was written down first (`engine/lab_swaps.py`). There are few of them, and it got weaker: 8 of 11 since 2017. So the program has a lookout for the next one (`engine/special.py`): every morning it goes through the SEC's new papers, and the first screen says in plain words when to buy, what to tell the broker and when to sell. A seventh screen has the steps, the tests and the risks. Nothing that decides, grades or trades reads any of it, the practice accounts stay out of it, and how much money goes into one is the owner's choice.
- **Offers that pay money: the second test that passed.** Several times a year a company buys back some of its own stock at a fixed price, and small owners go first there too. The rule from the eleventh round was tried on 95 old offers that no price file knew, with closing prices from the SEC's lists of undelivered shares (`engine/lab_lost.py`). 51 were worth buying, and 80% of them did better than the fund, by 4.9% on average. So the app says in plain words what to do with these too: the day to buy, the highest price to pay, what to tell the broker, when to sell on the market instead, and when the money comes. Together with the swaps, an account of $5,000 with at most half of its money in one offer would have been 13.5% a year ahead since 2001 and 8.0% in the last 10 years, but only 3.6% since 2023, and all of that only if the broker takes nothing for it. That puts far more into one stock than the 10% of section 1, so the AI doesn't do it, and the owner decides.
- **A better guess of the final price: the third test that passed.** If a company names a price range, it often pays close to the top, because hardly anybody asks for less than the market pays. So the highest price at which such an offer is still worth buying now comes from the middle between what the stock costs and the top of the range, and not from the middle of the range (`engine/lab_guess.py`). The offers that only this guess buys were 2.2% better than the fund from 2004 to 2022, and 78% of them were ahead.
- **The same promise in other words.** Some papers never say "odd lot". They call it "small lots", or only say that everything is taken from owners with not more than 99 shares. The lookout had missed 16 real offers since 2001 for that reason, and it reads them now. 5 of them could be tried with the same rule: 4 were ahead of the fund, and all 5 together by 5.7% on average (`engine/lab_missed.py`). They count in all numbers.
- **Offers of Canadian companies are left out.** When such a company buys back its shares, Canada keeps 15% of nearly all of the money of owners in the U.S. The older tests had missed that. All numbers are corrected (`engine/lab_tax.py`), and the lookout and the third practice account leave out every offer whose paper says that another country keeps a part of the price.
- **More out of such offers: three tries, all failed.** Buying on the first good day ties the money up twice as long and helps no account (`engine/lab_first.py`), and shares that don't go first bring less than half as much (`engine/lab_more.py`). Funds that buy back a part of their shares for almost their full value, but don't let small owners go first, bring less than 1% each (`engine/lab_part.py`). So it stays at 5 trading days before the end and 99 shares.
- **What the broker takes for each offer.** The older tests left it out. Some brokers take nothing, others $38 or $100, and 99 shares bring only $53 more than the fund in the middle case. With $38 for each offer, the $5,000 account from above would have been 6.0% a year ahead since 2001 and 2.3% in the last 10 years, and one of $1,000 far behind (`engine/lab_fee.py`). So the app says next to every offer what it should bring in dollars, asks for the broker's fee, and shows the table with a fee too. A rule that leaves out the offers that don't pay for the fee helped small accounts a lot but cost big ones a little. It failed, so nothing leaves an offer out because of a fee.
- **Funds that people sell for the tax in December.** Closed-end funds that lost the most in a year were 3.6% ahead of the S&P 500 fund on average from the last days of December to the end of January, but behind it in 8 of 24 years, and the rule allowed 6. With funds that move like the S&P 500 only 0.5% was left (`engine/lab_yearend.py`, `lab_alike.py`, one try each, both failed). So the program doesn't use it. The lists for the turn of the year 2026/27 were written down before it began, and are checked in February.
- **Stock splits bring nothing any more.** Companies that split their shares did a little better in the days around it until about 2004, and not since. In the year after, they aren't clearly better than the fund or than similar companies without a split (`engine/lab_splits.py`, two tries, both failed).
- **Swaps that are only announced.** The lookout sees a swap when its papers come out. Some are known months before, like Eaton's for early 2027, so `offers.toml` holds them, written by hand with source, link and day. The seventh screen shows them with "Don't buy anything for it yet", until the real papers are there.
- **An email in place of the desktop message (phase 9).** The program runs on GitHub's computers now, where nobody would see a desktop message. So when there's something to do, it can open a note in its own private repository, and GitHub emails that to the owner. The first page writes the words itself, every thing comes once, and the owner's budget and marks are never in it (`engine/letter.py`). It costs nothing. The owner switched it on on December 25, 2026 (`[letter]` in `config.toml`).
- **The page when the AI stops itself (section 7).** That state had no day for its prices, and the first page broke. It says now what happened, and a test opens the page that the engine really builds on such a morning (`tests/test_run.py`).
- **A third practice account that does only special offers.** `engine/offers.py` follows the steps that the app shows, with $5,000 of its own. Each morning it writes its orders into the permanent record, with the highest price of the tested rule, and it gets the day's average price. What isn't in an offer waits in the fund, and next to it runs the same money that only sits in the fund. On the 259 old offers that it could follow, it gave the same results as the tests. The two other accounts and everything that decides or scores never see it. The owner started it on December 25, 2026, and chose at most half of its money for one offer. The two other accounts keep their tenth.
- **Three choices on top, and a comparison of all of them (section 15, asked for).** That section has two: short and long term. The special offers are the third now, with the same three parts, and under each one stands how all three did against the S&P 500 fund: live, and on the same old years (`engine/lab_three.py`). Short term's number from old prices never stands there without the fairer test that it failed, and the one of the special offers never without a broker's fee. The third choice is only a view. The owner's money, tickets and marks still belong to short or long term.
- **The list of old S&P 500 companies was wrong (sections 13 and 14).** The starter kit's `sp500.txt` says that 515 companies joined on January 1, 1999. Many came years later, like Amazon in 2005 and Google in 2006. A company gets into the index because it did well, so the old tests peeked at the future. `engine/lab_members.py` works out the right days from the reports of Vanguard's S&P 500 fund, and everything that used the old list was measured again: the time machine, the odds card, the training, the searches and the backup copies. No conclusion got better. Short term made 14.1% a year from 1999 to 2026 and not 15.8%, and one test that had passed fails. The kit's blind run (section 13) made $79,994 and not $113,045, and beat 3% of random pickers and not 44%. `PROGRESS.md` has the old and the new numbers. The live program was never touched, because it uses today's list. The kit's own files stay as they came.
- **A ticker that jumps to 10 times its price overnight belongs to someone else.** In the old price files some tickers go from one company to another, or start over with new shares after a bankruptcy (Arch Coal, Bank of New York Mellon). Prices before such a day don't count (`lab_wide.another_company`).
- **The old test for 2021 to 2026 knew later dividends (section 13).** Its market values came from prices that had all later dividends taken out, so a company that pays a lot looked cheaper than it was. `history.real_prices` puts the dividends back, and everything that used them ran again. Long term with S&P 500 companies made $47,402 there and not $48,389. No verdict changed, and the live AI always used the real price.
- **Long term is tested on its real list now (sections 6 and 13).** The older tests with company reports only had S&P 500 companies, but long term may buy from about 1,750. With the reports of all of them, since April 2012, it made 14.7% a year and the fund 13.1%, and since 2021 it was behind: 10.8% against 12.7%. The comparison on the first page uses this from April 2012 on. Letting the analysts buy only S&P 500 companies failed its rule (`engine/lab_list.py`), so the list stays.
