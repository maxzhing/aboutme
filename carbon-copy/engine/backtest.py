"""`carbon backtest`: replay real history through the live engine's own functions, one week at a time.

What happened next is only read by answers.py, after a decision is written. Results are always shown next to 1,000 random pickers,
the share of dead companies that is missing, and how many recipes were tried."""
import hashlib
import json

import numpy as np

from . import account, answers, cal, config, core, history, learn, picks, rider, short, skeptic
from .score import score_all

# How much of the S&P 500 has a price here, by year: the members of lab_members.py with a price, out of all companies in the reports of Vanguard's fund. The starter kit's own table said 69% for 2001,
# because its list had companies in it that joined years later.
COVER = dict(zip(range(2001, 2027), (.50, .53, .55, .56, .58, .60, .64, .67, .72, .75, .77, .81, .84, .86, .88, .92, .95, .97, .98, .99, .83, .85, .88, .90, .93, .97)))
TRIED_BEFORE = 25500                  # versions already tried on this history: the starter kit's 22,000 and the lab's 3,500
RULES = 7                             # goes up when the replay itself changes. 2: no price floor on old prices, because they are already split-adjusted. 3: the review's fixes. 5: the right list of S&P 500 companies (lab_members.py), and the company reports read again with it. 6: one-time gains don't count as a year's profit. 7: what a company is worth comes from the price that people paid, not from the one without later dividends
RIGHT_LIST = "2026-12-25T19:18"       # exams that began before this moment used the starter kit's list, which had companies in it years before they joined the S&P 500
PRICE_ONLY = ("trend", "stability", "candles")


def recipe(cfg, votes, only):
    """A fingerprint of everything that decides a result."""
    parts = {k: cfg[k] for k in ("account", "decisions", "rider", "short", "universe", "trust", "wiggle", "brakes", "economy", "skeptic")}
    return hashlib.sha256(json.dumps([RULES, parts, votes, only], sort_keys=True).encode()).hexdigest()[:16]


