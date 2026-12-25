"""The third practice account: it does nothing but special offers, by the days and prices of the tested rules. So everybody can see whether those rules still work on real prices.

It has practice money of its own, and what isn't in an offer waits in the S&P 500 fund. Next to it runs the same money that only sits in that fund. One offer never gets more than `part` of its money. The owner
started it on December 25, 2026, and chose half. The two other accounts never put more than a tenth into one stock.

`step` is the last thing in a morning run, after the look at the SEC's new papers:
 1. It works through every trading day that became public since the last run: splits and dividends, the orders that were written down before that day, the money of offers that are over, the value at the close.
 2. It writes down the orders for the next day that hasn't opened yet, and for the day after it, so that one late run misses nothing. Each order carries the condition of the tested rule, and that is
    checked with prices from before its day. An order gets the day's average price, like in the tests.
Both go into the permanent record. Where the papers leave something open, the lowest amount that's possible counts, and the account says so."""
import json
from datetime import timedelta

from . import VERSION, cal, ledger, special

NEAR = 3                                                                 # both prices of a swap have to be from the same day, and at most so many trading days old
TERMS = ("kind", "sym", "new", "per", "dollar", "limit", "ratio")        # what an order for a swap has to know


def fresh(c, first):
    return dict(start=c["start"], opens=str(first), opened=None, last=None, spy=None, fund=0.0, bench=0.0, pos={}, orders=[], did=[], marks=[])


# ---- prices -------------------------------------------------------------------------------------------------------
def bars(s, day, syms):
    """{symbol: (the day's average price, the closing price)}. The main price service wins over the backup."""
    return {sym: (avg, c) for sym, avg, c in s.rows("SELECT sym, COALESCE(vw, (o + h + l + c) / 4, c), c FROM prices WHERE day=? AND c IS NOT NULL AND sym IN (SELECT value FROM json_each(?)) "
                                                     "ORDER BY src!='backup'", (str(day), json.dumps(sorted(syms))))}


def last(s, sym, day):
    """The newest closing price up to a day."""
    r = s.rows("SELECT c FROM prices WHERE sym=? AND day<=? AND c IS NOT NULL ORDER BY day DESC, src='backup' LIMIT 1", (sym, str(day)))
    return r[0][0] if r else None


def gives(s, o, day):
    """What a swap brings for each dollar, by the last closing prices before a day."""
    for _ in range(NEAR):
        day = cal.prev_day(day)
        x = bars(s, day, {o["sym"], o["new"]})
        if len(x) == 2:
            return (special.value(o, x[o["sym"]][1], x[o["new"]][1]) or [None])[0]


# ---- one offer that it takes part in ------------------------------------------------------------------------------
def ending(o):
    return str(special.last_day(o, o["end"]))


def terms(p):
    """The least and the most that one of its shares can bring. After a split, the older papers still name the price of an old share."""
    o, (low, high) = p["offer"], special.fair(p["offer"])
    told = (o.get("repriced") or [[o["filed"]]])[-1][0]
    for day, x in p["split"]:
        if day > told:
            low, high = low / x, high / x
    return low, high


def brings(s, o):
    """How many shares can be sold after a swap, for each old one. Until the papers name the final number, it's worked out from the closing prices of the last day."""
    n = o["ratio"]
    if not n and o["dollar"] and (a := last(s, o["sym"], ending(o))) and (b := last(s, o["new"], ending(o))):
        n = min(o["limit"], o["dollar"] * a / (b * o["per"]))
    return n and n * o["per"]


def worth(s, p, day):
    """What it's worth at the close of a day. After the end, that's the money or the new shares that are on their way."""
    o, price = p["offer"], last(s, p["sym"], day) or p["price"]
    if day > ending(o) and not o["off"]:
        if p["kind"] == "swap":
            n, new = brings(s, o), last(s, o["new"], day)
            price = n * new if n and new else price
        else:
            low, high = terms(p)
            price = o.get("paid") or min(max(price, low), high)
    return p["n"] * price + p["income"]


