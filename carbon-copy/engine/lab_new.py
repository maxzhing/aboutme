"""The lab, ninth round: a company has just opened on the stock market. Buy on its first day, or wait? `python -m engine.lab_new`

THE PLAN, written down and committed before the first result was seen (December 24, 2026).

WHY. The app follows famous companies that are about to open. Whoever copies the AI will want to buy them on the first day, so the page should say what that
did in many cases, and not only in three famous ones.

WHO COUNTS. Every common stock in our prices (December 24, 2024 to December 23, 2026) that started to trade on January 13, 2025 or later, if at least 100
million dollars changed hands on its first day, and if its company filed its first final prospectus (424B1 or 424B4) at the SEC within 5 days of that day.
That leaves out companies that were only renamed, moved or split off. Empty shells that look for a company to buy (SEC code 6770, or a name that says so) are
left out too. Companies that failed or were bought stay in, at their last price.

THE QUESTION. Was it cheaper to wait? The price later against the price at first, both measured against the S&P 500 fund, with splits and dividends. Under 1
means that it was better to wait with the money in the fund. Four waits: from the first trade to the end of the first day, and from the end of the first day
for 1, 3 and 6 months (21, 63 and 126 trading days). A company counts for a wait if that much time has passed since its first day.

WHAT THE PAGE MAY SAY. "It paid to wait" for one of the four, if for those that opened in 2025 and for those that opened in 2026, each year by itself,
    a. at least 60% were under 1, and
    b. the middle one was at 0.95 or lower (0.98 for the first day).
"It paid to buy at once" if both years say the opposite just as clearly: at most 40% under 1, and the middle one at 1.05 or higher (1.02 for the first day).
Everything else is "no clear answer", and the page says so.

FOR COMPARISON, the same numbers for the 200 most traded stocks that were open already, from the same days on, because most ordinary stocks trail the fund too.
And how low the middle new stock got within 6 months. Both are shown and decide nothing. The AI's own rule stays: it only picks a stock with a year of prices.

CORRECTED AFTER THE FIRST RUN: three shells had slipped through (CEPT, CAEP, CEPF), because our own list of companies was missing their SEC code. Now the code comes
from the SEC itself. The answers are the same without them."""
import json

import numpy as np

from . import cal, config
from .ipos import SHELL
from .sources import SourceError
from .sources.sec import SECSearch
from .store import Store

FROM, LEAST, NEAR = "2025-01-13", 100e6, 5
WAITS = (("the first day", 0), ("1 month", 21), ("3 months", 63), ("6 months", 126))


class Plain(SECSearch):
    """Only the open company data, which answers a plain program name."""
    def ready(self):
        return None

    def headers(self):
        return {"User-Agent": "carbon-copy personal research", "Accept-Encoding": "gzip, deflate"}


def starts(s):
    """Every day on which a ticker began to trade, also one that had another owner before."""
    q = """WITH p AS (SELECT sym, day, c*v AS usd, LAG(day) OVER (PARTITION BY sym ORDER BY day) AS before FROM prices WHERE src='massive')
           SELECT p.sym, p.day, p.usd, k.cik, k.name, k.sic FROM p JOIN companies k ON k.sym=p.sym
           WHERE p.day>=? AND p.usd>=? AND (p.before IS NULL OR julianday(p.day)-julianday(p.before)>=8) AND k.type='CS' AND k.cik IS NOT NULL"""
    return [r for r in s.rows(q, (FROM, LEAST)) if r[5] != 6770 and not SHELL.search(r[4] or "")]


def new_ones(s, cfg):
    """Those that really opened on that day: the SEC has their first final prospectus."""
    f = config.data_dir("lab", "new.json")
    if f.exists():
        return json.loads(f.read_text())
    sec, out, bad, all_ = Plain(cfg), [], [], starts(s)
    for sym, day, usd, cik, name, _ in all_:
        try:
            w = sec.way(cik, "9999")
        except (SourceError, KeyError, ValueError):
            bad.append(sym)
            continue
        if w and w["sic"] != 6770 and w["final"] and abs((cal.as_date(w["final"]) - cal.as_date(day)).days) <= NEAR:
            out.append(dict(sym=sym, day=day, usd=usd, name=name))
    out = dict(rows=sorted(out, key=lambda r: r["day"]), started=len(all_), no_answer=bad)
    f.write_text(json.dumps(out))
    return out


