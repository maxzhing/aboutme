"""Collects everything the app shows into one dictionary. It only reads. Nothing about the owner is in here: no budget, no copied trades."""
import json
from collections import Counter, defaultdict
from datetime import timedelta

import numpy as np

from . import VERSION, analysts, cal, config, daytime, ideas, ipos, learn, load, offers, special, themes
from .book import OLD_BOOK, PEOPLE_DAYS
from .text import readable
from .sources import EVERY

KEEP = 500                         # trading days of tickets and prices to carry


def build(store, cfg, now, demo=False):
    s = store
    marks = {k: [json.loads(r[0]) | {"day": r[1]} for r in s.rows("SELECT body, day FROM marks WHERE mode=? ORDER BY day", (k,))] for k in ("long", "short")}
    accs = s.get("accounts") or {}
    orders = [json.loads(r[0]) for r in s.rows("SELECT body FROM orders ORDER BY decided_at, id")]
    status = dict(s.get("status") or dict(state="no_data"))
    status["data_day"] = status.get("data_day") or s.get("last_day")       # also when it stopped itself: the page still has to open, and to say which day its prices are from
    since = str(cal.add_days(now.date(), -KEEP))
    tick = {k: tickets([o for o in orders if o["mode"] == k and o["data_day"] >= since], cfg) for k in ("long", "short")}
    held = {q for a in accs.values() for h in a["halves"].values() for q in h["pos"]}
    syms = sorted({t["sym"] for k in tick for t in tick[k]} | held)
    trust = s.get("trust") or {str(h): x for h, x in learn.trust([], cfg).items()}
    brain = config.brain()
    main = str(cfg["decisions"]["main_horizon"])
    return dict(
        v=1, demo=demo, made_at=now.isoformat(timespec="seconds"), version=VERSION, status=status, loading=s.get("loading"), paused=bool(s.get("paused")),
        closed=[str(d) for y in range(now.year - 2, now.year + 2) for d in sorted(cal.holidays(y))],
        half=[str(d) for d in cal.range_days(now.date() - timedelta(30), now.date() + timedelta(420)) if cal.half_day(d)],
        limits=dict(start=cfg["account"]["practice_start"], practice_days=cfg["decisions"]["practice_days"], stale=cfg["decisions"]["stale_days"], rounds=cfg["short"]["rounds"],
                    slots=cfg["short"]["industries"] + cfg["short"]["winners"], position=cfg["account"]["max_position"], theme=cfg["account"]["max_theme"], sector=cfg["account"]["max_sector"],
                    min_price=cfg["universe"]["min_price"], x_usd=cfg["paid"]["x_monthly_usd"]),
        modes={k: mode(s, cfg, k, accs.get(k), marks[k], tick[k]) for k in ("long", "short")},
        prices=prices(s, syms, since), normal={h: [brain["normal_odds"][h]["buy"], brain["normal_odds"][h]["hold"], brain["normal_odds"][h]["sell"]] for h in ("21", "63", "252")},
        odds={k: brain["odds_by_time"][k] for k in ("short", "long")}, exams=exams(), names=analysts.NAMES,
        ideas=s.get("ideas"), booms=booms(s), warnings=s.get("warnings") or [], report=report(s, cfg, trust[main], marks), health=health(s, cfg, demo), work=work(s), today=today(s, status), hours=hours(marks), decided=dict(week=s.get("last_week"), month=s.get("last_month")), ipos=ipos.build(s, cfg, now), offers=special.build(s, cfg, now) | dict(own=offers.show(s, cfg)), events=(s.get("events") or [])[-25:][::-1])


def exams():
    d = json.loads((config.ROOT / "engine" / "exams.json").read_text())
    trained = config.brain().get("exams")
    return d | ({"trained": trained} if trained else {})


