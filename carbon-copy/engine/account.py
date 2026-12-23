"""The practice accounts. Two accounts that never share money: long (the Rider's half and the analysts' half) and short.

Money sits in stocks, in the S&P 500 fund, or in cash. Orders are written down first and filled at the next trading day's
average price, plus or minus the cost of trading. Everything here is plain arithmetic on a dictionary that is saved as JSON."""
import hashlib

import numpy as np

HALVES = {"long": ("rider", "analysts"), "short": ("short",)}
PICKERS = 200                      # random pickers that copy every trade with a random stock


def new_account(mode, start, share=0.5):
    names = HALVES[mode]
    parts = {"rider": share, "analysts": 1 - share, "short": 1.0}
    return dict(mode=mode, start=start, day=None, opened=None, bench=0.0, bench_div=0.0,
                halves={h: dict(cash=start * parts[h], fund=0.0, pos={}, index=100.0, best=1.0, peak=100.0, brake={}, last=start * parts[h])
                        for h in names},
                random=dict(value=[start] * PICKERS, twin={}), econ=0.0, best=1.0)


def sym_value(h, px):
    return sum(p["n"] * px[s] for s, p in h["pos"].items())


def half_value(h, px, spy):
    return h["cash"] + h["fund"] * spy + sym_value(h, px)


def value(acc, px, spy):
    return sum(half_value(h, px, spy) for h in acc["halves"].values())


def weights(acc, px, spy, half=None):
    """{symbol: weight of the whole account}, for one half or both together."""
    v = value(acc, px, spy)
    out = {}
    for k, h in acc["halves"].items():
        if half in (None, k):
            for s, p in h["pos"].items():
                out[s] = out.get(s, 0.0) + p["n"] * px[s] / v
    return out


def corporate(acc, orders, actions, px):
    """Splits, dividends, buyouts and delistings, before anything trades that day. px holds the last closes and is updated."""
    notes = []
    for sym, kind, x in actions:
        if sym == "SPY":
            for h in acc["halves"].values():
                if kind == "split":
                    h["fund"] *= x
                elif kind == "adjust":
                    h["fund"] *= x
                elif kind == "dividend":
                    h["fund"] *= 1 + x / px["SPY"]              # the fund's dividends go back into the fund
            if kind in ("split", "adjust"):
                acc["bench"] *= x
                px["SPY"] /= x
            elif kind == "dividend":
                acc["bench"] *= 1 + x / px["SPY"]
                px["SPY"] = px["SPY"] - x
            continue
        for h in acc["halves"].values():
            p = h["pos"].get(sym)
            if not p:
                continue
            if kind in ("split", "adjust"):
                p["n"] *= x
                if kind == "split":
                    p["paid"] /= x
                notes.append((sym, kind, x))
            elif kind == "dividend":
                h["cash"] += p["n"] * x
                p["income"] = p.get("income", 0.0) + p["n"] * x
                notes.append((sym, kind, x))
            elif kind == "gone":
                h["cash"] += p["n"] * x
                del h["pos"][sym]
                notes.append((sym, kind, x))
        if kind in ("split", "adjust") and sym in px:
            px[sym] /= x
        if kind == "dividend" and sym in px:
            px[sym] -= x
        for o in orders:
            if o["sym"] == sym and kind in ("split", "adjust"):
                o["ref"] /= x
                if o.get("skip"):
                    o["skip"] /= x
    return notes