# ---- one trading day ----------------------------------------------------------------------------------------------
def one_day(s, cfg, a, d, known):
    """Works through one trading day in the order in which things really happen. Returns what was done."""
    c, q, cost, fcost, did = cfg["offers"], cfg["special"], cfg["account"]["cost_per_side"], cfg["account"]["fund_cost"], []
    syms = {"SPY"} | {x["sym"] for x in a["orders"]} | {p["sym"] for p in a["pos"].values()}
    bar = bars(s, d, syms)
    avg, close = bar["SPY"]

    def leave(i, usd, spy, what, **more):
        """An offer is over for this account. Its money goes back into the fund. `fund` is what the same money would have made there."""
        p = a["pos"].pop(i)
        usd += p["income"]
        a["fund"] += usd * (1 - fcost) / spy
        did.append(dict(day=d, id=i, name=p["name"], sym=p["sym"], what=what, put=round(p["usd"], 2), usd=round(usd, 2), gain=round(usd / p["usd"] - 1, 6), fund=round(p["twin"] * spy / p["usd"] - 1, 6), **more))

    for sym, kind, x in s.rows("SELECT sym, kind, value FROM actions WHERE day=? AND sym IN (SELECT value FROM json_each(?)) ORDER BY sym, kind", (d, json.dumps(sorted(syms)))):
        split = kind in ("split", "adjust")
        if sym == "SPY" and a["spy"]:                                    # the fund's dividends go back into the fund
            grow = x if split else 1 + x / a["spy"]
            a["fund"], a["bench"] = a["fund"] * grow, a["bench"] * grow
            for p in a["pos"].values():
                p["twin"] *= grow
        for p in a["pos"].values():
            if p["sym"] == sym and (p["offer"]["off"] or d <= ending(p["offer"])):      # after the end, the shares belong to the company
                if split:
                    p["n"] *= x
                    p["split"].append([d, x])
                else:
                    p["income"] += p["n"] * x                            # it waits here until the offer is over
    if not a["opened"]:
        a["opened"], a["fund"], a["bench"] = d, *(a["start"] * (1 - fcost) / avg,) * 2

    for x in sorted((x for x in a["orders"] if x["day"] <= d), key=lambda x: (x["side"] == "buy", x["day"])):       # sales first, because their money can pay for a purchase
        a["orders"].remove(x)
        i, price, p = x["id"], (bar.get(x["sym"]) or (None,))[0], a["pos"].get(x["id"])
        if x["side"] == "buy":
            if p or i not in known:
                continue
            each, free = (price or 0) * (1 + cost), a["fund"] * avg * (1 - fcost)
            n = min(c["shares"], int(min(x["usd"], free) / each)) if price else 0
            get = gives(s, x["terms"], d) if x["least"] else None
            why = ("no price" if x["day"] != d or not price or x["least"] and not get else "too cheap" if price < cfg["universe"]["min_price"] else "too expensive" if x["most"] and price > x["most"]
                   else "not worth it" if x["least"] and get < x["least"] else "too big" if n < 1 else None)                             # too big: not even one share fits into its part
            did.append(dict(day=d, id=i, name=x["name"], sym=x["sym"], what="left out" if why else "bought", why=why, price=price, n=0 if why else n, usd=0. if why else round(n * each, 2), most=x["most"]))
            if not why:
                twin = n * each / (1 - fcost) / avg                      # the shares of the fund that were sold for it
                a["fund"] -= twin
                a["pos"][i] = dict(id=i, name=x["name"], sym=x["sym"], kind=x["kind"], n=n, price=price, usd=n * each, since=d, twin=twin, income=0., split=[], offer=known[i])
        elif p:
            o = p["offer"]
            if x["above"] and (last(s, x["sym"], cal.prev_day(x["day"])) or 0) <= x["above"] or x["under"] and (gives(s, o, x["day"]) or 1) >= x["under"]:
                p["looked"] = ending(o)                                  # the condition isn't met, so it takes part in the offer
                continue
            n = p["n"] * (brings(s, o) or 0) if x["new"] else p["n"]
            if price is None and cal.days_between(p.setdefault("tried", d), d) >= cfg["account"]["gone_days"]:
                price = last(s, x["sym"], d)                             # it doesn't trade any more, so its last price has to do
            if price is None or not n:
                a["orders"].append(x | dict(day=str(cal.next_day(d)), above=None, under=None))       # a sale waits for the next price
                continue
            leave(i, n * price * (1 - cost), avg, "sold", why=x["why"], price=price, n=round(n, 4), of=x["sym"])

    for i, p in list(a["pos"].items()):                                  # the money of offers that are over
        o, end = p["offer"], cal.as_date(ending(p["offer"]))
        if p["kind"] != "swap" and not o["off"] and d >= str(cal.add_days(end, q["back_days"])) and (o.get("paid") or d > str(end + timedelta(q["after_days"]))):
            each = o.get("paid") or terms(p)[0]
            leave(i, p["n"] * each, close, "paid", price=each, n=p["n"], sure=bool(o.get("paid")))
    a["last"], a["spy"] = d, close
    a["marks"].append([d, round(a["fund"] * close + sum(worth(s, p, d) for p in a["pos"].values()), 2), round(a["bench"] * close, 2)])
    return did