# ---- tickets ------------------------------------------------------------------------------------------------
def tickets(orders, cfg):
    """One ticket per stock and decision. When the two halves want opposite things, only the difference is worth copying."""
    groups = defaultdict(list)
    for o in orders:
        groups[(o["decided_at"], o["sym"])].append(o)
    out = []
    for (at, sym), g in groups.items():
        o = g[0]
        net = sum(x["weight"] * (1 if x["side"] == "buy" else -1) for x in g)
        total = max(x.get("total", 0.0) for x in g)
        both = len({x["side"] for x in g}) == 2
        if both and abs(net) < cfg["rider"]["min_change"]:
            continue                                               # the halves swapped the stock between them
        side = "buy" if net > 0 else "sell"
        lead = max((x for x in g if x["side"] == side), key=lambda x: x["weight"])
        part = 1.0 if not total or -net >= total - 1e-4 else round(-net / total, 4)
        done = [x for x in g if x["side"] == side]
        t = dict(id=f"{o['mode']}|{o['data_day']}|{sym}{'|live' if o.get('live') else ''}", mode=o["mode"], sym=sym, name=o["name"], side=side, who=sorted({x["half"] for x in done}), w=round(abs(net), 6),
                 usd=round(abs(net) * o["account"], 2), account=o["account"], ref=o["ref"], day=o["data_day"], at=at, fill=o["fill_day"], reason=lead.get("reason"),
                 why=[y for x in done for y in x["why"]][:4], worry=list(dict.fromkeys(y for x in done for y in x["worry"]))[:3], odds=lead.get("odds"), facts=lead.get("facts", []),
                 ai=outcome(done))
        if side == "buy":
            t["skip"] = max((x.get("skip") or 0) for x in done)
            sure = [x["sure"] for x in done if x.get("sure") is not None]
            if sure:
                t["sure"] = max(sure)
        else:
            t["part"] = part
        out.append(t)
    return out


def outcome(done):
    """What happened to the practice order itself."""
    st = [x["status"] for x in done]
    now = next((x["timed"] for x in done if x.get("timed") and x["status"] in ("open", "filled")), None)
    left = next((x for x in done if x.get("lapsed") and x["status"] == "open"), None)
    if left and not now:
        return dict(status=left["lapsed"], price=left.get("saw"))
    if "open" in st:
        return dict(status="open", **(dict(price=now["price"], at=now["at"]) if now else {}))
    f = next((x for x in done if x["status"] == "filled"), None)
    return dict(status="filled", price=round(f["price"], 4), day=f["filled"], **(dict(at=now["at"]) if now else {})) if f else dict(status=st[0], price=done[0].get("price"))


# ---- one mode -----------------------------------------------------------------------------------------------
def drop(x):
    x = np.asarray(x, float)
    return round(float((1 - x / np.maximum.accumulate(x)).max()), 4) if len(x) else None


