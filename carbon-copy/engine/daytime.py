"""What the AI does while the market is open. Two things, in this order:

buy()   Orders due today are bought at the price of that minute, when the rule in config.toml says so. Each one goes into the ledger before the
        page shows it. An order that isn't bought by the close gets the day's average price the next morning, as before.
look()  A rough "today so far" for the app. It is only for the eyes: no decision, grade, score or ledger line ever uses it."""
import copy
import json
from datetime import datetime, time, timedelta

import numpy as np

from . import VERSION, account, cal, config, ledger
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
def late(now):
    """Is the market already closed for today?"""
    return now.time() >= cal.close_time(now.date())


class Prices:
    """One question per stock and visit, and only fresh answers: from the last few minutes, or from just before the close once the market is closed."""

    def __init__(self, source, now, cfg):
        self.source, self.got = source, {}
        self.since = min(now, datetime.combine(now.date(), cal.close_time(now.date()), cal.ET)) - timedelta(minutes=cfg["daytime"]["oldest_price"])

    def __call__(self, q):
        if q not in self.got:
            try:
                x = self.source.quote(q)
            except SourceError:                                    # one stock without an answer is a missing price, and never stops the others
                x = None
            self.got[q] = x if x and x["at"] >= self.since else None
        return self.got[q]


def closed(s, now, cfg):
    """The reason if this is no moment to look, or None."""
    day, c = now.date(), cfg["daytime"]
    if s.get("paused"):
        return "Paused, so there's no look at the market."
    if not cal.is_open(day) or not time.fromisoformat(c["first_look"]) <= now.time() < time.fromisoformat(c["last_look"]):
        return "The market isn't open, so there's nothing to look at."
    if s.get("last_day") != str(cal.prev_day(day)):
        return "The last trading day isn't in the record yet, so there's nothing to compare today with."
    if late(now) and any(p["closed"] for p in line(day)):
        return "The market is closed, and today's close is already on the page."
    return None


def due(s, day, side="buy"):
    return [json.loads(r[0]) for r in s.rows("SELECT body FROM orders WHERE status='open' AND side=? AND fill_day=? ORDER BY id", (side, str(day)))]


def buy(s, cfg, now, prices, say=print):
    """Buy what is due. Returns the orders bought in this visit."""
    if str(now.date()) < cfg["daytime"]["starts"] or now.time() < time.fromisoformat(cfg["daytime"]["buy_from"]) or late(now):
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


# ---- the rough look ---------------------------------------------------------------------------------------------
def line_file():
    """Today's points for the pencil line. It isn't part of the memory, so nothing that decides can ever read it."""
    return config.data_dir() / "today.json"


def line(day):
    try:
        x = json.loads(line_file().read_text())
    except (OSError, ValueError):
        return []
    return x["points"] if x.get("day") == str(day) else []


def rough(s, cfg, mode, acc, now, prices, close):
    """What the account would be worth right now. The same code as the official morning works on a copy, with today's prices so far.
    A buy or sell that only gets its real price tonight counts at a rough guess of the day's average. None if the account doesn't start today."""
    day, acc = str(now.date()), copy.deepcopy(acc)
    plan = s.get(f"plan:{mode}")
    plan = plan if plan and plan["fill_day"] <= day else None
    if not acc["opened"] and not plan:
        return None
    was = account.value(acc, close, close["SPY"]) if acc["opened"] else acc["start"]
    fund_was = acc["bench"] * close["SPY"] if acc["opened"] else acc["start"]
    mine = lambda side: [o for o in due(s, day, side) if o["mode"] == mode]
    buys = mine("buy")
    guess = [o for o in buys if not o.get("timed") and (day < cfg["daytime"]["starts"] or late(now))]
    trades = mine("sell") + [o for o in buys if o.get("timed")] + guess                            # the rest isn't bought yet
    syms = {"SPY"} | {q for h in acc["halves"].values() for q in h["pos"]} | {o["sym"] for o in trades}
    got = {q: prices(q) for q in sorted(syms)}
    if plan or trades:
        account.fill(acc, trades, plan or {}, {q: x["mid"] for q, x in got.items() if x}, close, cfg, day)
    px = {q: got[q]["price"] if got.get(q) else close.get(q, p["paid"]) for h in acc["halves"].values() for q, p in h["pos"].items()}
    spy = got["SPY"]["price"]
    v, f = account.value(acc, px, spy), acc["bench"] * spy
    return dict(change=round(v - was, 2), fund=round(f - fund_was, 2), value=round(v, 2), bench=round(f, 2), guess=len(guess), missing=sorted(q for q, x in got.items() if not x))


def look(s, cfg, now, prices, say=print):
    """Keep a rough "today so far" for the app, and one more point of its line. Returns the reason if there is nothing to show."""
    day, fund = str(now.date()), prices("SPY")
    if not fund:
        return "There's no price for the S&P 500 fund right now, so there's nothing to compare with."
    accs, close = s.get("accounts") or {}, {q: x["c"] for q, x in (s.get("quotes") or {}).items()}
    names = dict(s.rows("SELECT sym, name FROM companies"))
    orders, out = due(s, day), {}
    for k in ("long", "short"):
        acc, rows, n = accs.get(k), [], {}
        mine = [o for o in orders if o["mode"] == k]
        for h in acc["halves"].values() if acc else ():
            for q, p in h["pos"].items():
                n[q] = n.get(q, 0.0) + p["n"]
        for q, x in n.items():
            move = (prices(q) or {}).get("move")
            rows.append(dict(sym=q, name=names.get(q) or q, move=move, usd=round(x * close[q] * move, 2) if move is not None and q in close else None))
        buying = []
        for q in dict.fromkeys(o["sym"] for o in mine):
            x, g = prices(q) or {}, [o for o in mine if o["sym"] == q]
            got = next((o["timed"] for o in g if o.get("timed")), None)
            buying.append(dict(sym=q, name=names.get(q) or q, move=x.get("move"), got=dict(at=got["at"], price=got["price"]) if got else None, since=round(x["price"] / got["price"] - 1, 6) if got and x else None,
                               high=bool(x and not got and x["price"] > max(o.get("skip") or 9e9 for o in g))))
        out[k] = dict(opened=bool(acc and acc["opened"]), holdings=sorted(rows, key=lambda r: -(r["usd"] or 0)), buying=buying, **(acc and rough(s, cfg, k, acc, now, prices, close) or {}))
    end = cal.close_time(now.date())
    minute = lambda t: t.hour * 60 + t.minute - 570
    points = line(day) + [dict(m=min(minute(now), minute(end)), closed=late(now), **{k: [x["change"], x["fund"]] for k, x in out.items() if "change" in x})]
    line_file().write_text(json.dumps(dict(day=day, points=points)))
    for k, x in out.items():
        x["line"] = [[p["m"], *p[k]] for p in points if k in p]
    s.set("today", dict(day=day, at=now.strftime("%Y-%m-%dT%H:%M"), closed=late(now), length=minute(end), spy=fund["move"], modes=out))
    s.commit()
    say(f"Looked at {now:%H:%M} New York time: prices for {sum(map(bool, prices.got.values()))} of {len(prices.got)}. {len(points)} point(s) on today's line.")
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
