"""A look at today while the market is open. It is only for the eyes: no decision, grade, score or ledger line ever uses it,
and on GitHub's computers it isn't even saved. The real result comes the next morning, from the full market's prices."""
from datetime import time

from . import cal

START = time(9, 45)                    # the first minutes jump around too much to mean anything


def look(s, now, source, say=print):
    """Ask for today's prices and keep a rough "today so far" for the app. Returns the reason if there is nothing to show."""
    now = now.astimezone(cal.ET)
    day, last = str(now.date()), s.get("last_day")
    if s.get("paused"):
        return "Paused, so there's no midday look."
    if not cal.is_open(day) or now.time() < START:
        return "The market isn't open, so there's nothing to look at."
    if last != str(cal.prev_day(day)):
        return "The last trading day isn't in the record yet, so there's nothing to compare today with."
    why = source.ready()
    if why:
        return why
    accs, close = s.get("accounts") or {}, {q: x["c"] for q, x in (s.get("quotes") or {}).items()}
    names = dict(s.rows("SELECT sym, name FROM companies"))
    due = {k: list(dict.fromkeys(r[0] for r in s.rows("SELECT sym FROM orders WHERE mode=? AND status='open' AND side='buy' AND fill_day=? ORDER BY id", (k, day)))) for k in ("long", "short")}
    held = {k: {q for h in a["halves"].values() for q in h["pos"]} for k, a in accs.items()}
    move, at = {}, None
    for q in ["SPY", *sorted(set().union(*due.values(), *held.values()))]:
        x = source.quote(q)
        if x and str(x["at"].date()) == day:                       # a price from another day is no price for today
            move[q], at = x["move"], max(at or x["at"], x["at"])
        elif q == "SPY":
            return "There's no price for the S&P 500 fund today, so there's nothing to compare with."
    out = {}
    for k in ("long", "short"):
        acc, rows = accs.get(k), []
        opened = bool(acc and acc["opened"])
        if opened:
            n = {}
            for h in acc["halves"].values():
                for q, p in h["pos"].items():
                    n[q] = n.get(q, 0.0) + p["n"]
            rows = [dict(sym=q, name=names.get(q) or q, move=move.get(q), usd=round(x * close[q] * move[q], 2) if q in move and q in close else None) for q, x in n.items()]
        fund = sum(h["fund"] for h in acc["halves"].values()) if acc else 0.0
        out[k] = dict(opened=opened, holdings=sorted(rows, key=lambda r: -(r["usd"] or 0)), missing=[r["sym"] for r in rows if r["usd"] is None],
                      change=round(sum(r["usd"] or 0 for r in rows) + fund * close["SPY"] * move["SPY"], 2) if opened else None,
                      fund=round(acc["bench"] * close["SPY"] * move["SPY"], 2) if opened else None,
                      buying=[dict(sym=q, name=names.get(q) or q, move=move.get(q)) for q in due[k]])
    s.set("midday", dict(day=day, at=at.strftime("%Y-%m-%dT%H:%M"), spy=move["SPY"], modes=out))
    s.commit()
    say(f"Midday look at {at:%H:%M} New York time: prices for {len(move)} of {1 + len(set().union(*due.values(), *held.values()))}.")
    return None
