"""The odds on the "Which one do you want to follow?" screen, with the right list of S&P 500 companies. `python -m engine.lab_odds`

The starter kit measured these odds with a list in which many companies are members years before they joined (see `lab_members.py`). This runs the kit's own code (`modes.py`), without a change, on
a copy of its data in which only the list of members is another one. The result goes into engine/starter_brain.json, which the app reads. The kit's own files stay as they came.

Companies that left the index before 2020 are still partly missing from these prices. That flatters both versions, and the app says so next to the odds."""
import json
import os
import subprocess
import sys

import numpy as np

from . import config, history

SOURCE = "past-data test with real S&P 500 stocks as they were in the index on each day, February 2001 to November 2026, four start days a month, in percent. Many companies that left the index are missing"
RUN = "import json, modes; S = {k: modes.Stocks(k) for k in ('old', 'new')}; print('ODDS ' + json.dumps(modes.odds(S, modes.analysts(S))))"


def copy(home):
    """The kit's data folder once more. Everything is a link to the original, apart from the two price files, which get the right members."""
    home.mkdir(parents=True, exist_ok=True)
    for n in os.listdir(history.folder()):
        if n not in ("inputs.npz", "new.npz") and not (home / n).exists():
            (home / n).symlink_to(os.path.join(history.folder(), n))
    for n, kit in (("inputs.npz", True), ("new.npz", False)):
        z = dict(np.load(os.path.join(history.folder(), n)))
        right = history.member_days([str(x) for x in z["names"]], z["days"], kit) & z["inn"].any(0)
        print(f"  {n}: {(z['inn'] & ~right).any(0).sum()} companies were members too early or too long in the kit's list")
        np.savez(home / n, **{**z, "inn": right})
    return home


def main():
    home = copy(config.data_dir("lab", "kit"))
    r = subprocess.run([sys.executable, "-W", "ignore", "-c", RUN], cwd=os.path.dirname(history.folder()), env={**os.environ, "TIMEMACHINE_DATA": str(home)}, capture_output=True, text=True, check=True)
    print(r.stdout[:r.stdout.index("ODDS ")])
    odds = json.loads(r.stdout[r.stdout.index("ODDS ") + 5:])
    f = config.ROOT / "engine" / "starter_brain.json"
    brain = json.loads(f.read_text())
    for k in odds:
        print(k, "beats the fund:", ", ".join(f"{t} {odds[k][t]['beats_fund']}% (before: {brain['odds_by_time'][k][t]['beats_fund']}%)" for t in odds[k]))
    brain["odds_by_time"] = dict(source=SOURCE, **odds)
    f.write_text(json.dumps(brain, indent=1))


if __name__ == "__main__":
    main()
