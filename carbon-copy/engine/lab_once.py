"""The lab: profits that came from one sale. `python -m engine.lab_once`

THE PLAN, written down and committed before any result (December 26, 2026).

What's wrong. A rehearsal of the decision of December 26 wanted CoreCivic, because it "earned 63% on its owners' money in a year". The number is true, but $1.34 billion of its profit came in one quarter,
and a usual quarter brings about $37 million. Simon Property, which the AI already owns, had the same at the end of 2025. Three analysts take such a gain for strength: Quality sees a high return, Value a
low price for each dollar of profit, and Growth a big surprise. It comes once and says nothing about the next year.

THE RULE. If a quarter's profit is more than 3 times as large as the biggest profit or loss of the 8 quarters before it, and at least 4 of those are known, most of it is a one-time gain. While it's one of
the last 4 quarters, nobody knows what the company really earns. So the year's profit counts as missing then: the profit for the price, the return on the owners' money, and the profit without cash behind
it. The surprise in profit per share is missing too, if its quarter or the same one a year before was such a gain. Missing data lowers the data score, as always.
Losses don't count as one-time. A company that says so is often just losing money.

How often it speaks, counted without looking at any price: in 146 of 31,417 quarters of today's S&P 500 companies, 128 companies. Since the middle of 2024 it finds Abbott, Camden, Carvana, Cooper, Edwards,
FIS, GE Vernova, Honeywell, McCormick, Marathon Petroleum, Monolithic Power, News Corp, Simon Property, Trimble, Twilio and Block.

THE TEST. This corrects a wrong reading. It isn't a search for a bigger lead. So the question is only whether it does harm: the whole long-term program of today on S&P 500 companies, with and without the
rule, 2010 to 2016, 2017 to November 2020 and 2021 to November 2026.
THE PASS RULE. It goes in, unless the analysts' daily score, averaged over the 3 periods, falls by more than 0.002. The money is shown, but it decides nothing, because a few other picks move it by
thousands of dollars.
One try.

THE RESULT (December 26, 2026): IT GOES IN. The analysts' average score is 0.0203 with the rule and 0.0198 without it, so it does no harm. $20,000 became $42,055, $34,168 and $47,402 with it, and
$40,897, $33,896 and $51,078 without it. The fund made $45,504, $33,615 and $40,245.
It ran twice. The first run still had a mistake in the prices from 2021 on (`history.before_dividends`). It said 0.0191 and 0.0186, and for the third period $48,389 with the rule and $40,545 without it. So the
answer stayed, and the money of the third period turned around. That's why the money decides nothing here: a few other picks move it by thousands of dollars."""
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from . import backtest, config, fundamentals, lab_people

TIMES, HARM = 3, .002


def main():
    out = {}
    for once in (None, TIMES):
        fundamentals.ONCE = once                                   # the saved book of reports has this number in its name, so each way gets its own
        with ProcessPoolExecutor(3) as pool:
            for name, _, r in pool.map(lab_people._replay, [(*e[:4], True) for e in backtest.FILED_ERAS]):
                out.setdefault("with the rule" if once else "today", {})[name] = r
                print(f"PAST-DATA TEST {name:<18} {'with the rule' if once else 'today':<14} {r}", flush=True)
    score = {k: float(np.mean([r["ic"] for r in v.values()])) for k, v in out.items()}
    passed = score["with the rule"] >= score["today"] - HARM
    print("The analysts' average score:", {k: round(x, 4) for k, x in score.items()}, "| it goes in" if passed else "| it stays out")
    config.data_dir("lab_once.json").write_text(json.dumps(dict(out, score=score, passed=passed), indent=1))


if __name__ == "__main__":
    main()
