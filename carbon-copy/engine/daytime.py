"""What the AI does while the market is open. Every visit does two things, in this order:

trade()  Sales and buys that are due today happen at the price of that minute, sales first. A stock of the analysts that has fallen far behind the market
         is sold at any hour, by the emergency rule in config.toml. Each trade goes into the ledger before the page shows it.
look()   What the accounts are worth at that minute, worked out by the same code as the official result, from real trades and live prices.
         One more point for the graph of the day. It is only for the eyes: no decision, grade, score or ledger line ever uses it."""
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
HALVES = [(mode, half) for mode, halves in account.HALVES.items() for half in halves]


def late(now):
    """Is the market already closed for today?"""
    return now.time() >= cal.close_time(now.date())


def last_try(now, cfg):
    """No other visit is planned before the close."""
    end = datetime.combine(now.date(), cal.close_time(now.date()), cal.ET)
    return now + timedelta(minutes=cfg["daytime"]["last_try"]) >= end


def stamp(now):
    return now.strftime("%Y-%m-%dT%H:%M")


class Prices:
    """One question per stock and visit. `prices(q)` is the last trade, `prices.fresh(q)` only one from the last few minutes, which is what it may trade at."""

    def __init__(self, source, now, cfg):
        self.source, self.got = source, {}
        self.since = min(now, datetime.combine(now.date(), cal.close_time(now.date()), cal.ET)) - timedelta(minutes=cfg["daytime"]["oldest_price"])

    def __call__(self, q):
        if q not in self.got:
            try:
                self.got[q] = self.source.quote(q)
            except SourceError:                                    # one stock without an answer is a missing price, and never stops the others
                self.got[q] = None
        return self.got[q]

    def fresh(self, q):
        x = self(q)
        return x if x and x["at"] >= self.since else None


def closed(s, now, cfg):
    """The reason if this is no moment to look, or None."""
    day, c = now.date(), cfg["daytime"]
    if s.get("paused"):
        return "Paused, so there's no look at the market."
    if not cal.is_open(day) or not time.fromisoformat(c["first_look"]) <= now.time() < time.fromisoformat(c["last_look"]):
        return "The market isn't open, so there's nothing to look at."
    if s.get("last_day") != str(cal.prev_day(day)):
        return "The last trading day isn't in the record yet, so there's nothing to compare today with."
    if late(now) and any(p["closed"] for p in points(day)):
        return "The market is closed, and today's close is already on the page."
    return None


class Day:
    """The accounts as they stand this morning, on copies: today's splits and dividends are in, and yesterday's closes are restated for them."""

    def __init__(self, s, day):
        self.s, self.day = s, str(day)
        self.close = {q: x["c"] for q, x in (s.get("quotes") or {}).items()}
        acts = [(q, kind, x) for d, q, kind, x in s.get("ahead") or [] if d == self.day]
        self.accs, self.px, self.was = {}, {}, {}
        for k, acc in (s.get("accounts") or {}).items():
            acc, px = copy.deepcopy(acc), dict(self.close)
            self.was[k] = (account.value(acc, px, px["SPY"]), acc["bench"] * px["SPY"]) if acc["opened"] else (acc["start"], acc["start"])
            account.corporate(acc, [], acts, px)
            self.accs[k], self.px[k] = acc, px
        self.ratio = {q: x for q, kind, x in acts if kind == "split"}

    def orders(self, mode=None):
        """Today's orders as they are in the book: buys for today, and sales that still wait from before."""
        rows = self.s.rows("SELECT body FROM orders WHERE status='open' AND (fill_day=? OR side='sell' AND fill_day<?) ORDER BY id", (self.day, self.day))
        return [o for o in (json.loads(r[0]) for r in rows) if mode in (None, o["mode"])]

    def limit(self, o):
        return o["skip"] / self.ratio.get(o["sym"], 1) if o.get("skip") else None

    def plan(self, mode):
        p = self.s.get(f"plan:{mode}")
        return p if p and p["fill_day"] <= self.day else None