# ---- the orders ---------------------------------------------------------------------------------------------------
def orders(s, cfg, a, known, first, at):
    """What it wants to do on the next trading day that hasn't opened yet, and on the one after it. Orders for days that have opened stay as they were written."""
    c, q, soon = cfg["offers"], cfg["special"], (str(first), str(cal.next_day(first)))
    out = [x for x in a["orders"] if x["day"] < soon[0]]
    money, waiting = a["marks"][-1][1] if a["marks"] else a["start"], {x["id"] for x in out}

    def add(side, day, x, sym, **more):
        day = max(str(day), soon[0])                                     # a sale that was missed is done as soon as possible. A buy isn't: its day is one of these two, or it's too late
        if day <= soon[1]:
            out.append(dict(side=side, day=day, id=x["id"], name=x["name"], kind=x["kind"], sym=sym, at=at, usd=None, price=None, most=None, least=None, above=None, under=None, new=False, why=None, terms=None) | more)

    for i, p in a["pos"].items():
        o, end = p["offer"], ending(p["offer"])
        if i in waiting:                                                 # what was ordered for a day that has opened comes first
            continue
        if o["off"]:
            add("sell", soon[0], p, p["sym"], why="called off")
        elif p["kind"] == "swap" and end < soon[0]:
            add("sell", cal.add_days(end, q["sell_days"]), p, o["new"], why="swapped", new=True)
        elif p["kind"] == "swap" and p.get("looked") != end:
            add("sell", end, p, p["sym"], why="gives too little", under=1.)
        elif p["kind"] != "swap" and end >= soon[0] and p.get("looked") != end:
            add("sell", cal.add_days(end, 1 - q["look_days"]), p, p["sym"], why="the market pays more", above=terms(p)[1])
    for i, o in known.items():
        if not c["on"] or i in a["pos"] or i in waiting or o["off"] or o.get("tax") or not o["end"] or not o["first"] or (day := special.buying(o, q)) not in soon:
            continue
        who, price = dict(id=i, kind=o["kind"], name=special.called(s, o["sym"], o["company"])), last(s, o["sym"], s.get("last_day"))
        if o["kind"] == "swap" and o["new"]:
            add("buy", day, who, o["sym"], usd=round(c["part"] * money, 2), price=price, least=1 + q["least"], terms={k: o.get(k) for k in TERMS})
        elif o["kind"] in special.MONEY and special.fair(o)[0] and price and not o.get("many") and not special.odd(o, price, q):        # the page says about all others that they need a look
            add("buy", day, who, o["sym"], usd=round(c["part"] * money, 2), price=price, most=special.dearest(o, cfg))
    return out


# ---- the morning's work -------------------------------------------------------------------------------------------
def step(s, cfg, now, say=print):
    """Returns whether something went into the permanent record."""
    c, a, first = cfg["offers"], s.get("offers"), cal.fill_day(now)
    if s.get("paused") or not (a or c["on"]) or not s.get("last_day"):
        return False
    new, a = not a, a or fresh(c, first)
    known = {i: o for i, o in ((s.get("special") or {}).get("offers") or {}).items() if o["filed"] <= str(now.date())}
    for i, p in a["pos"].items():
        o = known.get(i)
        if o and o["end"] and (o["kind"] == "swap" or special.fair(o)[0]):
            p["offer"] = o                                               # what its papers say by now
    before, did, values = json.dumps([{k: v for k, v in x.items() if k != "at"} for x in a["orders"]]), [], {}
    for (d,) in s.rows("SELECT DISTINCT day FROM prices WHERE sym='SPY' AND c IS NOT NULL AND day>=? AND day>? AND day<=? ORDER BY day", (a["opens"], a["last"] or "", s.get("last_day"))):
        did += one_day(s, cfg, a, d, known)
        values[d] = a["marks"][-1][1:]
    a["orders"] = orders(s, cfg, a, known, first, now.strftime("%Y-%m-%dT%H:%M:%S"))
    if not new and not values and before == json.dumps([{k: v for k, v in x.items() if k != "at"} for x in a["orders"]]):
        return False
    a["did"] += did
    s.set("offers", a)
    ledger.append(s, now.date(), dict(offers=dict(made_at=now.strftime("%Y-%m-%dT%H:%M:%S"), version=VERSION, opens=a["opens"], start=a["start"], part=c["part"], did=did, values=values, orders=a["orders"],
                                                  holds={i: dict(n=p["n"], sym=p["sym"], usd=round(p["usd"], 2)) for i, p in a["pos"].items()})))
    say(f"The practice account for special offers: " + (f"${a['marks'][-1][1]:,.2f}, the same money in the fund ${a['marks'][-1][2]:,.2f}." if a["marks"] else f"it starts on {a['opens']} with ${a['start']:,}.")
        + f" {len(did)} done, {len(a['orders'])} ordered.")
    return True


def show(s, cfg):
    """What the app shows of it."""
    c, a = cfg["offers"], s.get("offers")
    if not a:
        return None
    holds = [dict({k: p[k] for k in ("id", "name", "sym", "kind", "n", "price", "since")}, usd=round(p["usd"], 2), now=round(worth(s, p, a["last"]), 2), end=ending(p["offer"]), over=a["last"] > ending(p["offer"])) for p in a["pos"].values()]
    return dict(on=c["on"], start=a["start"], part=c["part"], shares=c["shares"], opens=a["opens"], opened=a["opened"], marks=a["marks"], holds=holds, did=a["did"],
                orders=[{k: x[k] for k in ("side", "id", "name", "sym", "kind", "day", "usd", "price", "most", "least", "above", "under", "why")} for x in a["orders"]])