def fill(acc, orders, plan, avg, last, cfg, day):
    """Fill what can be filled today. avg: today's average prices. last: the closes the orders were decided on.
    Returns a list of (order, status, price, dollars). Orders that can't trade stay open for a sell and lapse for a buy."""
    a = cfg["account"]
    cost, fcost, spy = a["cost_per_side"], a["fund_cost"], avg["SPY"]
    out = []
    price = {s: (avg[s] if avg.get(s) else last[s]) for h in acc["halves"].values() for s in h["pos"]}
    base = value(acc, {s: last[s] for s in price}, last["SPY"]) if acc["opened"] else acc["start"]
    first = acc["opened"] is None
    if first:
        acc["opened"], acc["bench"] = str(day), acc["start"] * (1 - fcost) / spy
    for o in [o for o in orders if o["side"] == "sell"]:
        h = acc["halves"][o["half"]]
        p = h["pos"].get(o["sym"])
        if p is None:
            out.append((o, "nothing to sell", None, 0.0))
            continue
        if not avg.get(o["sym"]):
            out.append((o, "open", None, 0.0))                    # it didn't trade today, so the sell waits
            continue
        n = p["n"] * o["part"]
        usd = n * avg[o["sym"]] * (1 - cost)
        if o.get("reason") in ("emergency", "brake"):            # this money goes into the fund at once, and doesn't wait for Saturday
            h["fund"] += usd * (1 - fcost) / spy
        else:
            h["cash"] += usd
        p["n"] -= n
        if o["part"] >= 1 - 1e-9:
            del h["pos"][o["sym"]]
        o["gain"] = avg[o["sym"]] * (1 - cost) / p["paid"] - 1
        o["fund_gain"] = spy / p["spy"] - 1
        out.append((o, "filled", avg[o["sym"]], usd))
    if plan.get("share") is not None and len(acc["halves"]) == 2:         # put the two halves back to their agreed parts
        r, an = acc["halves"]["rider"], acc["halves"]["analysts"]
        want = plan["share"] * value(acc, price, spy) - half_value(r, price, spy)
        give, take = (an, r) if want > 0 else (r, an)
        move = min(abs(want), give["cash"] + give["fund"] * spy)
        cash = min(move, give["cash"])
        give["cash"] -= cash
        take["cash"] += cash
        give["fund"] -= (move - cash) / spy
        take["fund"] += (move - cash) / spy
        sign = 1 if want > 0 else -1
        r["last"] += sign * move
        an["last"] -= sign * move
    for o in [o for o in orders if o["side"] == "buy"]:
        h = acc["halves"][o["half"]]
        now = o.get("timed")                                       # bought at a moment of its own, and the fund was sold for it at that same moment
        p, at = (now["price"], now["spy"]) if now else (avg.get(o["sym"]), spy)
        if not p:
            out.append((o, "not filled", None, 0.0))
            continue
        if o.get("skip") and p > o["skip"]:
            out.append((o, "above the skip price", p, 0.0))
            continue
        usd = min(o["weight"] * base, h["cash"] + h["fund"] * at * (1 - fcost))
        if usd < 1:
            out.append((o, "no money left", p, 0.0))
            continue
        if h["cash"] < usd:
            sold = min((usd - h["cash"]) / (1 - fcost), h["fund"] * at)      # sell just enough of the fund, its own cost included
            h["fund"] -= sold / at
            h["cash"] += sold * (1 - fcost)
        h["cash"] -= usd
        n = usd / (p * (1 + cost))
        q = h["pos"].get(o["sym"])
        if q:
            q["paid"] = (q["paid"] * q["n"] + usd) / (q["n"] + n)
            q["spy"] = (q["spy"] * q["n"] + at * n) / (q["n"] + n)
            q["n"] += n
        else:
            h["pos"][o["sym"]] = dict(n=n, paid=usd / n, spy=at, since=str(day), order=o["id"], why=o.get("why", []))
        out.append((o, "filled", p, usd))
    if plan or first:                                                      # what isn't picked goes to the fund, less the economy reader's cash
        for k, h in acc["halves"].items():
            keep = h["keep"] = plan.get("cash", {}).get(k, 0.0) * base
            move = h["cash"] - keep
            if move > 0:
                h["fund"] += move * (1 - fcost) / spy
                h["cash"] -= move
            elif move < 0:
                usd = min(-move, h["fund"] * spy)
                h["fund"] -= usd / spy
                h["cash"] += usd * (1 - fcost)
    return out


def _twins(sym, day, pool, mode):
    seed = int(hashlib.sha256(f"{mode}|{sym}|{day}".encode()).hexdigest()[:12], 16)
    return [int(x) for x in np.random.default_rng(seed).integers(0, len(pool), PICKERS)]