class Replay:
    """Both practice accounts on past prices."""

    def __init__(self, m, cfg, votes, only=PRICE_ONLY, pickers=1000, seed=0, use_brakes=True, learning=True, skill=None):
        self.m, self.cfg, self.only, self.P, self.brakes_on, self.learning = m, cfg, only, pickers, use_brakes, learning
        self.start_votes = {a: float(votes.get(a, 0)) for a in only} if only else {a: float(x) for a, x in votes.items()}
        total = sum(self.start_votes.values())
        self.v0 = {a: 100 * x / total for a, x in self.start_votes.items()}
        self.votes, self.share, self.r = dict(self.v0), cfg["rider"]["share"], np.random.default_rng(seed)
        self.trust = learn.trust([], cfg)
        self.acc = {k: account.new_account(k, cfg["account"]["practice_start"], self.share) for k in ("long", "short")}
        self.open, self.plan = {k: [] for k in self.acc}, {}
        self.rows, self.preds, self.grades, self.turns = {k: [] for k in self.acc}, [], [], {k: 0 for k in self.acc}
        self.rand = {k: np.full(pickers, 1.0) for k in self.acc}
        self.twin = {k: {} for k in self.acc}
        self.events = []

    def px(self, t):
        return {s: self.m.f[t, i] for i, s in enumerate(self.m.syms) if np.isfinite(self.m.f[t, i])} | {"SPY": self.m.spy[t]}

    def run(self, first, last):
        m, days = self.m, self.m.days
        a, b = m.index(first), m.index(last)
        started = False
        for t in range(a, b + 1):
            if started:
                self.day(t)
            d, nxt = cal.as_date(days[t]), cal.next_day(days[t])
            if nxt.isocalendar()[1] != d.isocalendar()[1] or t == a:                 # the last trading day of a week: Saturday's decision
                sat = cal.last_saturday(nxt)
                self.decide(t, monthly=sat.day <= 7 or not started)
                started = True
        return self

    def day(self, t):
        m, cfg = self.m, self.cfg
        avg = {s: x for s, x in zip(m.syms, m.avg[t]) if np.isfinite(x)} | {"SPY": m.spy_avg[t]}
        close, prev = self.px(t), self.px(t - 1)
        gone = cfg["account"]["gone_days"]
        for k, acc in self.acc.items():
            before = acc.get("snap") or dict(w={}, cash=1.0 if not acc["opened"] else 0.0, econ=0.0)
            dead = [(s, "gone", prev[s]) for h in acc["halves"].values() for s in h["pos"] if not m.live[t - gone + 1:t + 1, m.at[s]].any()]
            account.corporate(acc, self.open[k], sorted(set(dead)), prev)
            left = []
            plan = self.plan.pop(k, {})
            for o, status, p, usd in account.fill(acc, self.open[k], plan, avg, prev, cfg, m.days[t]):
                self.turns[k] += status == "filled"
                if status == "open":
                    left.append(o)
            self.open[k] = left
            row = account.mark(acc, before, avg, close, prev, cfg, m.days[t], [])
            self.pickers(k, acc, before, t, plan)
            acc["snap"] = account.snapshot(acc, close)
            acc["days"] = acc.get("days", 0) + 1
            row["day"] = str(m.days[t])
            self.rows[k].append(row)
            if self.brakes_on:
                for e in account.brakes(acc, row["fund"], cfg, acc["days"]):
                    self.events.append((str(m.days[t]), e["text"]))
                    if e["sell_all"]:
                        half = e["half"]
                        for s in list(acc["halves"][half]["pos"]):
                            self.open[k].append(self.order(k, half, s, "sell", 0, 1.0, t) | dict(reason="brake"))
                account.back_in(acc, row["fund"], cfg, acc["days"], self.trust[63]["trust"]) if k == "long" else None

    def pickers(self, k, acc, before, t, plan):
        """1,000 random pickers with the same stock list, sizes, holding times and costs as the AI."""
        m = self.m
        px = {s: m.avg[t, m.at[s]] if np.isfinite(m.avg[t, m.at[s]]) else m.f[t, m.at[s]] for h in acc["halves"].values() for s in h["pos"]}
        spa = m.spy_avg[t]
        total = account.value(acc, px, spa)
        after = account.weights(acc, px, spa)
        cash = sum(h["cash"] for h in acc["halves"].values()) / total
        for s in after:
            if s not in self.twin[k]:
                self.twin[k][s] = self.r.choice(self.pool, self.P)
        with np.errstate(all="ignore"):
            mid = np.where(np.isfinite(m.avg[t]), m.avg[t], m.f[t])
            r1, r2 = np.nan_to_num(mid / m.f[t - 1] - 1), np.nan_to_num(m.f[t] / mid - 1)
        val = self.rand[k]
        for w, c, r, s in ((before["w"], before["cash"], r1, spa / m.spy[t - 1] - 1), (after, cash, r2, m.spy[t] / spa - 1)):
            step = max(0.0, 1 - sum(w.values()) - c) * s
            for q, x in w.items():
                step = step + x * r[self.twin[k][q]]
            val = val * (1 + step)
        turn = sum(abs(after.get(s, 0) - before["w"].get(s, 0)) for s in set(after) | set(before["w"]))
        self.rand[k] = val * (1 - (turn if turn > .01 else 0) * self.cfg["account"]["cost_per_side"])
        self.twin[k] = {s: x for s, x in self.twin[k].items() if s in after}

    def order(self, k, half, s, side, w, part, t, skip=None):
        return dict(id=f"{t}-{k}-{half}-{side}-{s}", half=half, sym=s, side=side, weight=w, part=part, ref=self.m.f[t, self.m.at[s]], skip=skip)

    def orders(self, k, half, target, now, least, t, move):
        for s in sorted(set(target) | set(now)):
            a, b = now.get(s, 0.0), target.get(s, 0.0)
            if b < a - 1e-9 and (b == 0 or a - b >= least):
                self.open[k].append(self.order(k, half, s, "sell", a - b, 1.0 if b == 0 else 1 - b / a, t))
            elif b > a + 1e-9 and (a == 0 or b - a >= least):
                self.open[k].append(self.order(k, half, s, "buy", b - a, 0.0, t, self.m.f[t, self.m.at[s]] * (1 + move[self.m.at[s]])))

    def scores(self, t, v, ok):
        return score_all(v, self.cfg, self.votes, ok, self.only)

    def choice(self, t, sc):
        """What the analysts may choose from. A test can make the list shorter (lab_list.py)."""
        return sc

    def decide(self, t, monthly):
        m, cfg = self.m, self.cfg
        v = m.as_of(t)
        ok = v.eligible(cfg)
        self.pool = np.where(ok)[0]
        sc = self.scores(t, v, ok)
        self.preds.append((t, sc))
        self.learn(t, monthly)
        px, move = self.px(t), v.daily_move(cfg["account"]["skip_move_cap"])
        blocked = skeptic.trouble(v, cfg)
        w = {k: {h: account.weights(a, px, px["SPY"], h) for h in a["halves"]} for k, a in self.acc.items()}
        ride = dict(w["long"]["rider"])
        for k in self.open:
            self.open[k] = [o for o in self.open[k] if o["side"] == "sell"]
        self.plan = {"long": dict(cash={}, share=None), "short": dict(cash={}, share=None)}
        if monthly:
            for k, half, mod, c in (("long", "rider", rider, cfg["rider"]), ("short", "short", short, cfg["short"])):
                r = mod.decide(v, ok, cfg, blocked)
                size = (self.share if k == "long" else 1.0) / (c["industries"] + c["winners"])
                off = self.acc[k]["halves"][half]["brake"].get("out")
                target = {} if r["wait"] or off else {v.syms[p["i"]]: size for p in r["picks"]}
                self.orders(k, half, target, w[k][half], c["min_change"], t, move)
                if k == "long":
                    ride = target
            self.plan["long"]["share"] = self.share
        h = self.acc["long"]["halves"]["analysts"]
        room = (1 - self.share) if monthly else account.half_value(h, px, px["SPY"]) / account.value(self.acc["long"], px, px["SPY"])
        going = {o["sym"] for o in self.open["long"] if o["half"] == "analysts"}
        now = {s: x for s, x in w["long"]["analysts"].items() if s not in going}
        d = picks.decide(v, self.choice(t, sc), self.trust[63]["trust"], cfg, now, ride, room, h["brake"], picks.economy(v, ok, cfg), max_active=1 - self.share)
        self.orders("long", "analysts", d["targets"], now, cfg["account"]["min_change"], t, move)
        self.plan["long"]["cash"]["analysts"] = d["cash"]

    def learn(self, t, monthly):
        """Grade what is finished by day t. Weekly predictions stand for five days each."""
        for h in (63,):
            done = len(self.grades)
            while done < len(self.preds) and self.preds[done][0] + h <= t:
                p, sc = self.preds[done]
                y = answers.forward(self.m, p, h) / (sc.vol * np.sqrt(h / 252))
                self.grades.append(dict(day=str(self.m.days[p]), horizon=h, late=0, ic=answers.ic(sc.score, y, sc.ok),
                                        by_analyst=json.dumps({a: answers.ic(x, y, sc.ok) for a, x in sc.by.items()})))
                done += 1
        if monthly and self.learning and self.grades:
            five = [g for g in self.grades for _ in range(5)]
            self.trust = {**learn.trust([], self.cfg), 63: learn.trust(five, self.cfg)[63]}
            self.votes, _ = learn.votes(five, self.votes, self.v0, self.cfg)

    def result(self, k):
        r, start = self.rows[k], self.cfg["account"]["practice_start"]
        ai, fund = np.array([x["ai"] for x in r]) / 100, np.array([x["fund"] for x in r]) / 100
        rel = ai / fund
        ics = np.array([g["ic"] for g in self.grades])
        ics = ics[np.isfinite(ics)]
        years = len(r) / 252
        by = [json.loads(g["by_analyst"]) for g in self.grades]
        by = {a: np.array([x[a] for x in by if x.get(a) is not None and np.isfinite(x[a])]) for a in self.v0}
        return dict(first=r[0]["day"], last=r[-1]["day"], ai=round(start * ai[-1]), fund=round(start * fund[-1]), random=round(start * float(np.median(self.rand[k]))),
                    beats=round(float((self.rand[k] < ai[-1]).mean()), 3), random_beat_fund=round(float((self.rand[k] > fund[-1]).mean()), 3),
                    drop=round(float((1 - ai / np.maximum.accumulate(ai)).max()), 3), fund_drop=round(float((1 - fund / np.maximum.accumulate(fund)).max()), 3),
                    behind=round(float((1 - rel / np.maximum.accumulate(rel)).max()), 3), trades_a_month=round(self.turns[k] / (years * 12), 1),
                    lead_a_year=round(float(ai[-1] ** (1 / years) - fund[-1] ** (1 / years)), 4), sides={a: round(x, 1) for a, x in r[-1]["sides"].items()},
                    ic=round(float(ics.mean()), 4) if len(ics) else None, ic_t=round(float(ics.mean() / ics.std() * np.sqrt(len(ics) * 5 / 63)), 2) if len(ics) > 20 else None,
                    by={a: [round(float(x.mean()), 4), round(float(x.mean() / x.std() * np.sqrt(len(x) * 5 / 63)), 1)] for a, x in by.items() if len(x) > 20},
                    dead_shown=round(float(np.mean([COVER[y] for y in range(int(r[0]["day"][:4]), int(r[-1]["day"][:4]) + 1)])), 2))