def emergencies(s, cfg, now, prices, today):
    """The overnight emergency rule, checked with the price of this minute. Only the analysts' stocks have it, because early exits made the other two worse."""
    acc, fund, out = today.accs.get("long"), prices.fresh("SPY"), []
    if not acc or not acc["opened"] or not fund:
        return out
    gone = {o["sym"] for o in today.orders("long") if o["half"] == "analysts" and o["side"] == "sell" and o["part"] >= 1 - 1e-9}
    px, names = today.px["long"], dict(s.rows("SELECT sym, name FROM companies"))
    now_px = {q: (prices(q) or {}).get("price") or px[q] for h in acc["halves"].values() for q in h["pos"]}
    v, all_w, w = account.value(acc, now_px, fund["price"]), account.weights(acc, now_px, fund["price"]), account.weights(acc, now_px, fund["price"], "analysts")
    for q, p in acc["halves"]["analysts"]["pos"].items():
        x = prices.fresh(q)
        if q in gone or not x or not account.far_behind(p, x["price"], fund["price"], cfg):
            continue
        why = f"It fell more than {cfg['emergency']['behind_market']:.0%} behind the market since it was bought"
        o = dict(id=f"{today.day}-long-analysts-sell-{q}-live", mode="long", half="analysts", sym=q, name=names.get(q) or q, side="sell", weight=w[q], part=1.0, total=round(all_w[q], 6), usd=round(w[q] * v, 2),
                 account=round(v, 2), ref=x["price"], decided_at=now.isoformat(timespec="seconds"), data_day=today.day, fill_day=today.day, why=[why], worry=[], status="open", reason="emergency", live=True)
        s.put("orders", [dict(id=o["id"], mode="long", sleeve="analysts", sym=q, side="sell", decided_at=o["decided_at"], data_day=today.day, fill_day=today.day, status="open", price=None, body=json.dumps(o))])
        s.set("events", ((s.get("events") or []) + [dict(at=o["decided_at"], day=today.day, kind="emergency", text=f"Emergency: sold all {q} at {now:%H:%M} New York time. {why}.")])[-80:])
        out.append(o)
    return out


def trade(s, cfg, now, prices, today, say=print):
    """Do what is due and possible at this minute. Returns the orders that traded."""
    if late(now):
        return []
    made = emergencies(s, cfg, now, prices, today)
    time_to, fund, last = now.time() >= time.fromisoformat(cfg["daytime"]["trade_from"]), prices.fresh("SPY"), last_try(now, cfg)
    done, given_up, plans = [], [], []
    if fund:
        if time_to:                                                # the plan moves money between the two halves and the fund, so it needs a minute of its own too
            for mode in today.accs:
                p = today.plan(mode)
                if p and not p.get("timed"):
                    held = [q for h in today.accs[mode]["halves"].values() for q in h["pos"]]
                    p["timed"] = dict(at=stamp(now), spy=fund["price"], px={q: x["price"] for q in held if (x := prices.fresh(q))})
                    s.set(f"plan:{mode}", p)
                    plans.append(dict(mode=mode, **p["timed"]))
        for o in sorted(today.orders(), key=lambda o: o["side"] == "buy"):                        # sales first, because they pay for the buys
            if o.get("timed") or o.get("lapsed") or not (time_to or o.get("live")):
                continue
            x, limit, side = prices.fresh(o["sym"]), today.limit(o), o["side"]
            others = [y for y in today.orders(o["mode"]) if y["half"] == o["half"] and y["side"] == "sell" and not y.get("timed")] if side == "buy" else []
            if side == "buy" and any(y["sym"] == o["sym"] and y.get("reason") == "emergency" for y in today.orders(o["mode"])):
                o["lapsed"] = "not bought, because it was sold in an emergency"
            elif x and not (limit and x["price"] > limit) and (last or not others):
                o["timed"] = dict(at=stamp(now), price=x["price"], spy=fund["price"])
                done.append(o)
            elif last and side == "buy":                          # no price, or above its limit all day
                o.update(lapsed="above the skip price", saw=x["price"]) if x else o.update(lapsed="not filled")
            elif last and o.get("waits") != today.day:
                o["waits"] = today.day
            else:
                continue
            if not o.get("timed"):
                given_up.append(o)
            s.db.execute("UPDATE orders SET body=? WHERE id=?", (json.dumps(o), o["id"]))
    if done or given_up or plans or made:
        row = lambda o: dict(order=o["id"], mode=o["mode"], side=o["side"], sym=o["sym"])
        ledger.append(s, now.date(), dict(made_at=now.isoformat(timespec="seconds"), version=VERSION, orders=made, plans=plans, traded=[row(o) | o["timed"] for o in done],
                                          left=[row(o) | dict(why=o.get("lapsed") or "waits for tomorrow") for o in given_up]))
        say(f"Sold {sum(o['side'] == 'sell' for o in done)} and bought {sum(o['side'] == 'buy' for o in done)} at {now:%H:%M} New York time.")
    return done + [o for o in given_up if o not in done] or plans


