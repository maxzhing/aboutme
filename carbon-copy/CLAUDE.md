# StockPrediction

The app is called StockPrediction. Older notes, the `carbon` command and some file names still use its first name, Carbon Copy.

Practice-money stock engine (Python) plus a one-file app. `SPEC.md` is the source of truth; `PROGRESS.md` says where the build stands.

- Never read, print or commit `.env`, `data/` or `out/`. Never write the owner's name, brokerage or account type.
- Run: `uv sync`, `uv run carbon status`, `uv run pytest`. Browser checks need Node with Playwright: `node tests/app_check.mjs`.
- Deciding code (`rider`, `short`, `analysts`, `score`, `picks`, `skeptic`) only gets a `View` from `market.as_of(day)`. It must never import `answers.py`.
- `core.py` holds the size, pick and trust formulas. The live engine, the time machine and the skill test all call the same functions.
- All numbers live in `config.toml`. No magic numbers in code. The learning part never writes to that file.
- The ledger (`data/ledger/`) is append-only and hash-chained. Never edit, reset or back-date it.
- Daytime visits (`daytime.py`) may only trade what a morning run already ordered, plus the emergency sale from `config.toml`. The hourly graph must match the official result to the cent (`tests/test_daytime.py`), and no decision, grade or score uses it.
- Short term only picks S&P 500 companies, because their deepest falls were smaller. No test shows that it makes more money, so never write that. The Rider picks from the long list. Neither may get a bigger part of the money: both lost to a random picker in Hong Kong (`engine/lab_fresh.py`).
- Who was in the S&P 500 on an old day comes from `history.member_days` (`engine/lab_members.py`), never from the kit's `sp500.txt` or its `inn` table: that list has companies in it years before they joined. A test that says otherwise is worthless.
- `ipos.py` only watches companies that are about to open. Nothing that decides, grades or scores reads it. Every note in `ipos.toml` needs its source, link and day, and says no more than the source does.
- `special.py` only watches too: it reads the SEC's new papers for offers in which owners of fewer than 100 shares go first. Its days, its 3% and the highest price for an offer that pays money must be the ones of the tested rules (`tests/test_special.py`). An offer whose paper says that another country keeps a part of the price stays out (`special.kept`, `lab_tax.py`), also in every new test. After a change to its reader, replay an old offer on the real SEC with the Lab workflow (`what` = offers, 2026-09-15 to 2026-10-12 has Medtronic's swap, and 2026-08-20 to 2026-08-28 one that Canada keeps a part of). `what` = read shows what a paper says around some words. The promise to small owners has three wordings (`special.FEW`): "odd lot", "small lots", and only the number of shares. What a company only may do is no promise (`special.MAY`, `engine/lab_missed.py`).
- A lead of the special offers never stands alone: say whether a broker's fee is in it (`engine/lab_fee.py`, `exams.json` has both). `special.brings` says in dollars what a share should bring. The app only warns with it. No rule leaves an offer out because of a fee, that test failed.
- `engine/lab_yearend.csv` is an exam that was written down before it began. Never change it. From February 1, 2027 on, the Lab workflow (`what` = yearend) says how it went: write that into `PROGRESS.md` and `exams.json`, good or bad, because the app promises it.
- `offers.toml` lists swaps that are announced but haven't started. A person writes them down, with source, link and day, and no more than the source says. The app shows them until `special.py` finds the real papers.
- `offers.py` is the third practice account: it does nothing but special offers, by the same days and prices, and gives the same results as `lab_guess.py` and `lab_swaps.py` (`tests/test_offer_account.py`). The owner started it on December 25, 2026, with at most half of its money in one offer. `[offers] on` and `part` in `config.toml` are the owner's decision, so don't change them unasked. Nothing else reads it.
- Missing data stays missing. Sample data exists only under `carbon demo`, in its own folder.
- A past-data result is always labelled "past-data test", next to how many recipes were tried.
- A search for better rules goes in `engine/lab*.py`: write the plan and the pass rule, commit, and only then run it.
- Paper colours in the app mean status only: white is the AI's trade, yellow is copied, pink is skipped.
- The first page starts with three parts, in the owner's order: what to buy (a list of stocks), the graph of how the AI is doing, what each of its stocks is worth. Keep them short, and put anything new below them. Page, tickets and email ask the same functions (`barred`, `wanted`, `amounts` in `app/`), so they can't disagree.
- Write for someone who is not a finance professional: short and plain.
- `letter.py` can email the owner through GitHub when there's something to do. Its words come from `letters` in `app/view.js`, never from a second place, and the owner's budget is never in them. `[letter] on` in `config.toml` is the owner's decision: switched on on December 25, 2026. It needs `issues: write` in `morning.yml`. A trial run never sends a real one: call `letter.read` and `letter.compose`, not `letter.post`.
- Nothing goes online before `engine/tour.py` has opened the real page in a browser. Test the page with the engine's own output, not only with numbers typed into `tests/app_check.mjs`.
