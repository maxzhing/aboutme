# Carbon Copy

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
4. Tap **I copied this** and type the price you got. Tap **Skip** for the others.
5. Once a month, save a backup in Settings. Your marks live only in that browser.

## On and off

| Type | What it does |
|---|---|
| `carbon status` | Shows whether it's healthy and what's missing |
| `carbon pause` / `carbon resume` | Stops everything / starts again |
| `carbon resume rider`, `carbon resume short` | Takes off a brake, after you've read why it went on |
| `carbon setup` | Turns the morning run on or off, and checks every source again |
| `carbon publish` | Puts a locked copy online for your phone. It asks first |

## Prove it

| Type | What it shows |
|---|---|
| `carbon skilltest` | An AI with no skill stays near the fund, and one with skill gets ahead |
| `carbon backtest` | Both accounts on real old prices, next to 1,000 random pickers. Always labeled "past-data test" |
| `carbon research` | Tries a few new ideas on 60 years of data. Every try is written down |
| `carbon train` | Refits the starting brain on all past data, after the exams |
| `uv run pytest` | About 170 tests, in about a minute |
| `node tests/app_check.mjs` | Every screen, on phone and desktop, light and dark. It needs `carbon demo --no-open` and Playwright first |

## Where things are

| Place | What's in it |
|---|---|
| `config.toml` | Every number and limit, with what it means. The learning part never changes it |
| `themes.toml`, `voices.toml` | The booms it watches and the official accounts it reads when X is on |
| `engine/` | The AI: sources, analysts, accounts, learning, ledger |
| `app/` | The app, one file with no outside requests |
| `data/ledger/` | The permanent record. Each day's file holds the fingerprint of the one before |
| `SPEC.md`, `PROGRESS.md` | What was asked for, and what was built, with proof and known gaps |

`data/`, `out/` and `.env` never go into git.