# ---- the look ---------------------------------------------------------------------------------------------------
def hours_file():
    """Every point of the hourly graph. Nothing that decides ever reads it."""
    return config.data_dir() / "hours.json"


def hours(path=None):
    try:
        return json.loads((path or hours_file()).read_text())["days"]
    except (OSError, ValueError, KeyError):
        return []


def first_day(path, start):
    """December 23, 2026 was kept in an older kind of file, and only as a rough guess. This brings its points over."""
    try:
        x = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    at = lambda p: "16:47" if p["closed"] else f"{(570 + p['m']) // 60:02}:{(570 + p['m']) % 60:02}"
    side = lambda c, f: dict(v=round(start + c, 2), b=round(start + f, 2), c=c, f=f, miss=0, did=[])
    return [dict(day=x["day"], length=390, rough=True, points=[dict(m=p["m"], at=f"{x['day']}T{at(p)}", closed=p["closed"], **{k: side(*p[k]) for k in ("long", "short") if k in p}) for p in x["points"]])]


def merge(a, b):
    """Two copies of the graph in one, without losing or doubling a point."""
    days = {}
    for x in [*a, *b]:
        d = days.setdefault(x["day"], dict(x, points=[]))
        d["points"] = sorted({p["at"]: p for p in d["points"] + x["points"]}.values(), key=lambda p: p["at"])
    return [days[d] for d in sorted(days)]


def points(day):
    return next((x["points"] for x in hours() if x["day"] == str(day)), [])


def worth(cfg, today, mode, prices):
    """One account at this minute. What traded today counts at its real price, and everything it holds at the last one. None if it hasn't started."""
    acc, px, day = copy.deepcopy(today.accs[mode]), dict(today.px[mode]), today.day
    before = {}
    for h in acc["halves"].values():
        for q, p in h["pos"].items():
            before[q] = before.get(q, 0.0) + p["n"]
    plan = today.plan(mode)
    plan = plan if plan and plan.get("timed") else None
    if not acc["opened"] and not plan:
        return None
    orders = [o for o in today.orders(mode) if o.get("timed")]
    trades = [(o, price, usd) for o, status, price, usd in account.fill(acc, orders, plan or {}, {"SPY": px["SPY"]}, px, cfg, day) if status == "filled"] if plan or orders else []
    spy = prices("SPY")["price"]
    after, now, missing, why, put, income, parked = {}, {}, [], {}, {}, {}, {}
    for h in acc["halves"].values():
        for q, p in h["pos"].items():
            after[q], why[q] = after.get(q, 0.0) + p["n"], p["paid"]
            put[q], income[q] = put.get(q, 0.0) + p["n"] * p["paid"], income.get(q, 0.0) + p.get("income", 0.0)
            parked[q] = parked.get(q, 0.0) + p["n"] * p["paid"] * (spy / p["spy"] - 1) + p.get("fund_income", 0.0)       # what the same money made in the fund
    for q in after:
        x = prices(q)
        real = x and str(x["at"].date()) == day
        now[q] = x["price"] if real else px.get(q, why[q])          # no trade yet today: yesterday's close is still the last price
        if not x:
            missing.append(q)
    v, b, (v0, b0) = account.value(acc, now, spy), acc["bench"] * spy, today.was[mode]
    stocks = []
    for q in dict.fromkeys([*after, *before]):
        flow = sum(usd * (1 if o["side"] == "sell" else -1) for o, _, usd in trades if o["sym"] == q)
        ref = px.get(q)
        stocks.append(dict(sym=q, usd=round(after.get(q, 0.0) * now.get(q, 0.0) + flow - before.get(q, 0.0) * (ref or 0.0), 2), move=round(now[q] / ref - 1, 6) if q in now and ref and q in before else None,
                           held=q in after, missing=q in missing, **(dict(worth=round(after[q] * now[q], 2), put=round(put[q], 2), made=round(after[q] * now[q] + income[q] - put[q], 2), fund_made=round(parked[q], 2)) if q in after else {})))      # since it was bought
    return dict(value=round(v, 2), bench=round(b, 2), change=round(v - v0, 2), fund=round(b - b0, 2), missing=sorted(missing), stocks=sorted(stocks, key=lambda r: -r["usd"]),
                trades=[dict(at=o["timed"]["at"], side=o["side"], sym=o["sym"], price=price, usd=round(usd, 2), gain=round(o["gain"], 4) if o.get("gain") is not None else None, why=o.get("reason")) for o, price, usd in trades])