def mode(s, cfg, k, acc, marks, tick):
    out = dict(tickets=tick, opened=None, days=0, days_line=[r["day"] for r in marks], ai=[round(r["ai"], 2) for r in marks], fund=[round(r["fund"], 2) for r in marks],
               random=[round(r["random"], 2) for r in marks], halves={h: [round(r["sides"][h], 2) for r in marks] for h in (marks[-1]["sides"] if marks else {})}, holdings=[], fund_part=1.0, cash_part=0.0,
               brakes=[], list=s.get(f"list:{k}"), sold=sold(s, k))
    if not marks or not acc:
        return out
    last = marks[-1]
    px = dict(s.rows("SELECT sym, c FROM prices WHERE day=? AND src!='backup'", (last["day"],))) or dict(s.rows("SELECT sym, c FROM prices WHERE day=?", (last["day"],)))
    quotes = {q: x["c"] for q, x in (s.get("quotes") or {}).items()}
    px = {**px, **quotes}
    v = last["value"]
    names = {r[0]: r[1] for r in s.rows("SELECT sym, name FROM companies")}
    for h, half in acc["halves"].items():
        for q, p in half["pos"].items():
            c = px.get(q, p["paid"])
            worth = p["n"] * c
            out["holdings"].append(dict(sym=q, name=names.get(q) or q, half=h, w=round(worth / v, 4), usd=round(worth, 2), paid=round(p["paid"], 2), last=round(c, 2), since=p["since"],
                                        gain=round((c + p.get("income", 0) / p["n"]) / p["paid"] - 1, 4), put=round(p["n"] * p["paid"], 2), made=round(p["n"] * (c - p["paid"]) + p.get("income", 0), 2), fund_gain=round(px["SPY"] / p["spy"] - 1, 4) if px.get("SPY") else None,
                                        fund_made=round(p["n"] * p["paid"] * (px["SPY"] / p["spy"] - 1) + p.get("fund_income", 0), 2) if px.get("SPY") else None, why=p.get("why", [])))
        b = half["brake"]
        if b.get("out"):
            out["brakes"].append(dict(half=h, kind="out", text=f"{NAMES[h]} fell too far behind the S&P 500, so {'its' if h != 'analysts' else 'their'} money is in the fund."
                                      + (f" {'It' if h != 'analysts' else 'They'} can trade again after {cfg['brakes']['out_days'] - max(0, acc['days'] - b['since'])} more trading days, if trust is earned back." if h == "analysts"
                                         and acc["days"] - b["since"] < cfg["brakes"]["out_days"] else " Trust has to be earned back first." if h == "analysts" else " It stays there until you turn it back on with carbon resume.")))
        elif b.get("pause"):
            out["brakes"].append(dict(half=h, kind="pause", text=f"The analysts' half fell {cfg['brakes']['drop_from_peak']:.0%} from its peak. No new buys for {max(1, b['pause_until'] - acc['days'])} more trading days."))
        elif b.get("half"):
            out["brakes"].append(dict(half=h, kind="half", text="The analysts trade at half size until half of their loss is recovered."))
    cash = sum(h["cash"] for h in acc["halves"].values()) / v
    stocks = sum(h["w"] for h in out["holdings"])
    out.update(opened=acc["opened"], days=acc.get("days", 0), value=round(v, 2), bench=round(last["bench"], 2), holdings=sorted(out["holdings"], key=lambda x: -x["w"]), cash_part=round(cash, 4),
               fund_part=round(max(0.0, 1 - cash - stocks), 4), beats=last["beats"], econ=last["econ"], share=last.get("share"),
               drops=dict(ai=drop(out["ai"]), fund=drop(out["fund"])))
    return out


def sold(s, k):
    """The stocks it sold completely, and how many of them had done better than the fund by then."""
    x = [json.loads(b) for (b,) in s.rows("SELECT body FROM orders WHERE mode=? AND side='sell' AND status='filled'", (k,))]
    x = [o for o in x if o.get("gain") is not None and o["part"] >= 1 - 1e-9]
    return dict(n=len(x), won=sum(o["gain"] > o["fund_gain"] for o in x))


NAMES = {"rider": "The Rider's half", "analysts": "The analysts' half", "short": "Short term"}


def prices(s, syms, since):
    """Daily closes of every stock with a ticket, so the app can value what was copied, on this device only."""
    want = syms + ["SPY"]
    marks = ",".join("?" * len(want))
    rows = s.rows(f"SELECT day, sym, c, src FROM prices WHERE day>=? AND sym IN ({marks}) ORDER BY src='backup' DESC, day", (since, *want))
    days = sorted({r[0] for r in rows})
    at = {d: i for i, d in enumerate(days)}
    c = {q: [None] * len(days) for q in want}
    for d, q, x, _ in rows:
        c[q][at[d]] = round(x, 2)
    if not any(x is not None for x in c["SPY"]):                          # without a Massive key the fund comes from its own series
        for d, x in s.rows("SELECT day, value FROM series WHERE name='SPY_TR' AND day>=?", (since,)):
            if d in at:
                c["SPY"][at[d]] = round(x, 2)
    acts = [list(r) for r in s.rows(f"SELECT sym, day, kind, value FROM actions WHERE day>=? AND sym IN ({marks}) ORDER BY day", (since, *want))]
    # Only the days a stock is priced on: start index, then values.
    out = {}
    for q, line in c.items():
        first = next((i for i, x in enumerate(line) if x is not None), None)
        if first is not None:
            out[q] = [first, line[first:]]
    return dict(days=days, c=out, acts=acts)