def too_good(r):
    """Too good means broken, until someone proves that it isn't."""
    return r["lead_a_year"] > .15 or (r["ic"] or 0) > .08


ERAS = (("2001 to 2012", "old", "2001-01-02", "2012-12-31"), ("2013 to Nov 2020", "old", "2013-01-04", "2020-11-10"), ("2021 to Nov 2026", "new", "2021-01-04", "2026-11-20"))


# The company clues need SEC filings that a computer can read, and those start in 2009.
WITH_FILINGS = PRICE_ONLY + ("quality", "value", "growth", "owners", "ripple")
FILED_ERAS = (("2010 to 2016", "old", "2010-01-04", "2016-12-30", "practice"), ("2017 to Nov 2020", "old", "2017-01-03", "2020-11-10", "sealed"), ("2021 to Nov 2026", "new", "2021-01-04", "2026-11-20", "second exam"))


def log_path():
    return config.data_dir("exams.jsonl")


def exams():
    return [json.loads(x) for x in log_path().read_text().splitlines()] if log_path().exists() else []


def exam(name, m, cfg, votes, only, first, last, sealed, **kw):
    """Write the recipe down first, then look once. The same recipe on the same period is never run a second time."""
    key = f"{recipe(cfg, votes, only)}:{first}:{last}"
    for e in exams():
        if e["key"] == key and "result" in e:
            return e["result"], True
    with open(log_path(), "a") as f:
        f.write(json.dumps(dict(key=key, name=name, sealed=sealed, period=[first, last], votes=votes, only=only, at=cal.now().isoformat())) + "\n")
    r = Replay(m, cfg, votes, only, **kw).run(first, last)
    out = dict(long=r.result("long"), short=r.result("short"), events=r.events)
    with open(log_path(), "a") as f:
        f.write(json.dumps(dict(key=key, name=name, sealed=sealed, period=[first, last], result=out)) + "\n")
    return out, False