def mark(acc, before, avg, close, prev, cfg, day, pool):
    """End of day. `before` holds the weights at last night's close. Returns the day's record.
    The random pickers copy every trade with a random stock from `pool`: same sizes, same days, same costs."""
    spy = close["SPY"]
    px = {s: close.get(s) or prev[s] for h in acc["halves"].values() for s in h["pos"]}
    v = value(acc, px, spy)
    r = acc["random"]
    after = {}
    for h in acc["halves"].values():
        for s, p in h["pos"].items():
            after[s] = after.get(s, 0.0) + p["n"] * (avg.get(s) or px[s])
    total = sum(h["cash"] + h["fund"] * avg["SPY"] for h in acc["halves"].values()) + sum(after.values())
    after = {s: x / total for s, x in after.items()}
    cash_after = sum(h["cash"] for h in acc["halves"].values()) / total
    turn = sum(abs(after.get(s, 0) - before["w"].get(s, 0)) for s in set(after) | set(before["w"])) if before["w"] or after else 0.0
    vals = np.array(r["value"])
    legs = [(before["w"], before["cash"], prev, avg), (after, cash_after, avg, close)]
    for s in after:
        if s not in r["twin"] and pool:
            r["twin"][s] = [pool[i] for i in _twins(s, day, pool, acc["mode"])]
    for w, cash, a, b in legs:
        step = np.zeros(PICKERS)
        used = 0.0
        for s, x in w.items():
            twin = r["twin"].get(s)
            if twin:
                step += x * np.array([(b.get(q) or a.get(q) or 1) / (a.get(q) or b.get(q) or 1) - 1 if a.get(q) else 0.0 for q in twin])
                used += x
        step += max(0.0, 1 - used - cash) * (b["SPY"] / a["SPY"] - 1 if a.get("SPY") else 0.0)
        vals = vals * (1 + step)
    vals = vals * (1 - turn * cfg["account"]["cost_per_side"])
    r["value"] = [round(float(x), 6) for x in vals]
    r["twin"] = {s: t for s, t in r["twin"].items() if s in after}
    sides = {}
    for k, h in acc["halves"].items():
        now = half_value(h, px, spy)
        if h["last"] > 0:
            h["index"] *= now / h["last"]
        h["last"] = now
        sides[k] = round(h["index"], 6)
    econ = _econ(acc)
    if prev.get("SPY"):
        acc["econ"] += -before.get("econ", 0.0) * (spy / prev["SPY"] - 1)
    acc["day"] = str(day)
    bench = acc["bench"] * spy
    return dict(value=round(v, 4), bench=round(bench, 4), ai=round(100 * v / acc["start"], 6), fund=round(100 * bench / acc["start"], 6),
                sides=sides, random=round(100 * float(np.median(vals)) / acc["start"], 6), beats=round(float((vals < v).mean()), 4),
                cash=round(econ / v, 6), econ=round(acc["econ"], 4))


def _econ(acc):
    """The cash that the economy reader asked for. Dividends and other money on its way to the fund aren't its doing."""
    h = acc["halves"].get("analysts")
    return min(h["cash"], h.get("keep", 0.0)) if h else 0.0


def snapshot(acc, close):
    """The weights at tonight's close, needed tomorrow by the random pickers and the economy reader's own score."""
    px = {s: close[s] for h in acc["halves"].values() for s in h["pos"]}
    v = value(acc, px, close["SPY"])
    return dict(w=weights(acc, px, close["SPY"]), cash=sum(h["cash"] for h in acc["halves"].values()) / v,
                econ=_econ(acc))


# ---- brakes ------------------------------------------------------------------------------------------------
def brakes(acc, fund_index, cfg, n_day):
    """Check every brake after the close. n_day counts trading days since the account opened. Returns what just happened."""
    out = []
    for k, h in acc["halves"].items():
        rel = h["index"] / fund_index
        h["best"] = max(h["best"], rel) if not h["brake"].get("out") else h["best"]
        b = h["brake"]
        if k in ("rider", "short"):
            limit = cfg[k]["behind_sp500"]
            if not b.get("out") and rel < (1 - limit) * h["best"]:
                b.update(out=True, since=n_day)
                name = "The Rider's half" if k == "rider" else "Short-term mode"
                out.append(dict(half=k, sell_all=True, text=f"{name} fell {limit:.0%} behind the S&P 500 from its best point, so its money moved into the fund."))
            continue
        c = cfg["brakes"]
        if not b.get("half"):
            h["peak"] = max(h["peak"], h["index"])
            if h["index"] < (1 - c["drop_from_peak"]) * h["peak"]:
                b.update(half=True, pause_until=n_day + c["pause_days"], low=h["index"], pause=True)
                out.append(dict(half=k, sell_all=False, text=f"The analysts' half fell {c['drop_from_peak']:.0%} from its peak. No new buys for {c['pause_days']} trading days, then half sizes."))
        else:
            b["low"] = min(b["low"], h["index"])
            b["pause"] = n_day < b["pause_until"]
            if not b["pause"] and h["index"] >= b["low"] + .5 * (h["peak"] - b["low"]):
                for q in ("half", "pause", "pause_until", "low"):
                    b.pop(q, None)
                h["peak"] = h["index"]
        if not b.get("out") and rel < (1 - c["behind_sp500"]) * h["best"]:
            b.update(out=True, since=n_day)
            out.append(dict(half=k, sell_all=True, text=f"The analysts' half fell {c['behind_sp500']:.0%} behind the S&P 500 from its best point, so it sold its picks. It keeps predicting without trading."))
    return out


def back_in(acc, fund_index, cfg, n_day, trust):
    """The analysts may trade again after 6 months, if trust has been earned back."""
    h = acc["halves"].get("analysts")
    if h and h["brake"].get("out") and n_day - h["brake"]["since"] >= cfg["brakes"]["out_days"] and trust >= cfg["brakes"]["back_in_trust"]:
        h["brake"] = {}
        h["best"], h["peak"] = h["index"] / fund_index, h["index"]
        return True
    return False