def look(s, cfg, now, prices, today, say=print):
    """One more point for the graph, and what the app shows about today. Returns the reason if there is nothing to show."""
    day, fund = today.day, prices.fresh("SPY")
    if not fund:
        return "There's no price for the S&P 500 fund right now, so there's nothing to compare with."
    names, end, minute = dict(s.rows("SELECT sym, name FROM companies")), cal.close_time(now.date()), lambda t: t.hour * 60 + t.minute - 570
    out, point = {}, dict(m=min(minute(now), minute(end)), at=stamp(now), closed=late(now))
    for k in account.HALVES:
        x = worth(cfg, today, k, prices) if k in today.accs else None
        wait = []
        for o in today.orders(k):
            if not o.get("timed") and not any(w["sym"] == o["sym"] and w["side"] == o["side"] for w in wait):
                y, limit = prices(o["sym"]), today.limit(o)
                wait.append(dict(sym=o["sym"], name=names.get(o["sym"]) or o["sym"], side=o["side"], usd=o["usd"], over=o.get("lapsed") or (o.get("waits") == day and "waits") or None,
                                 high=bool(y and limit and y["price"] > limit), price=y["price"] if y else None))
        out[k] = dict(waiting=wait, **(x or {}))
        if x:
            for r in x["stocks"]:
                r["name"] = names.get(r["sym"]) or r["sym"]
            old = {(t["at"], t["side"], t["sym"]) for p in points(day) if k in p for t in p[k]["did"]}
            point[k] = dict(v=x["value"], b=x["bench"], c=x["change"], f=x["fund"], miss=len(x["missing"]), did=[t for t in x.pop("trades") if (t["at"], t["side"], t["sym"]) not in old])
    days = merge(hours(), [dict(day=day, length=minute(end), points=[point])])
    hours_file().write_text(json.dumps(dict(days=days)))
    s.set("today", dict(day=day, at=stamp(now), closed=late(now), modes=out))
    s.commit()
    same = [q for q, x in prices.got.items() if x and q in today.close and str(x["at"].date()) == day]
    agree = sum(abs(prices.got[q]["before"] - today.close[q]) < .006 for q in same)
    say(f"Looked at {now:%H:%M} New York time: prices for {sum(map(bool, prices.got.values()))} of {len(prices.got)}. Yesterday's close is the same in both sources for {agree} of {len(same)}. {len(points(day))} point(s) today.")
    return None


def visit(s, cfg, now, source, say=print):
    """One visit to the market. Returns (the reason if nothing happened, what traded)."""
    now = now.astimezone(cal.ET)
    why = closed(s, now, cfg) or source.ready()
    if why:
        return why, []
    prices, today = Prices(source, now, cfg), Day(s, now.date())
    got = trade(s, cfg, now, prices, today, say)
    return look(s, cfg, now, prices, today, say), got