# ---- booms, report card, sources ------------------------------------------------------------------------------
def booms(s):
    month = s.rows("SELECT MAX(month) FROM themes")[0][0]
    info = {t["name"]: t for t in themes.load()}
    parts = load.theme_parts(s)
    names = dict(s.rows("SELECT sym, name FROM companies"))
    out = []
    now = {r["name"]: r for r in s.dicts("SELECT * FROM themes WHERE month=?", (month,))} if month else {}
    for k in info:
        r = now.get(k)
        e = json.loads(r["evidence"]) if r else {}
        past = [list(x) for x in s.rows("SELECT month, stage FROM themes WHERE name=? ORDER BY month DESC LIMIT 12", (k,))][::-1]
        out.append(dict(name=k, stage=r["stage"] if r else None, groups=e.get("groups", {}), evidence=[x["text"] for x in e.get("text", [])], past=past,
                        companies=[[q, names.get(q) or q, p] for q, p in sorted(parts.get(k, {}).items(), key=lambda x: -x[1])]))
    order = {"Building": 0, "Early": 1, "Crowded": 2, "Fading": 3, "Quiet": 4, None: 5}
    return dict(month=month, themes=sorted(out, key=lambda t: order[t["stage"]]), suggested=[x for x in s.get("suggested_themes") or [] if readable(x["phrase"].split())])


def report(s, cfg, t, marks):
    grades = s.dicts("SELECT day, ic, n, calibration, challenger FROM grades WHERE horizon=? AND late=0 ORDER BY day", (cfg["decisions"]["main_horizon"],))
    bins = defaultdict(lambda: [0, 0.0, 0])
    for g in grades:
        for lo, n, want, got in json.loads(g["calibration"] or "[]"):
            b = bins[lo]
            b[0], b[1], b[2] = b[0] + n, b[1] + want, b[2] + got
    mistakes = [dict(sym=r["sym"], tag=learn.TAGS.get(r["tag"]), at=r["at"], **{k: json.loads(r["detail"]).get(k) for k in ("mode", "half", "gain", "fund_gain")}) for r in s.dicts("SELECT * FROM mistakes ORDER BY at DESC LIMIT 40")]
    rep = s.get("report") or {}
    tries = Counter(r[0] for r in s.rows("SELECT status FROM research WHERE status!='skeptic'"))
    return dict(trust=round(t["trust"], 4), chance=round(t["chance"], 3), days=t["days"], ic=t["ic"], horizon=cfg["decisions"]["main_horizon"],
                predictions=s.rows("SELECT COUNT(*) FROM predictions")[0][0], late=s.rows("SELECT COUNT(*) FROM predictions WHERE late=1")[0][0],
                calibration=[[lo, n, round(want / n, 4), round(got / n, 4)] for lo, (n, want, got) in sorted(bins.items()) if n], votes=s.get("votes") or config.brain()["votes"],
                votes_line=s.get("votes_line") or [], mistakes=mistakes, tags={learn.TAGS.get(k, k): n for k, n in rep.get("tags", {}).items()}, losing=rep.get("losing", 0), look=rep.get("look", []), skeptic=rep.get("skeptic", []),
                econ=marks["long"][-1]["econ"] if marks["long"] else 0.0, challenger=s.get("challenger"), in_charge=s.get("in_charge") or "votes", research=dict(tries), found=found(s), at=rep.get("at"), times=times(s), guesses=guesses(s, cfg))


def guesses(s, cfg):
    """How often its best ideas really ended ahead of the fund, next to all stocks, and on which morning the first ones get checked."""
    first, rows, checks = s.rows("SELECT day, made_at FROM predictions WHERE late=0 ORDER BY day LIMIT 1"), s.get("checked") or [], []
    for h in sorted(learn.priors(cfg)):
        x = [r for r in rows if r["h"] == h]
        part = lambda a, b: round(sum(r[a] for r in x) / max(1, sum(r[b] for r in x)), 4) if x else None
        checks.append(dict(h=h, days=len(x), right=part("won", "n"), all=part("all_won", "all"), due=str(cal.add_days(first[0][0], h) + timedelta(1)) if first else None))
    return dict(top=ideas.TOP, first=first[0][1][:10] if first else None, checks=checks)


def times(s):
    """How good the moments were that it traded at, against the day's average price. Only real practice trades count."""
    out = {}
    for side in ("buy", "sell"):
        x = [e for (e,) in s.rows("SELECT json_extract(body, '$.edge') FROM orders WHERE side=? AND status='filled'", (side,)) if e is not None]
        out[side] = dict(n=len(x), edge=round(sum(x) / len(x), 6) if x else None)
    return out