def show(name, r):
    for k in ("long", "short"):
        x = r[k]
        flag = "   TOO GOOD: treat as a leak until proven otherwise" if too_good(x) else ""
        print(f"  {name:<18}{k:<6} ${x['ai']:>7,} | fund ${x['fund']:>7,} | typical random ${x['random']:>7,} | beat {x['beats']:.0%} of random | worst drop {x['drop']:.0%} (fund {x['fund_drop']:.0%}), "
              f"{x['behind']:.0%} behind at worst | {x['trades_a_month']:.0f} trades a month | {x['dead_shown']:.0%} of the index has prices{flag}", flush=True)
    x = r["long"]
    print(f"  {'':<24} analysts' score {x['ic']:+.4f} (t {x['ic_t']:+.1f}) | halves: " + ", ".join(f"{a} {b:.0f}" for a, b in x["sides"].items()) + f" | {len(r['events'])} brake(s)")


def _one(args):
    name, which, a, b = args
    cfg = config.load()
    return name, exam(name, history.load(which), cfg, config.kit()["votes"], PRICE_ONLY, a, b, sealed="already looked at by the starter kit")


def _filed(args):
    from . import pastfacts
    name, which, a, b, sealed = args
    m, cfg = history.load(which), config.load()
    m.book, missing = pastfacts.book(m)
    days = np.array([str(d) for d in m.days])
    inn = m.member[(days >= a) & (days <= b)].any(0)
    return name, exam(name + ", with filings", m, cfg, config.kit()["votes"], WITH_FILINGS, a, b, sealed=sealed), 1 - float(np.mean([s in set(missing) for s in np.array(m.syms)[inn]]))


def with_filings():
    """The company clues, on what each company had really filed by each day."""
    from concurrent.futures import ProcessPoolExecutor

    from . import pastfacts
    from .sources import SEC
    markets = [history.load("old"), history.load("new")]
    if not pastfacts.here(markets):
        sec = SEC(config.load())
        if sec.ready():
            print("  The company clues weren't tested. " + sec.ready())
            return
        print("  Loading old SEC filings, about 10 minutes, once")
        pastfacts.download(sec, markets)
    for m in markets:
        pastfacts.book(m)                                                        # worked out once, then read from disk
    print("With company clues too, from SEC filings as they stood on each day. $20,000 became:")
    with ProcessPoolExecutor(3) as pool:
        for (name, (r, again), cover), era in zip(pool.map(_filed, FILED_ERAS), FILED_ERAS):
            show(name, r)
            print(f"  {'':<24} {era[4]}, filings for {cover:.0%} of members | " + ", ".join(f"{a} {x[0]:+.3f} (t {x[1]:+.1f})" for a, x in r["long"]["by"].items()))


def main():
    from concurrent.futures import ProcessPoolExecutor
    history.prepare()
    print("PAST-DATA TEST. Price clues only, the live engine's own code. $20,000 became:")
    with ProcessPoolExecutor(3) as pool:
        for name, (r, again) in pool.map(_one, ERAS):
            show(name, r)
    with_filings()
    n = len({e["key"] for e in exams()})
    print(f"  Recipes tried: {n} here, and more than {TRIED_BEFORE:,} in the starter kit. The best of many tries is usually luck.")


__all__ = ["Replay", "core", "exam", "main", "recipe"]
