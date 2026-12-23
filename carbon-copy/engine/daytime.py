"""What the AI does while the market is open. Two things, in this order:

buy()   Orders due today are bought at the price of that minute, when the rule in config.toml says so. Each one goes into the ledger before the
        page shows it. An order that isn't bought by the close gets the day's average price the next morning, as before.
look()  A rough "today so far" for the app. It is only for the eyes: no decision, grade, score or ledger line ever uses it."""
import json
from datetime import time

import numpy as np

from . import VERSION, cal, ledger
from .sources.base import SourceError


# ---- shared with the past-data test (lab_times.py) ------------------------------------------------------------
def moved(ref, now, prev, open_, hi, lo, fund):
    """How far the price is from something it can be compared with: yesterday's close, today's open, the middle of today's range, or the fund's own move."""
    if ref == 0:
        return now / prev - 1
    if ref == 1:
        return now / open_ - 1
    if ref == 2:
        return now / ((hi + lo) / 2) - 1
    return now / prev - 1 - fund


def first(how, side, x):
    """Which look buys: the first at which the move is far enough on the right side, or else the last. `how` counts in usual daily moves."""
    hit = how * side >= x
    hit = np.concatenate([hit[..., :-1], np.ones_like(hit[..., -1:])], -1)
    return hit.argmax(-1)


# ---- live -----------------------------------------------------------------------------------------------------
class Prices:
    """One question per stock and visit, and only answers from the last few minutes of today."""

    def __init__(self, source, now, cfg):
        self.source, self.now, self.age, self.got = source, now, cfg["daytime"]["oldest_price"], {}

    def __call__(self, q):
        if q not in self.got:
            try:
                x = self.source.quote(q)
            except SourceError:                                    # one stock without an answer is a missing price, and never stops the others
                x = None
            if x and (x["at"].date() != self.now.date() or (self.now - x["at"]).total_seconds() > 60 * self.age):
                x = None
            self.got[q] = x
        return self.got[q]


def closed(s, now, cfg):
    """The reason if this is no moment to look, or None."""
    day = now.date()
    if s.get("paused"):
        return "Paused, so there's no look at the market."
    if not cal.is_open(day) or not time.fromisoformat(cfg["daytime"]["first_look"]) <= now.time() < cal.close_time(day):
        return "The market isn't open, so there's nothing to look at."
    if s.get("last_day") != str(cal.prev_day(day)):
        return "The last trading day isn't in the record yet, so there's nothing to compare today with."
    return None


def due(s, day):
    return [json.loads(r[0]) for r in s.rows("SELECT body FROM orders WHERE status='open' AND side='buy' AND fill_day=? ORDER BY id", (str(day),))]


def buy(s, cfg, now, prices, say=print):
    """Buy what is due. Returns the orders bought in this visit."""
    if str(now.date()) < cfg["daytime"]["starts"] or now.time() < time.fromisoformat(cfg["daytime"]["buy_from"]):
        return []
    fund, out = None, []
    for o in due(s, now.date()):
        if o.get("timed"):
            continue
        fund, x = fund or prices("SPY"), prices(o["sym"])
        if not fund or not x or o.get("skip") and x["price"] > o["skip"]:           # no price, or above its limit: it waits for the next visit
            continue
        o["timed"] = dict(at=now.strftime("%Y-%m-%dT%H:%M"), price=x["price"], spy=fund["price"])
        s.db.execute("UPDATE orders SET body=? WHERE id=?", (json.dumps(o), o["id"]))
        out.append(o)
    if out:
        ledger.append(s, now.date(), dict(made_at=now.isoformat(timespec="seconds"), version=VERSION, bought=[dict(order=o["id"], mode=o["mode"], sym=o["sym"], **o["timed"]) for o in out]))
        say(f"Bought {len(out)} at {now:%H:%M} New York time.")
    return out


def look(s, cfg, now, prices, say=print):
    """Keep a rough "today so far" for the app. Returns the reason if there is nothing to show."""
    day, fund = str(now.date()), prices("SPY")
    if not fund:
        return "There's no price for the S&P 500 fund right now, so there's nothing to compare with."
    accs, close = s.get("accounts") or {}, {q: x["c"] for q, x in (s.get("quotes") or {}).items()}
    names = dict(s.rows("SELECT sym, name FROM companies"))
    orders, out, asked = due(s, day), {}, {"SPY"}

    def price(q):
        asked.add(q)
        return prices(q) or {}
    for k in ("long", "short"):
        acc, rows, n = accs.get(k), [], {}
        mine = [o for o in orders if o["mode"] == k]
        opened = bool(acc and acc["opened"])
        for h in acc["halves"].values() if opened else ():
            for q, p in h["pos"].items():
                n[q] = n.get(q, 0.0) + p["n"]
        for q, x in n.items():
            move = price(q).get("move")
            rows.append(dict(sym=q, name=names.get(q) or q, move=move, usd=round(x * close[q] * move, 2) if move is not None and q in close else None))
        change = sum(r["usd"] or 0 for r in rows) + (sum(h["fund"] for h in acc["halves"].values()) * close["SPY"] * fund["move"] if opened else 0)
        buying = []
        for q in dict.fromkeys(o["sym"] for o in mine):
            x, g = price(q), [o for o in mine if o["sym"] == q]
            got = next((o["timed"] for o in g if o.get("timed")), None)
            since = x["price"] / got["price"] - 1 if got and x else None
            if since is not None:                                              # what it bought today counts from the moment it was bought. That money left the fund then
                change += sum(o["usd"] for o in g if o.get("timed")) * (since - (fund["price"] / got["spy"] - 1))
            buying.append(dict(sym=q, name=names.get(q) or q, move=x.get("move"), got=dict(at=got["at"], price=got["price"]) if got else None, since=round(since, 6) if since is not None else None,
                               high=bool(x and not got and x["price"] > max(o.get("skip") or 9e9 for o in g))))
        out[k] = dict(opened=opened, holdings=sorted(rows, key=lambda r: -(r["usd"] or 0)), missing=[r["sym"] for r in rows if r["usd"] is None], buying=buying,
                      change=round(change, 2) if opened else None, fund=round(acc["bench"] * close["SPY"] * fund["move"], 2) if opened else None)
    s.set("today", dict(day=day, at=now.strftime("%Y-%m-%dT%H:%M"), spy=fund["move"], modes=out))
    s.commit()
    say(f"Looked at {now:%H:%M} New York time: prices for {sum(bool(prices(q)) for q in asked)} of {len(asked)}.")
    return None


def visit(s, cfg, now, source, say=print):
    """One visit to the open market. Returns (the reason if nothing happened, the orders bought)."""
    now = now.astimezone(cal.ET)
    why = closed(s, now, cfg) or source.ready()
    if why:
        return why, []
    prices = Prices(source, now, cfg)
    got = buy(s, cfg, now, prices, say)
    return look(s, cfg, now, prices, say), got