def today(s, status):
    """What the newest visit to the market saw, until the morning run knows better."""
    x = s.get("today")
    return x if x and x["day"] > (status.get("data_day") or "") else None


def hours(marks):
    """The hourly graph of both accounts. `real` is what the closing prices of the next morning said the same accounts were worth."""
    out = {k: [] for k in marks}
    for d in daytime.hours()[-KEEP:]:
        for k in out:
            pts = [dict(m=p["m"], at=p["at"], end=p["closed"], **p[k]) for p in d["points"] if k in p]
            if pts:
                r = next((r for r in reversed(marks[k]) if r["day"] == d["day"]), None)
                out[k].append(dict(day=d["day"], length=d["length"], rough=bool(d.get("rough")), pts=pts, real=[round(r["value"], 2), round(r["bench"], 2)] if r else None))
    return out


def work(s):
    """What the newest run really did, counted from what it saved. Only counts, so it can go in a log."""
    r = s.dicts("SELECT day, made_at, late, blob FROM predictions ORDER BY day DESC LIMIT 1")
    if not r:
        return None
    day, p = r[0]["day"], learn.unpack(r[0]["blob"])
    ok = np.isfinite(p["score"])
    syms = [str(x) for x in p["syms"][ok]]
    back = lambda n: str(cal.add_days(day, -n))
    one = lambda sql, *a: s.rows(sql, a)[0][0] or 0
    ciks = dict(s.rows("SELECT sym, cik FROM companies"))
    books = {c for c, in s.rows("SELECT DISTINCT cik FROM facts")}
    wait = [json.loads(b) for b, in s.rows("SELECT body FROM orders WHERE status='open'")]
    return dict(
        day=day, at=r[0]["made_at"], late=bool(r[0]["late"]), looked=len(ok), scored=len(syms), data=round(float(p["data"][ok].mean()), 3) if syms else 0.0,
        analysts={str(a): round(float(np.isfinite(x[ok]).mean()), 3) if syms else 0.0 for a, x in zip(p["analysts"], p["by"])},
        books=sum(ciks.get(x) in books for x in syms), filings=one("SELECT COUNT(*) FROM filings WHERE read=1 AND public_at>=?", back(100)),
        insiders=one("SELECT COUNT(*) FROM insiders WHERE public_at>=?", back(100)), congress=one("SELECT COUNT(*) FROM people WHERE kind='congress' AND public_at>=?", back(PEOPLE_DAYS)),
        investors=one("SELECT COUNT(DISTINCT person) FROM people WHERE kind='investors' AND public_at>=?", back(OLD_BOOK)), stories=one("SELECT COUNT(*) FROM stories WHERE public_at>=?", back(30)),
        storied=one("SELECT COUNT(DISTINCT sym) FROM stories WHERE public_at>=?", back(30)), posts=one("SELECT SUM(posts) FROM crowd WHERE day>=?", back(2)),
        waiting={k: dict(buys=sum(o["side"] == "buy" for o in w), sells=sum(o["side"] == "sell" for o in w), usd=round(sum(o["usd"] for o in w if o["side"] == "buy")), most=round(max((o["usd"] for o in w), default=0)),
                         fill=min((o["fill_day"] for o in w), default=None)) for k in ("long", "short") for w in [[o for o in wait if o["mode"] == k]]})


def found(s):
    """Ideas that the machine found by itself and is still watching."""
    v = s.get("idea_votes") or {}
    return [dict(words=json.loads(r["detail"])["words"], why=r["reason"], votes=v.get(r["idea"], 0)) for r in s.dicts("SELECT * FROM research WHERE status IN ('shadow','votes') ORDER BY id")]


def health(s, cfg, demo):
    have = {r["source"]: r for r in s.dicts("SELECT * FROM health")}
    out = []
    for c in EVERY:
        r = have.get(c.name)
        status = "demo" if demo else r["status"] if r else "never"
        out.append(dict(name=c.label or c.name, used=c.used_for, status=status, note="Sample data" if demo else (r or {}).get("note") or "", ok=(r or {}).get("last_ok")))
    return out

