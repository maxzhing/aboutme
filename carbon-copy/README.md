# StockPrediction

A stock AI that trades practice money and shows you every decision. You choose whether to copy one by hand in your own brokerage app. It never connects to a brokerage and never places a real order.

**It's a learning project, not financial advice.** The practice account proves nothing in its first months. Only copy a trade with money you can afford to lose.

## Start

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and about 2 GB of space.

```bash
cd carbon-copy && uv sync && source .venv/bin/activate
```

On Windows, the last part is `.venv\Scripts\activate`. Then look at it with a year of made-up trades:

```bash
carbon demo
```

When you're ready for real data:

```bash
carbon setup
```

Setup shows where to get each free key. You paste them into the file `.env` yourself. Then it checks every source with one real call and offers to run by itself, Tuesday to Saturday at 6:15 New York time.

```bash
carbon run
```

The first run takes up to 2 hours, because the free price plan allows 5 calls a minute. Later runs take minutes.

## Every weekend

1. Open the app with `carbon open`.
2. Read the new tickets and pick the ones you want.
3. Place each one yourself in your brokerage app.
4. Tap **I copied it** and type the price you got. Tap **Skip** for the others.
5. Once a month, save a backup in Settings. Your marks live only in that browser.

## On and off

| Type | What it does |
|---|---|
| `carbon day` | Visits the open market: sells and buys what is due today, checks for an emergency, and adds a point to the hourly graph |
| `carbon times` / `carbon sells` | Tests on 2 years of prices whether the hour of buying / selling matters |
| `carbon status` | Shows whether it's healthy and what's missing |
| `carbon pause` / `carbon resume` | Stops everything / starts again |
| `carbon resume rider`, `carbon resume short` | Takes off a brake, after you've read why it went on |
| `carbon setup` | Turns the morning run on or off, and checks every source again |
| `carbon publish` | Puts a locked copy online for your phone. It asks first |

## Without a computer that stays on

GitHub's free computers can do the morning run, and Vercel can show the locked page. Yours can stay off.

1. Put this folder at the top of a **private** GitHub repository. Prices may only be seen by you, so it refuses to run in a public one.
2. In that repository, open Settings, then Secrets and variables, then Actions. Add `MASSIVE_API_KEY`, `FINNHUB_API_KEY`, `CONTACT_EMAIL`, `CARBON_PASSPHRASE` and `VERCEL_TOKEN` (made at https://vercel.com/account/settings/tokens).
3. Open Actions, then **StockPrediction**, then **Run workflow**. The first run takes a few hours. After that it runs by itself, Tuesday to Saturday.

The address of the page is at the bottom of each finished run. To pause, resume or take off a brake, use the same **Run workflow** button. The AI's memory is on the release called "state" and its permanent record on the branch called "record". Don't delete either one. Run it there or on your own computer, not both, or you get two different records.

## Backup copies

They're made by themselves, and nobody has to press anything.

| What | Where | How many |
|---|---|---|
| The program | A tag such as `works-2026-12-24-0fd353e` for every version whose page went online without a mistake. On GitHub, open the repository, then **Tags** | All of them, forever |
| The AI's memory | The release called "state" | The newest 7, the last one of each of the newest 5 weeks, and the last one of each of the newest 12 months |
| Its permanent record | The branch called "record" | Every day, forever. Each file holds the fingerprint of the one before it |

If the newest memory is ever damaged, the next run uses the copy before it, as long as that one still matches the permanent record. To go back to an older version of the program, tell Claude which tag.

## Prove it

| Type | What it shows |
|---|---|
| `carbon skilltest` | An AI with no skill stays near the fund, and one with skill gets ahead |
| `carbon backtest` | Both accounts on real old prices, next to 1,000 random pickers. Always labeled "past-data test" |
| `carbon research` | Tries a few new ideas on 60 years of data. Every try is written down |
| `carbon train` | Refits the starting brain on all past data, after the exams |
| `uv run pytest` | About 400 tests, in about two minutes |
| `node tests/app_check.mjs` | Every screen, on phone and desktop, light and dark. It needs `carbon demo --no-open` and Playwright first |

## Where things are

| Place | What's in it |
|---|---|
| `config.toml` | Every number and limit, with what it means. The learning part never changes it |
| `ipos.toml` | The famous companies it follows on their way to the stock market, and what was said about them, with links |
| `offers.toml` | Swaps that a company has announced but not started yet, with links |
| `engine/special.py` | The lookout for special offers: it reads the SEC's new papers every morning and only shows what it finds |
| `engine/lab*.py` | The tests of new ideas, each with its plan, its pass rule and its result. On GitHub, the **Lab** button runs the ones that need the SEC |
| `themes.toml`, `voices.toml` | The booms it watches and the official accounts it reads when X is on |
| `engine/` | The AI: sources, analysts, accounts, learning, ledger |
| `app/` | The app, one file with no outside requests |
| `data/ledger/` | The permanent record. Each day's file holds the fingerprint of the one before |
| `SPEC.md`, `PROGRESS.md` | What was asked for, and what was built, with proof and known gaps |

`data/`, `out/` and `.env` never go into git.