def growth(s, sym, days, start=None):
    """What one dollar became on every day, with splits and dividends. After the last price it stays where it was."""
    at = {d: i for i, d in enumerate(days)}
    rows = s.rows("SELECT day, o, c FROM prices WHERE sym=? AND src='massive' AND day>=? AND c>0 ORDER BY day", (sym, start or days[0]))
    c, o = np.full(len(days), np.nan), np.full(len(days), np.nan)
    for d, x, y in rows:
        o[at[d]], c[at[d]] = x, y
    last = np.where(np.isfinite(c), np.arange(len(c)), -1)
    last = np.maximum.accumulate(last)
    held = np.where(last >= 0, c[last], np.nan)
    f = np.ones(len(days))
    for d, kind, x in s.rows("SELECT day, kind, value FROM actions WHERE sym=? AND day>? AND kind IN ('split','dividend')", (sym, rows[0][0] if rows else "9999")):
        t = next((at[q] for q in days[np.searchsorted(days, d):]), None)
        if t and held[t - 1] > 0:
            f[:t] *= 1 / x if kind == "split" else max(.05, 1 - x / held[t - 1])
    return o * f, held * f


def table(rows):
    """rows of (year, first day, 1 month, ...) -> for each wait and year: how many, the part that got cheaper, the middle one."""
    out = {}
    for k, (name, _) in enumerate(WAITS):
        out[name] = {}
        for y in ("2025", "2026", "both"):
            x = np.array([r[1][k] for r in rows if y in (r[0], "both") and np.isfinite(r[1][k])])
            out[name][y] = dict(n=len(x), cheaper=float((x < 1).mean()) if len(x) else None, middle=float(np.median(x)) if len(x) else None)
    return out


def verdict(name, t):
    low, high = (.98, 1.02) if name == "the first day" else (.95, 1.05)
    a = [t[y] for y in ("2025", "2026")]
    if any(not x["n"] for x in a):
        return "no clear answer"
    return "it paid to wait" if all(x["cheaper"] >= .6 and x["middle"] <= low for x in a) else "it paid to buy at once" if all(x["cheaper"] <= .4 and x["middle"] >= high for x in a) else "no clear answer"


def waits(o, c, fund_o, fund, t):
    """The price after each wait against the first one, measured against the fund."""
    out = [(c[t] / o[t]) / (fund[t] / fund_o[t])]
    for _, h in WAITS[1:]:
        out.append((c[t + h] / c[t]) / (fund[t + h] / fund[t]) if t + h < len(c) else np.nan)
    return out


def main():
    s, cfg = Store(), config.load()
    days = np.array([r[0] for r in s.rows("SELECT DISTINCT day FROM prices WHERE src='massive' ORDER BY day")])
    at = {d: i for i, d in enumerate(days)}
    found = new_ones(s, cfg)
    print(f"PAST-DATA TEST. BUY A NEW STOCK ON ITS FIRST DAY, OR WAIT? {days[0]} to {days[-1]}\n{found['started']} tickers started with at least 100 million dollars, {len(found['rows'])} of them were real openings. The SEC gave no answer for {len(found['no_answer'])}")
    fund_o, fund = growth(s, "SPY", days)
    rows, low = [], []
    for r in found["rows"]:
        o, c = growth(s, r["sym"], days, r["day"])
        t = at[r["day"]]
        rows.append((r["day"][:4], waits(o, c, fund_o, fund, t), r["sym"]))
        end = min(t + 126, len(days) - 1)
        if end - t >= 63:
            low.append(float(np.nanmin(c[t:end + 1]) / c[t]))
    new = table(rows)
    old, cache = [], {}
    for r in found["rows"]:
        t = at[r["day"]]
        for (q,) in s.rows("SELECT p.sym FROM prices p JOIN companies k ON k.sym=p.sym WHERE p.day=? AND p.src='massive' AND k.type='CS' ORDER BY p.c*p.v DESC LIMIT 200", (days[t - 10],)):
            if q not in cache:
                cache[q] = growth(s, q, days)
            o, c = cache[q]
            old.append((r["day"][:4], waits(o, c, fund_o, fund, t)))
    usual = table(old)
    out = dict(n=len(rows), first=found["rows"][0]["day"], last=found["rows"][-1]["day"], waits={}, low=float(np.median(low)), low_n=len(low), tried=len(WAITS))
    for name, _ in WAITS:
        v = verdict(name, new[name])
        out["waits"][name] = dict(new=new[name], usual=usual[name], verdict=v)
        print(f"\n{name}: {v}")
        for w, t in (("new stocks", new), ("200 most traded others", usual)):
            print(f"   {w:<24}" + "   ".join(f"{y}: {t[name][y]['n']:>5}, cheaper {t[name][y]['cheaper']:.0%}, middle {t[name][y]['middle']:.3f}" for y in ("2025", "2026", "both") if t[name][y]["n"]))
    print(f"\nThe middle new stock got as low as {out['low']:.0%} of its first day's end within 6 months ({len(low)} stocks)")
    big = sorted(found["rows"], key=lambda r: -r["usd"])[:25]
    print("The 25 most traded:", ", ".join(f"{r['sym']} {r['day']}" for r in big))
    config.data_dir("lab_new.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
