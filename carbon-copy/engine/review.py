"""Sorts the mistakes and writes the monthly report. It suggests things to look at, and never changes a rule."""
import json
from collections import Counter

import numpy as np

from . import learn


def note_loss(store, o, day):
    """Remember a trade that ended behind the S&P 500 fund. It is tagged once a month."""
    store.put("mistakes", [dict(order_id=o["id"], sym=o["sym"], tag=None, detail=json.dumps(dict(mode=o["mode"], half=o["half"], sold=day, gain=o["gain"], fund_gain=o["fund_gain"])), at=day)])


def facts(store, m, r):
    """The numbers that the mistake rules need for one losing trade."""
    d = json.loads(r["detail"])
    buy = store.dicts("SELECT * FROM orders WHERE sym=? AND mode=? AND sleeve=? AND side='buy' AND status='filled' AND fill_day<=? ORDER BY fill_day DESC LIMIT 1", (r["sym"], d["mode"], d["half"], d["sold"]))
    i = m.at.get(r["sym"])
    if not buy or i is None:
        return None
    o = json.loads(buy[0]["body"])
    a, b = m.index(o["filled"]), m.index(d["sold"])
    if a < 63 or b <= a:
        return None
    ret = np.diff(np.log(m.f[a - 63:b + 1, i]))
    wig = float(np.nanstd(ret[:62])) or .02
    same = (m.sector == m.sector[i]) & np.isfinite(m.f[a]) & np.isfinite(m.f[b]) if m.sector[i] >= 0 else np.zeros(len(m.syms), bool)
    peers = float(np.nanmedian(m.f[b, same] / m.f[a, same] - 1)) if same.sum() >= 5 else d["fund_gain"]
    move = lambda x, y: float(m.f[y, i] / m.f[x, i] - 1)
    shock = False
    days = [str(x) for x in m.days]
    news = {s[0][:10] for s in store.rows("SELECT public_at FROM stories WHERE sym=?", (r["sym"],))}
    for t in range(a + 1, b + 1):
        if m.f[t, i] / m.f[t - 1, i] - 1 < -3 * wig and news & set(days[max(0, t - 2):t + 1]):
            shock = True
    changed = False
    if o.get("top"):
        for p in store.dicts("SELECT blob FROM predictions WHERE day>? AND day<=? ORDER BY day", (o["data_day"], days[min(a + 21, len(days) - 1)])):
            x = learn.unpack(p["blob"])
            k = np.where(x["syms"] == r["sym"])[0]
            if len(k) and x["by"][list(x["analysts"]).index(o["top"]), k[0]] < 0:
                changed = True
    h = lambda n: float(m.f[a + n, i] / m.f[a, i] - m.spy[a + n] / m.spy[a]) if a + n < len(m.days) else None
    return dict(loss=min(d["gain"], 0.0), shared=min(peers, d["fund_gain"], 0.0), news_shock=shock, run_up=move(a - 10, a) / (wig * np.sqrt(10)), changed_mind=changed,
                after_3m=h(63), after_12m=h(252), wiggle=wig * np.sqrt(b - a))


def monthly(store, cfg, m, grades, trust, now):
    """Count the tags and suggest at most three things to look at."""
    for r in store.dicts("SELECT * FROM mistakes"):
        f = facts(store, m, r)
        if f:
            tag = learn.tag_trade(f)
            d = json.loads(r["detail"])
            d["facts"] = {k: (round(x, 4) if isinstance(x, float) else x) for k, x in f.items()}
            store.db.execute("UPDATE mistakes SET tag=?, detail=? WHERE order_id=?", (tag, json.dumps(d), r["order_id"]))
    tags = Counter(r[0] for r in store.rows("SELECT tag FROM mistakes WHERE tag IS NOT NULL"))
    n = sum(tags.values())
    look = []
    least = cfg["learning"]["min_examples"]
    if n < least:
        look.append(f"Only {n} losing trades so far. No rule should change before there are {least}.")
    else:
        for k, c in tags.most_common(3):
            if k not in ("luck", "whole") and c >= least:
                look.append(f"{learn.TAGS[k]} explains {c} of {n} losing trades.")
        if tags.get("luck", 0) > n / 2:
            look.append("Most losses were normal bad luck. Reacting to those would make the AI worse.")
    t = trust[cfg["decisions"]["main_horizon"]]
    if t["days"]:
        look.append(f"Trust is {t['trust']:.3f} after {t['days']} graded days." + (" That is still mostly the starting guess." if t["days"] < 252 else ""))
    return dict(at=str(now.date()), tags=dict(tags), losing=n, look=look[:3], skeptic=skeptic_record(store, m))


def skeptic_record(store, m, h=63):
    """Did each skeptic rule help? For every rule: how often it fired, and what those stocks then did beyond the fund."""
    from . import answers
    by = {}
    for (detail,) in store.rows("SELECT detail FROM research WHERE status='skeptic'"):
        d = json.loads(detail)
        t, i = m.index(d["day"]), m.at.get(d["sym"])
        y = answers.forward(m, t, h) if i is not None and t >= 0 and str(m.days[t]) == d["day"] else None
        for n in d["notes"]:
            r = by.setdefault(n["rule"], dict(rule=n["rule"], fired=0, graded=0, total=0.0))
            r["fired"] += 1
            if y is not None and np.isfinite(y[i]):
                r["graded"] += 1
                r["total"] += float(y[i])
    return [dict(rule=r["rule"], fired=r["fired"], graded=r["graded"], after=r["total"] / r["graded"] if r["graded"] else None) for r in by.values()]
