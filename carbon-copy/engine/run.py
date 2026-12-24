"""One morning's work, in order: load prices, fill old orders, grade old predictions, rescore every stock, check held stocks for
trouble, and on Saturdays decide. Missed days are processed in order, and nothing is ever written as if it had been decided earlier."""
import json
from datetime import datetime, time, timedelta

import numpy as np

from . import VERSION, account, cal, challenger, config, ideas, learn, ledger, load, picks, reasons, research, review, rider, short, skeptic
from .odds import TooGoodToBeTrue
from .score import combine, score_all
from .sizing import how_sure


class Engine:
    def __init__(self, store, cfg, now, gather, say=print, market=None):
        self.s, self.cfg, self.now, self.g, self.say = store, cfg, now, gather, say
        self.fixed = market                       # the demo hands over one market for the whole year
        self.brain = config.brain()
        self.events = []
        self.odds_now = {}                        # stock number -> its buy, hold and sell chances today
        self.show = True                          # work out the app's list of ideas after this run

    # ---- saved state -------------------------------------------------------------------------------------
    def accounts(self):
        a = self.s.get("accounts")
        if not a:
            start, share = self.cfg["account"]["practice_start"], self.cfg["rider"]["share"]
            a = {m: account.new_account(m, start, share) for m in ("long", "short")}
        return a

    def votes(self):
        return self.s.get("votes") or {k: float(v) for k, v in self.brain["votes"].items()}

    def share(self):
        return self.s.get("share") or self.cfg["rider"]["share"]

    def trust(self):
        t = self.s.get("trust")
        return {int(k): v for k, v in t.items()} if t else learn.trust([], self.cfg)

    def stamp(self):
        return self.now.strftime("%Y-%m-%dT%H:%M:%S")

    def tell(self, kind, text, day=None):
        self.events.append(dict(at=self.stamp(), day=str(day or self.now.date()), kind=kind, text=text))

    # ---- the run -------------------------------------------------------------------------------------------
    def run(self):
        s = self.s
        ledger.recover(s)
        if s.get("paused"):
            self.say("Paused. Run `carbon resume` to start again.")
            return "paused"
        until, last = cal.last_unlocked(self.now), s.get("last_day")
        week, month = str(cal.last_saturday(self.now.date())), str(cal.last_first_saturday(self.now.date()))
        if last == str(until) and s.get("last_week") == week and s.get("last_month") == month:
            self.say(f"Everything up to {last} is done already, so there is nothing to load.")          # an extra try, later in the morning
            return "done"
        self.g.prices(until)
        m = self.market(until)
        if m is None or last is None and len(cal.range_days(m.days[-1], until)) > 4:        # the record starts on fresh prices or not at all
            why = "There are no prices for the S&P 500 fund yet" if m is None else f"The free backup's prices for the S&P 500 fund stop on {m.days[-1]}"
            why += ", so nothing can be decided. Put a free Massive key in .env."
            s.set("status", dict(state="no_data", at=self.stamp(), text=why))
            s.commit()
            self.say(why)
            return "no_data"
        new = [str(d) for d in m.days if last is None and str(d) == str(m.days[-1]) or last is not None and str(d) > last]
        fresh = str(m.days[-1]) == str(until)
        weekly = fresh and s.get("last_week") != week
        monthly = fresh and s.get("last_month") != month
        if not new and not weekly and not monthly:
            s.set("status", dict(state="ok" if fresh else "waiting", at=(s.get("status") or {}).get("at") or self.stamp(), data_day=last, wanted=str(until)))
            s.commit()
            self.say(f"Nothing new since {last}.")
            return "nothing_new"
        accs, entry = self.accounts(), dict(made_at=self.stamp(), version=VERSION, days=new)
        try:
            # Sources save what they load as they go, so all loading comes first. From here to the ledger nothing is saved halfway:
            # if the computer dies in between, the next run starts this day over.
            v, sc = self.look(m, new, entry, monthly)
            self.odds_now = self.chances(sc)
            entry["fills"], entry["values"] = [], {}
            for d in new:
                f, x = self.money(m, accs, d)
                entry["fills"] += f
                entry["values"][d] = x
            entry["grades"] = self.grade(m, new)
            orders = self.emergencies(m, v, accs)
            if monthly:
                self.learn(m, v, accs, month)
            if weekly or monthly:
                made, plan = self.decide(m, v, sc, accs, monthly, {(o["mode"], o["half"], o["sym"]): o["reason"] for o in orders})
                orders += made
                for k, p in plan.items():
                    s.set(f"plan:{k}", p)
                s.set("last_week", week)
                if monthly:
                    s.set("last_month", month)
        except TooGoodToBeTrue as e:
            s.rollback()
            s.set("status", dict(state="alarm", at=self.stamp(), text=str(e)))
            s.commit()
            raise
        s.set("accounts", accs)                                # first, because the closes that are kept are those of what it holds now
        self.write(orders, m, v)
        if self.show:
            s.set("ideas", ideas.build(self, m, v, sc))
        entry["orders"] = orders
        entry["events"] = self.events
        s.set("last_day", str(m.days[-1]))
        s.set("events", ((s.get("events") or []) + self.events)[-80:])
        s.set("status", dict(state="ok" if fresh else "waiting", at=self.stamp(), data_day=str(m.days[-1]), wanted=str(until)))
        ledger.append(s, self.now.date(), entry)
        self.say(f"Processed {len(new)} day(s) up to {m.days[-1]}. {len(orders)} new order(s).")
        return "ok"

    def market(self, until, book=True):
        if self.fixed is not None:
            return self.fixed.until(until)
        keep = set(self.s.get("seen") or [])
        return load.market(self.s, self.cfg, until, keep, with_book=book)

    # ---- money: corporate actions, fills, end of day -------------------------------------------------------
    def closes(self, m, t):
        """Last known price of everything on day t, as people saw it."""
        if not hasattr(m, "px_fill"):
            from .market import ffill
            m.px_fill = ffill(m.px_close)
        return {s: float(x) for s, x in zip(m.px_syms, m.px_fill[t]) if np.isfinite(x)}

    def money(self, m, accs, d):
        s, t = self.s, m.index(d)
        done, values = [], {}
        avg = {q: float(x) for q, x in zip(m.px_syms, m.px_avg[t]) if np.isfinite(x)}
        close = self.closes(m, t)
        prev0 = self.closes(m, t - 1) if t else dict(close)
        acts = [(a["sym"], a["kind"], a["value"]) for a in s.dicts("SELECT * FROM actions WHERE day=? ORDER BY sym, kind", (d,))]
        gone = self.cfg["account"]["gone_days"]
        for mode, acc in accs.items():
            prev = dict(prev0)
            mine = [json.loads(r[0]) for r in s.rows("SELECT body FROM orders WHERE mode=? AND status='open' AND fill_day<=? ORDER BY id", (mode, d))]
            plan = s.get(f"plan:{mode}")
            for o in mine:
                self.check_price(o, d, avg)
            if plan and plan.get("timed") and not self.real("SPY", plan["timed"]["spy"], plan["timed"]["at"], d):
                plan["refused"] = plan.pop("timed")
            extra = []
            for h in acc["halves"].values():
                for q in h["pos"]:
                    j = m.px_syms.index(q)
                    if t >= gone and not np.isfinite(m.px_close[t - gone + 1:t + 1, j]).any():
                        extra.append((q, "gone", prev[q]))
                        self.tell("gone", f"{q} stopped trading, so the practice account was paid its last price, ${prev[q]:,.2f}", d)
            for q, kind, x in account.corporate(acc, mine, acts + sorted(set(extra)), prev):
                done.append(dict(day=d, mode=mode, sym=q, what=kind, value=x))
            due = plan is not None and plan["fill_day"] <= d
            if acc["opened"] is None and not due:
                continue                                   # the account opens on the first day that it can trade
            before = acc.get("snap") or dict(w={}, cash=1.0, econ=0.0)
            if due or mine:
                for o, status, price, usd in account.fill(acc, mine, plan if due else {}, avg, prev, self.cfg, d):
                    o.update(status=status, price=price, usd=round(usd, 2), filled=d if status == "filled" else None)
                    s.db.execute("UPDATE orders SET status=?, price=?, body=? WHERE id=?", (status, price, json.dumps(o), o["id"]))
                    if status != "open":
                        done.append(dict(day=d, mode=mode, order=o["id"], status=status, price=price, usd=round(usd, 2)))
                    if status == "filled" and o["side"] == "sell" and o.get("gain") is not None and o["gain"] < o["fund_gain"]:
                        review.note_loss(s, o, d)
                if due:
                    s.db.execute("DELETE FROM state WHERE key=?", (f"plan:{mode}",))
            pool = s.get("pool") or []
            row = account.mark(acc, before, avg, close, prev, self.cfg, d, pool)
            acc["snap"] = account.snapshot(acc, close)
            n = acc["days"] = acc.get("days", 0) + 1
            for b in account.brakes(acc, row["fund"], self.cfg, n):
                self.tell("brake", b["text"], d)
                if b["sell_all"]:
                    acc.setdefault("sell_all", []).append(b["half"])
            if mode == "long" and account.back_in(acc, row["fund"], self.cfg, n, self.trust()[self.cfg["decisions"]["main_horizon"]]["trust"]):
                self.tell("brake", "The analysts earned their trust back and may trade again.", d)
            row["share"] = self.share() if mode == "long" else None
            s.put("marks", [dict(mode=mode, day=d, body=json.dumps(row))], replace=True)
            values[mode] = dict(ai=row["value"], fund=row["bench"])
        return done, values

    def real(self, q, price, at, d):
        """Did this stock really trade at about this price on that day?"""
        r = self.s.rows("SELECT l, h FROM prices WHERE day=? AND sym=? ORDER BY src='backup' LIMIT 1", (d, q))
        off = self.cfg["daytime"]["off_range"]
        return bool(at[:10] == d and r and r[0][0] and r[0][0] * (1 - off) <= price <= r[0][1] * (1 + off))

    def check_price(self, o, d, avg):
        """A price from the middle of the day must have been a real one. `edge` is how much better it was than the day's average, less the same for the fund."""
        x = o.get("timed")
        if not x:
            return
        if avg.get(o["sym"]) and self.real(o["sym"], x["price"], x["at"], d) and self.real("SPY", x["spy"], x["at"], d):
            edge = 1 - (x["price"] / avg[o["sym"]]) / (x["spy"] / avg["SPY"])                    # this way round, a random moment scores 0
            o["edge"] = round(edge if o["side"] == "buy" else -edge, 6)
        else:
            o["refused"] = o.pop("timed")                     # it stays in the ledger and in the order, and the day's average counts
            self.tell("price", f"The price for {o['sym']} at {x['at'][11:]} doesn't fit that day's real prices, so the day's average was used", d)

    # ---- grading -------------------------------------------------------------------------------------------
    def grade(self, m, new):
        s, out = self.s, []
        end = m.index(new[-1]) if new else len(m.days) - 1
        for h in learn.priors(self.cfg):
            old = {r[0] for r in s.rows("SELECT day FROM grades WHERE horizon=?", (h,))}
            for (d,) in s.rows("SELECT day FROM predictions ORDER BY day"):
                t = m.index(d)
                if d in old or t < 0 or t + h > end:
                    continue
                p = s.dicts("SELECT * FROM predictions WHERE day=?", (d,))[0]
                g = learn.grade(m, p, h, None)
                if g:
                    s.put("grades", [dict(g, graded_on=new[-1] if new else self.stamp()[:10])])
                    if not p["late"]:
                        s.set("checked", [*(s.get("checked") or []), learn.checked(m, p, h, ideas.TOP)])
                    out.append([d, h, round(g["ic"], 5)])
        return out

    # ---- scoring and predictions -----------------------------------------------------------------------------
    def view(self, m, d):
        """The market as this run sees it. A missed day only gets what its own morning run would have had."""
        cutoff = self.stamp() if d == str(m.days[-1]) else f"{cal.as_date(d) + timedelta(1)}T06:15:00"
        return m.as_of(m.index(d), cutoff)

    def look(self, m, new, entry, monthly=False):
        """Score every stock. The newest day goes through the funnel, so news and posts are only read for the best ideas."""
        u, day = self.cfg["universe"], str(m.days[-1])
        v = self.view(m, day)
        ok = v.eligible(self.cfg)
        held = self.held()
        if (new or monthly) and not self.g.demo:
            self.g.company_math(sorted({v.syms[i] for i in np.where(ok)[0]} | {h for h in held if h in v.at}))
            m.book, m.themes = load.book(self.s, m, self.cfg), load.theme_parts(self.s)
            v = self.view(m, day)
            self.g.serious(v)
            if monthly:
                self.g.radar(v)
            m.book, m.themes = load.book(self.s, m, self.cfg), load.theme_parts(self.s)
            v = self.view(m, day)
            sc = self.rate(v, ok)
            for stage, n in ((self.g.news, u["funnel_text"]), (self.g.crowd, u["funnel_crowd"])):
                top = [v.syms[i] for i in np.argsort(-np.nan_to_num(sc.score, nan=-99))[:n] if np.isfinite(sc.score[i])]
                syms = list(dict.fromkeys(top + [h for h in held if h in v.at]))
                stage(v, syms) if stage == self.g.news else stage(v, syms, held)
                m.book, m.themes = load.book(self.s, m, self.cfg), load.theme_parts(self.s)
                v = self.view(m, day)
                sc = self.rate(v, ok)
        else:
            sc = self.rate(v, ok)
        self.s.set("pool", [v.syms[i] for i in np.where(ok)[0]])
        entry["predictions"] = {}
        for d in new:
            w, x = (v, sc) if d == day else (None, None)
            if w is None:
                w = self.view(m, d)
                x = self.rate(w)
            entry["predictions"][d] = self.predict(w, x, d)
        return v, sc

    def rate(self, v, ok=None):
        """Score every stock. Two brains always run: the one in charge trades, and the other one only predicts."""
        sc = score_all(v, self.cfg, self.votes(), ok)
        sc.clues = challenger.clues(v, sc.ok, sc.z)
        b = self.challenger()
        trained = challenger.predict(sc.clues, b, sc.ok)
        sc.ideas = {}
        for q, (i, _) in research.watched(self.s).items():
            x = research.live(i, v, sc)
            if x is not None and np.isfinite(x).any():
                sc.ideas[q] = x
        found = {q: x for q, x in (self.s.get("idea_votes") or {}).items() if q in sc.ideas}
        if found:
            sc.score = combine({**sc.by, **{q: sc.ideas[q] for q in found}}, {**self.votes(), **found}, sc.ok)[0]
        sc.other = trained
        if b["in_charge"]:
            sc.score, sc.other = trained, sc.score
        return sc

    def predict(self, v, sc, d):
        """Write down a prediction for every eligible stock, bought or not."""
        nxt = cal.next_day(d)
        late = int(self.now >= datetime.combine(nxt, time(9, 30), cal.ET))        # written after the market had moved on, so it never counts as live
        tr = {h: x["trust"] for h, x in self.trust().items()}
        ratio = picks.ratios(sc.score, tr, self.brain["normal_odds"], self.cfg)
        z, shadow = sc.clues, sc.other
        names = list(self.brain["challenger"]["weights"])
        i = np.where(sc.ok)[0]
        hs = sorted(ratio)
        blob = learn.pack(syms=np.array([v.syms[k] for k in i]), ok=sc.ok[i], score=sc.score[i].astype("f4"), vol=sc.vol[i].astype("f4"), data=sc.data_score[i].astype("f4"),
                          analysts=np.array(list(sc.by)), by=np.stack([x[i] for x in sc.by.values()]).astype("f4"), challenger=shadow[i].astype("f4"), horizons=np.array(hs),
                          buy=np.stack([ratio[h][0][i] for h in hs]).astype("f4"), sell=np.stack([ratio[h][2][i] for h in hs]).astype("f4"),
                          clues=np.array(names), z=np.stack([z[k][i] for k in names]).astype("f2"),
                          **(dict(ideas=np.array(list(sc.ideas)), found=np.stack([x[i] for x in sc.ideas.values()]).astype("f4")) if sc.ideas else {}))
        self.s.put("predictions", [dict(day=d, made_at=self.stamp(), cutoff=v.book.end if v.book is not None else d, late=late, model=VERSION, trust=json.dumps(tr), blob=blob)])
        seen = set(self.s.get("seen") or []) | {v.syms[k] for k in i}
        self.s.set("seen", sorted(seen))
        main = self.cfg["decisions"]["main_horizon"]
        return dict(late=late, trust={str(h): round(x, 6) for h, x in tr.items()}, votes=self.votes(), blob=ledger.digest(blob),
                    rows={v.syms[k]: [round(float(sc.score[k]), 4), round(float(sc.vol[k]), 4), round(float(ratio[main][0][k]), 4), round(float(ratio[main][2][k]), 4),
                                      round(float(sc.data_score[k]), 3)] for k in i if np.isfinite(sc.score[k])})

    def chances(self, sc):
        """The 63-day ratio for every scored stock, for the tickets."""
        t = self.trust()[self.cfg["decisions"]["main_horizon"]]["trust"]
        h = self.cfg["decisions"]["main_horizon"]
        b, k, x = picks.ratios(sc.score, {h: t}, self.brain["normal_odds"], self.cfg)[h]
        return {int(i): [round(float(b[i]), 4), round(float(k[i]), 4), round(float(x[i]), 4)] for i in np.where(np.isfinite(b))[0]}

    def challenger(self):
        """The trained brain. in_charge says whether it won the job."""
        b = dict(self.brain["challenger"], in_charge=self.s.get("in_charge") == "trained")
        path = config.home() / "data" / "models" / "challenger.pkl"
        if path.exists():
            import pickle                                  # only ever a file that this program wrote itself
            b["model"] = pickle.loads(path.read_bytes())
        return b

    def held(self):
        waiting = {r[0] for r in self.s.rows("SELECT sym FROM orders WHERE status='open' AND side='buy'")}
        return sorted({q for a in self.accounts().values() for h in a["halves"].values() for q in h["pos"]} | waiting)

    # ---- orders ----------------------------------------------------------------------------------------------
    def order(self, m, v, mode, half, sym, side, weight, part, acc, why, worry=(), **more):
        """One line of the order book. `total` is how much of the whole account the stock had, both halves together."""
        px = self.closes(m, len(m.days) - 1)
        more["total"] = round(account.weights(acc, px, px["SPY"]).get(sym, 0.0), 6) if acc["opened"] else 0.0
        if v.at.get(sym) is not None and v.at[sym] in self.odds_now:
            more["odds"] = self.odds_now[v.at[sym]]
        if v.book is not None:
            more["facts"] = [list(x) for x in v.book.what_is_known(sym)[:5]]
        value = account.value(acc, px, px["SPY"]) if acc["opened"] else acc["start"]
        i = v.at.get(sym)
        o = dict(id=f"{m.days[-1]}-{mode}-{half}-{side}-{sym}", mode=mode, half=half, sym=sym, name=v.names[i] if i is not None else sym, side=side, weight=weight, part=part,
                 usd=round(weight * value, 2), account=round(value, 2), ref=px[sym], decided_at=self.stamp(), data_day=str(m.days[-1]), fill_day=str(cal.fill_day(self.now)),
                 why=list(why), worry=list(worry), status="open", **more)
        if side == "buy" and i is not None:
            o["skip"] = round(px[sym] * (1 + float(v.daily_move(self.cfg["account"]["skip_move_cap"])[i])), 2)
        return o

    def changes(self, m, v, mode, half, acc, target, now, min_change, info):
        """Compare the new list with what is held, and write the orders. info(sym, kind) gives the reasons."""
        waiting = {r[0] for r in self.s.rows("SELECT sym FROM orders WHERE mode=? AND sleeve=? AND side='sell' AND status='open'", (mode, half))}
        out = []
        for q in sorted(set(target) | set(now)):
            a, b = now.get(q, 0.0), target.get(q, 0.0)
            if q in waiting:
                continue
            if b < a - 1e-9 and (b == 0 or a - b >= min_change):
                out.append(self.order(m, v, mode, half, q, "sell", a - b, 1.0 if b == 0 else 1 - b / a, acc, **info(q, "sell" if b == 0 else "trim")))
            elif b > a + 1e-9 and (a == 0 or b - a >= min_change):
                out.append(self.order(m, v, mode, half, q, "buy", b - a, 0.0, acc, **info(q, "buy")))
        return out

    def emergencies(self, m, v, accs):
        """Checked on every run for the analysts' stocks. The Rider and short term leave this out, because early exits made them worse."""
        px, t, out = self.closes(m, len(m.days) - 1), len(m.days) - 1, []
        acc = accs["long"]
        now = account.weights(acc, px, px["SPY"], "analysts") if acc["opened"] else {}
        for q, w in now.items():
            p = acc["halves"]["analysts"]["pos"][q]
            why = v.book.emergency(q, 10) if v.book is not None else None
            if account.far_behind(p, px[q], px["SPY"], self.cfg):
                why = "It fell more than 25% behind the market since it was bought"
            if why:
                self.tell("emergency", f"Emergency: sell all {q}. {why}.")
                out.append(self.order(m, v, "long", "analysts", q, "sell", w, 1.0, acc, [why], reason="emergency"))
        for mode, acc in accs.items():
            for half in acc.pop("sell_all", []):
                for q, w in account.weights(acc, px, px["SPY"], half).items():
                    if not any(o["sym"] == q and o["half"] == half for o in out):
                        out.append(self.order(m, v, mode, half, q, "sell", w, 1.0, acc, ["A brake went on, so this money moves into the S&P 500 fund"], reason="brake"))
        return [o for o in out if not self.s.rows("SELECT 1 FROM orders WHERE mode=? AND sleeve=? AND sym=? AND side='sell' AND status='open'", (o["mode"], o["half"], o["sym"]))]

    def decide(self, m, v, sc, accs, monthly, leaving):
        px, cfg = self.closes(m, len(m.days) - 1), self.cfg
        orders, plan, ok = [], {k: dict(fill_day=str(cal.fill_day(self.now)), cash={}, share=None) for k in accs}, sc.ok
        w = {k: {h: account.weights(a, px, px["SPY"], h) if a["opened"] else {} for h in a["halves"]} for k, a in accs.items()}
        rider_now = dict(w["long"]["rider"])
        urgent = {q for (_, _, q), why in leaving.items() if why == "emergency"}          # sold today, so nobody buys it back today
        if monthly:
            blocked = skeptic.trouble(v, cfg) | {v.at[q]: "It is being sold in an emergency" for q in urgent if q in v.at}
            for mode, half, mod, slots in (("long", "rider", rider, cfg["rider"]), ("short", "short", short, cfg["short"])):
                r = mod.decide(v, ok, cfg, blocked)
                if r.get("missing"):
                    self.tell("list", "The list of S&P 500 companies couldn't be loaded, so short term keeps what it has this month.")
                    continue
                off = accs[mode]["halves"][half]["brake"].get("out")
                size = (self.share() if mode == "long" else 1.0) / (slots["industries"] + slots["winners"])
                target = {} if r["wait"] or off else {v.syms[p["i"]]: size for p in r["picks"]}
                by = {v.syms[p["i"]]: p for p in r["picks"]}

                def info(q, kind, by=by, r=r, off=off):
                    if kind == "buy":
                        return dict(why=reasons.of_ride(by[q]), worry=reasons.ride_worry(by[q]), reason="new", pick={k: x for k, x in by[q].items() if k != "i"})
                    if kind == "trim":
                        return dict(why=["It grew past its slot, so it was trimmed back"], reason="trim")
                    text = "The brake is on" if off else "The S&P 500 fund is lower than 24 months ago, so this money waits in the fund" if r["wait"] else "It dropped off this month's list"
                    return dict(why=[text], reason="list")
                orders += self.changes(m, v, mode, half, accs[mode], target, w[mode][half], slots["min_change"], info)
                self.s.set(f"list:{mode}", dict(at=self.stamp(), wait=r["wait"], picks=[dict(sym=v.syms[p["i"]], why=reasons.of_ride(p), worry=reasons.ride_worry(p)) for p in r["picks"]]))
                if r["wait"]:
                    self.tell("wait", f"{'The Rider' if mode == 'long' else 'Short term'} is waiting in the S&P 500 fund, because the fund is lower than it was 24 months ago.")
                if mode == "long":
                    rider_now = {q: target.get(q, 0.0) for q in target}
                    plan["long"]["share"] = self.share()
        warnings = picks.economy(v, ok, cfg)
        self.s.set("warnings", warnings)
        h = accs["long"]["halves"]["analysts"]
        value = account.value(accs["long"], px, px["SPY"]) if accs["long"]["opened"] else accs["long"]["start"]
        room = (1 - self.share()) if monthly or not accs["long"]["opened"] else account.half_value(h, px, px["SPY"]) / value
        now = {q: x for q, x in w["long"]["analysts"].items() if ("long", "analysts", q) not in leaving}
        trust = self.trust()[cfg["decisions"]["main_horizon"]]["trust"]
        d = picks.decide(v, sc, trust, cfg, now, rider_now, room, h["brake"], warnings, max_active=1 - self.share(),
                         barred=urgent)
        self.s.set("skeptic", d["notes"])
        for q, n in d["notes"].items():
            if n["notes"]:
                self.s.put("research", [dict(at=self.stamp(), idea=f"skeptic:{q}", reason=json.dumps([x["rule"] for x in n["notes"]]), t=None, bar=None, status="skeptic", detail=json.dumps(dict(day=str(m.days[-1]), sym=q, **n)))])

        def info(q, kind):
            i = v.at.get(q)
            plus, minus = reasons.of_stock(sc, i, self.votes()) if i is not None else ([], [])
            if kind == "buy":
                notes = [x["text"] for x in d["notes"].get(q, {}).get("notes", [])]
                return dict(why=plus or ["Its mix of small advantages is better than most"], worry=(notes + minus)[:3], reason="new", sure=how_sure(trust * d["notes"][q]["factor"], sc.score[i], sc.vol[i], cfg),
                            score=round(float(sc.score[i]), 3), top=self.top_analyst(sc, i))
            if kind == "trim":
                return dict(why=["It was trimmed to its new size"], reason="trim")
            low = i is None or not np.isfinite(sc.score[i]) or sc.score[i] < cfg["decisions"]["exit_score"]
            text = "The analysts are out of the market" if h["brake"].get("out") or trust <= cfg["decisions"]["min_trust"] else "Its score fell below the exit line" if low else "A surer stock needed the money"
            return dict(why=[text], worry=[], reason="score" if low else "surer")
        orders += self.changes(m, v, "long", "analysts", accs["long"], d["targets"], now, cfg["account"]["min_change"], info)
        plan["long"]["cash"]["analysts"] = d["cash"]
        return orders, plan

    def top_analyst(self, sc, i):
        """Who argued hardest for it. Used later to tell a misread from bad luck."""
        votes = self.votes()
        pull = {a: votes.get(a, 0) * x[i] for a, x in sc.by.items() if np.isfinite(x[i])}
        return max(pull, key=pull.get) if pull else None

    def write(self, orders, m, v):
        for o in orders:
            self.s.put("orders", [dict(id=o["id"], mode=o["mode"], sleeve=o["half"], sym=o["sym"], side=o["side"], decided_at=o["decided_at"], data_day=o["data_day"],
                                       fill_day=o["fill_day"], status="open", price=None, body=json.dumps(o))])
        self.s.set("quotes", {q: dict(c=x) for q, x in self.closes(m, len(m.days) - 1).items() if q in set(self.held()) | {o["sym"] for o in orders} or q == "SPY"})

    # ---- first Saturday of the month ---------------------------------------------------------------------------
    def learn(self, m, v, accs, month):
        s, cfg = self.s, self.cfg
        grades = s.dicts("SELECT * FROM grades ORDER BY day")
        t = learn.trust(grades, cfg)
        s.set("trust", t)
        start = {k: float(x) for k, x in self.brain["votes"].items()}
        votes, _ = learn.votes(grades, self.votes(), start, cfg)
        s.set("votes", votes)
        line = s.get("votes_line") or [dict(month=str(self.now.date())[:7], votes=start)]
        s.set("votes_line", ([x for x in line if x["month"] != month[:7] or x is line[0]] + [dict(month=month[:7], votes=votes)])[-120:])
        n = accs["long"].get("days", 0)
        if n >= cfg["learning"]["share_after"] and int(month[5:7]) % 3 == 1:
            r = json.loads(s.rows("SELECT body FROM marks WHERE mode='long' ORDER BY day DESC LIMIT 1")[0][0])
            share = learn.new_share(self.share(), r["sides"], r["fund"], n, cfg)
            if share != self.share():
                self.tell("share", f"{'The Rider' if share > self.share() else 'The analysts'} did better, so 5 points of the account move there. The Rider now has {share:.0%}.")
                s.set("share", share)
        found, news = research.votes(s, grades, s.get("idea_votes") or {}, cfg)
        s.set("idea_votes", found)
        for x in news:
            self.tell("idea", x)
        self.shadow(m, grades, month)
        s.set("report", review.monthly(s, cfg, m, grades, t, self.now))

    def shadow(self, m, grades, month):
        """Compare the challenger with the brain in charge, and train a new one in the first month of a quarter."""
        import pickle
        s, cfg = self.s, self.cfg
        since = s.get("challenger_since") or "0000"
        r = learn.challenger_wins(grades, since, cfg)
        s.set("challenger", dict(r, since=since))
        if r["wins"] and s.get("switched_quarter") != quarter(month):
            now = "votes" if s.get("in_charge") == "trained" else "trained"
            s.set("switched_quarter", quarter(month))
            s.set("in_charge", now)
            since = str(m.days[-1])                         # the next comparison starts from here
            s.set("challenger_since", since)
            s.set("challenger", dict(ready=False, days=0, wins=False, average=None, since=since))
            self.tell("challenger", f"The shadow brain did better on {r['days']} new days, so it takes over. {'The trained price brain' if now == 'trained' else 'The voting analysts'} now decide{'s' if now == 'trained' else ''}, and the other one keeps predicting without trading.")
        # A new brain each quarter, but only once the last one has finished its trial. Grading takes 3 months, so a trial cut short every quarter could never be won.
        if int(month[5:7]) % 3 == 1 and r["ready"] and s.get("in_charge") != "trained":      # and a brain in charge is never swapped for an untested one
            from . import answers
            h = cfg["decisions"]["main_horizon"]
            rows, results = [], []
            for p in s.dicts("SELECT p.* FROM predictions p JOIN grades g ON g.day=p.day AND g.horizon=? ORDER BY p.day", (h,)):
                t = m.index(p["day"])
                y = answers.forward(m, t, h) if t >= 0 and str(m.days[t]) == p["day"] else None
                if y is not None:
                    x = learn.unpack(p["blob"])
                    at = np.array([m.at.get(str(q), -1) for q in x["syms"]])
                    rows.append((x["z"].T.astype(float), x["ok"] & (at >= 0)))
                    results.append(np.where(at >= 0, y[at], np.nan) / x["vol"])
            if len(rows) >= cfg["learning"]["challenger_days"]:
                model = learn.train_trees(rows, results)
                if model is not None:
                    config.data_dir("models", "challenger.pkl").write_bytes(pickle.dumps(model))
                    s.set("challenger_since", str(m.days[-1]))


def quarter(month):
    return f"{month[:4]}Q{(int(month[5:7]) - 1) // 3 + 1}"
