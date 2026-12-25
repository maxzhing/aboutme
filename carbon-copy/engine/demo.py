"""Sample data for Demo mode and for tests: made-up companies with made-up prices. It never mixes with real data."""
import datetime as dt

import numpy as np

from . import cal
from .market import Market

SECTORS = ["Technology", "Health Care", "Industrials", "Financials", "Consumer", "Energy"]
FIRST = "Example Harbor Summit Cedar Falcon Juniper Copper Lumen Orchard Pioneer Quarry Raven Sierra Tidal Umber Vista Willow Aspen Beacon Cobalt".split()
SECOND = {"Technology": ["Robotics", "Software", "Circuits"], "Health Care": ["Medical", "Biologics", "Labs"], "Industrials": ["Machines", "Freight", "Air"],
          "Financials": ["Bank", "Insurance", "Capital"], "Consumer": ["Foods", "Stores", "Motors"], "Energy": ["Oil", "Solar", "Pipelines"]}


class World:
    """N made-up companies over T trading days, with a real split, a dividend payer, a buyout, a failure and a stock that stops trading."""

    def __init__(self, n=120, years=3.6, end="2026-12-04", seed=11):
        r = self.r = np.random.default_rng(seed)
        self.days = [str(d) for d in cal.range_days(cal.as_date(end) - dt.timedelta(int(365.25 * years)), end)]
        T = self.T = len(self.days)
        self.n = n
        self.sector = np.arange(n) % len(SECTORS)
        self.industry = [f"{SECOND[SECTORS[s]][(i // len(SECTORS)) % 3]}" for i, s in enumerate(self.sector)]
        self.syms, self.names, used = [], [], set()
        for i in range(n):
            a, b = FIRST[(i * 7 + i // 20) % 20], self.industry[i]
            name = f"{a} {b}" if (a, b) not in used else f"{a} {b} {i}"
            used.add((a, b))
            c = "Z" + "".join(chr(65 + (i // 26 ** k) % 26) for k in (2, 1, 0))       # no real ticker looks like this
            self.syms.append(c)
            self.names.append(name)
        self.syms[0], self.names[0] = "EXMP", "Example Robotics"
        t5 = lambda *s: r.standard_t(5, s) / np.sqrt(5 / 3)
        market = .0004 + .009 * t5(T)
        ind = {k: .0045 * t5(T) + np.repeat(r.normal(0, .0011, T // 126 + 1), 126)[:T] for k in sorted(set(self.industry))}
        skill = r.normal(0, 1, (T // 63 + 2, n))
        self.skill = np.repeat(skill, 63, 0)[:T]
        vol = r.uniform(.010, .026, n)
        beta = r.uniform(.6, 1.5, n)
        ret = beta * market[:, None] + np.stack([ind[k] for k in self.industry], 1) + vol * t5(T, n) + .00025 * self.skill
        self.ret = np.clip(ret, -.35, .35)
        self.spy_ret = market
        self.price = r.uniform(20, 240, n) * np.cumprod(1 + self.ret, 0) / (1 + self.ret[0])
        self.spy = 400 * np.cumprod(1 + market)
        self.usd = np.exp(r.normal(18.6, .8, n)) * np.exp(.25 * r.normal(size=(T, n)) + 6 * np.abs(self.ret))
        self.usd[:, 0] *= 3
        self.day_noise = r.normal(0, .25, (T, n))
        self.split = {5: (int(T * .85), 4.0)}                       # stock 5 splits 4 for 1
        self.dividend = {6: .5, 12: .35}                            # paid every quarter, in dollars
        self.dead = {17: (int(T * .9), "buyout"), 23: (int(T * .8), "failed")}
        for i, (t, why) in self.dead.items():
            self.price[t:, i] = np.nan
            if why == "failed":
                self.price[t - 60:t, i] *= np.linspace(1, .06, 60)
        self.price = self.price * 1.0
        self.eps_noise = r.normal(0, 1, (40, n))

    def row(self, t):
        """One day of prices as people saw them: {sym: (o, h, l, c, v, vw)}. Raw, so splits show as jumps."""
        out = {}
        for i, s in enumerate(self.syms):
            c = self.price[t, i]
            if not np.isfinite(c):
                continue
            k = self.split.get(i)
            f = k[1] if k and t < k[0] else 1.0                     # `price` is after the split, so older days were higher
            p = self.price[t - 1, i] if t and np.isfinite(self.price[t - 1, i]) else c
            o = p + (c - p) * .3
            vw = (o + c) / 2 * (1 + .001 * self.day_noise[t, i])
            out[s] = tuple(x * f for x in (o, max(o, c) * 1.004, min(o, c) * .996, c)) + (self.usd[t, i] / c / f, vw * f)
        c, p = self.spy[t], self.spy[t - 1] if t else self.spy[t]
        o = p + (c - p) * .3
        out["SPY"] = (o, max(o, c) * 1.002, min(o, c) * .998, c, 5e7, (o + c) / 2)
        return out

    def actions(self, t):
        out = [(self.syms[i], "split", x) for i, (d, x) in self.split.items() if d == t]
        if t % 63 == 40:
            out += [(self.syms[i], "dividend", x) for i, x in self.dividend.items()] + [("SPY", "dividend", round(self.spy[t] * .003, 2))]
        return out


    # ---- filings, news, posts --------------------------------------------------------------------------
    def quarter_ends(self):
        a, out = dt.date.fromisoformat(self.days[0]) - dt.timedelta(900), []
        y, q = a.year, 1
        while True:
            e = dt.date(y + (q == 4), q * 3 % 12 + 1, 1) - dt.timedelta(1)
            if str(e) > self.days[-1]:
                return out
            out.append(e)
            y, q = (y, q + 1) if q < 4 else (y + 1, 1)

    def facts(self):
        """Made-up financials in the SEC's own shape: quarters in 10-Qs, and only full years in 10-Ks."""
        r = np.random.default_rng(5)
        ends = self.quarter_ends()
        at = {d: i for i, d in enumerate(self.days)}
        for i in range(self.n):
            cik = 9000000 + i
            growth, margin, shares = r.uniform(-.02, .07), r.uniform(-.05, .28), self.usd[0, i] / self.price[0, i] * r.uniform(20, 60)
            sales0 = self.price[0, i] * shares / r.uniform(4, 40)
            shrink, assets = r.uniform(-.012, .01), sales0 * r.uniform(4, 12)
            year = dict(sales=0., gross=0., income=0., cfo=0., capex=0., buy=0., eps=0.)
            for k, e in enumerate(ends):
                near = next((at[str(e - dt.timedelta(x))] for x in range(5) if str(e - dt.timedelta(x)) in at), 0)
                sk = self.skill[near, i]
                n = shares * (1 + shrink) ** k
                sales = sales0 * (1 + growth) ** k * (1 + .06 * np.sin(np.pi * e.month / 6)) * (1 + .03 * sk)
                income = sales * (margin + .02 * sk + .01 * r.normal())
                q = dict(sales=sales, gross=sales * (.35 + margin / 2), income=income, cfo=income * r.uniform(.8, 1.5), capex=sales * .04, buy=max(0, -shrink) * n * 40, eps=income / n)
                if e.month == 3:
                    year = dict.fromkeys(year, 0.)
                year = {a: b + q[a] for a, b in year.items()}
                filed = str(e + dt.timedelta(33 + i % 9))
                start_q, start_y = str(e.replace(month=e.month - 2, day=1)), f"{e.year}-01-01"
                last = e.month == 12
                form = "10-K" if last else "10-Q"

                def row(tag, val, start):
                    return dict(cik=cik, concept=tag, start=start, end=str(e), value=float(val), filed=filed, form=form)
                for tag, key in (("Revenues", "sales"), ("GrossProfit", "gross"), ("NetIncomeLoss", "income"), ("OperatingIncomeLoss", "income"), ("EarningsPerShareDiluted", "eps")):
                    yield row(tag, year[key] if last else q[key], start_y if last else start_q)
                for tag, key in (("NetCashProvidedByUsedInOperatingActivities", "cfo"), ("PaymentsToAcquirePropertyPlantAndEquipment", "capex"), ("PaymentsForRepurchaseOfCommonStock", "buy")):
                    yield row(tag, year[key], start_y)                       # cash flows are filed as the year so far
                debt = sales0 * (i % 5)
                for tag, val in (("Assets", assets), ("StockholdersEquity", assets * .45), ("CashAndCashEquivalentsAtCarryingValue", sales0 * 1.5), ("LongTermDebtNoncurrent", debt)):
                    yield row(tag, val, "")
                split = self.split.get(i)
                yield row("EntityCommonStockSharesOutstanding", n / split[1] if split and str(e) < self.days[split[0]] else n, "")
                assets *= 1.01

    HEADLINES = [("{n} beats profit estimates as orders jump", 1), ("{n} raises its full-year guidance", 1), ("{n} wins $40 million contract", 1), ("{n} misses revenue estimates", -1),
                 ("{n} cuts its full-year outlook", -1), ("{n} unveils new product line", 1), ("Regulators open probe into {n}", -1), ("Analyst raises price target on {n}", 1)]

    def big(self):
        """The made-up index: the three quarters that trade the most."""
        return sorted(self.syms[i] for i in np.argsort(-self.usd[0], kind="stable")[:self.n * 3 // 4])

    def fill(self, store):
        """Put the whole world into a database, with real publishing times. The engine still only sees one day at a time."""
        from . import text
        r = np.random.default_rng(8)
        store.put("companies", [dict(sym=s, cik=9000000 + i, name=self.names[i], type="CS", sic=None, sector=SECTORS[self.sector[i]], industry=self.industry[i], joined=None,
                                     gone=self.days[self.dead[i][0]] if i in self.dead else None) for i, s in enumerate(self.syms)], replace=True)
        store.put("prices", [dict(sym=s, day=d, o=x[0], h=x[1], l=x[2], c=x[3], v=x[4], vw=x[5], src="demo") for t, d in enumerate(self.days) for s, x in self.row(t).items()])
        store.put("actions", [dict(sym=s, day=d, kind=k, value=float(x), src="demo") for t, d in enumerate(self.days) for s, k, x in self.actions(t)])
        store.put("facts", self.facts())
        filings, insiders, stories, crowd, calendar = [], [], [], [], []
        ends = self.quarter_ends()
        for i, s in enumerate(self.syms):
            cik = 9000000 + i
            for e in ends:
                d = str(e + dt.timedelta(24 + i % 9))
                if d > self.days[0]:
                    filings.append(dict(id=f"d-{cik}-{d}-8K", cik=cik, form="8-K", items="2.02,9.01", public_at=d + "T16:05:00", url=None, text="", read=1))
                    calendar.append(dict(sym=s, day=d, eps=None, estimate=None, public_at=str(e)))
                    filings.append(dict(id=f"d-{cik}-{d}-10", cik=cik, form="10-K" if e.month == 12 else "10-Q", items="", public_at=str(e + dt.timedelta(33 + i % 9)), url=None, text="", read=1))
            for t in np.where(r.random(self.T) < .012)[0]:
                for w in range(r.integers(1, 4)):
                    insiders.append(dict(id=f"d4-{cik}-{t}-{w}", cik=cik, person=f"p{w}", officer=int(w > 0), code="P" if self.skill[t, i] > r.normal() else "S", plan=int(r.random() < .4), usd=2e5, public_at=self.days[t]))
            for t in np.where(r.random(self.T) < .05)[0]:
                line, sign = self.HEADLINES[int(r.integers(0, 8))]
                title = line.format(n=self.names[i])
                kind = text.event(title)
                tone = sign * float(r.uniform(.5, .95))
                z = text.size_of(title, kind, None)
                stories.append(dict(id=f"s-{cik}-{t}", sym=s, public_at=self.days[t] + "T10:00:00", source="Sample News", kind="news", title=title, body="", outlets=int(r.integers(1, 6)), event=kind, about=1.0, tone=tone,
                                    size=z, fresh=1.0, trust=.6, priced=0.0, impulse=text.impulse(1.0, tone, z, 1.0, .6, 0.0)))
            if i % 4 == 0:
                for t in range(self.T - 330, self.T):
                    crowd.append(dict(sym=s, day=self.days[t], posts=int(r.poisson(12 + i % 30) * (6 if r.random() < .01 else 1)), authors=9, mood=float(np.clip(r.normal(.1, .3), -1, 1)), copies=.1, src="demo"))
        for i, (t, why) in self.dead.items():
            if why == "buyout":
                filings.append(dict(id=f"d-{i}-merger", cik=9000000 + i, form="DEFM14A", items="", public_at=self.days[t - 40], url=None, text="buyout", read=1))
            else:
                filings.append(dict(id=f"d-{i}-late", cik=9000000 + i, form="NT 10-Q", items="", public_at=self.days[t - 55], url=None, text="", read=1))
                filings.append(dict(id=f"d-{i}-broke", cik=9000000 + i, form="8-K", items="1.03", public_at=self.days[t - 5], url=None, text="", read=1))
        filings.append(dict(id="d-offer", cik=9000003, form="424B5", items="", public_at=self.days[-12], url=None, text="offering", read=1))
        for name, rows in (("filings", filings), ("insiders", insiders), ("stories", stories), ("crowd", crowd), ("earnings", calendar)):
            store.put(name, rows)
        store.put("shorts", [dict(sym=s, day=self.days[t], shares=float(self.usd[0, i] / self.price[0, i] * r.uniform(.2, 9)), public_at=self.days[t + 8]) for i, s in enumerate(self.syms) for t in range(0, self.T - 9, 11)])
        x = 16 + 5 * np.sin(np.arange(self.T) / 60) + r.normal(0, 1.2, self.T)
        store.put("series", [dict(name="VIX", day=d, value=float(v), public_at=d) for d, v in zip(self.days, x)])
        store.put("series", [dict(name="HY", day=d, value=float(3.4 + .5 * np.sin(k / 90)), public_at=d) for k, d in enumerate(self.days)])
        r2, people = np.random.default_rng(9), []
        for t in range(0, self.T, 3):
            for i in np.argsort(self.skill[t] * .3 + r2.normal(size=self.n))[-4:]:
                people.append(dict(kind="congress", sym=self.syms[i], person=f"m{r2.integers(40)}", public_at=self.days[t], place=None))
        for t in range(5, self.T, 63):
            for who in range(12):
                for k, i in enumerate(np.argsort(self.skill[t] * .3 + r2.normal(size=self.n))[-10:]):
                    people.append(dict(kind="investors", sym=self.syms[i], person=f"f{who}", public_at=self.days[t] + "T16:30:00", place=k + 1))
        store.put("people", people)
        store.set("congress_until", self.days[-1])
        store.set("covers", {k: self.days[0] for k in ("filings", "insiders", "shorts", "guidance", "news", "congress", "investors")} | {"crowd": self.days[-300]})
        store.set("news_read", {s: self.days[::5] + [self.days[-1]] for s in self.syms})
        store.set("theme_parts", self.themes())
        store.set("sp500", dict(day=self.days[0], syms=self.big()))
        self.radar(store)
        store.commit()

    def themes(self):
        """The real theme names, with made-up companies in them."""
        from . import themes
        r = np.random.default_rng(3)
        return {t["name"]: {self.syms[int(k)]: round(float(r.uniform(.2, 1)), 2) for k in r.choice(self.n, 6, replace=False)} for t in themes.load()}

    def radar(self, store):
        from . import radar, themes
        r = np.random.default_rng(21)
        names, base = [t["name"] for t in themes.load()], {}
        months = sorted({str(cal.last_first_saturday(d)) for d in self.days[-300:]})
        for k, mth in enumerate(months):
            raw = {}
            for j, n in enumerate(names):
                b = base.setdefault((n), {q: r.normal(0, .35) for q in themes.LABELS})
                raw[n] = {q: float(b[q] + .05 * np.sin(k / 3 + j) + r.normal(0, .03)) for q in themes.LABELS}
                raw[n] |= {q: float(np.log1p(max(0, round(3 + 6 * raw[n][q])))) for q in ("offerings", "insider_selling")}       # these two are counts
            radar.save(store, raw, {}, dt.date.fromisoformat(mth))
        self.openings(store)
        self.offers(store)
        store.set("suggested_themes", [dict(phrase="liquid cooling loops", companies=9, before=2), dict(phrase="synthetic aviation fuel", companies=6, before=1)])


    def openings(self, store):
        """Made-up companies on their way to the stock market, one for every step."""
        end = dt.date.fromisoformat(self.days[-1])
        far, d = lambda n: str(end + dt.timedelta(n)), lambda n: str(cal.add_days(end, n))
        paper = lambda n: dict(day=far(n), url="https://example.com/papers")
        way = lambda name, day, **kw: dict(cik=1, name=name, sym=None, exchange=None, papers=paper(day), newer=None, secret=None, gone=None, final=None) | kw
        store.set("ipos_watch", [dict(key="chat", name="Sample Chat", what="A made-up chat app", sec="Sample Chat"), dict(key="robot", name="Example Robots", what="Makes made-up robots", sec="Example Robots"),
                                 dict(key="think", name="Made-up Minds", what="A made-up AI", sec="Made-up Minds", secret=far(-150), note="It hopes to open next spring, says a made-up newspaper.", day=far(-20), source="The Example Times", url="https://example.com/minds"),
                                 dict(key="games", name="Invented Games", what="Makes made-up games", sec="Invented Games", note="Its boss says that there is no hurry.", day=far(-90)[:7], source="The Example Times", url="https://example.com/games"),
                                 dict(key="pay", name="Pretend Pay", what="Made-up payments", sec="Pretend Pay"),
                                 dict(key="old", name="Raven Circuits", what="Made-up chips", sec="Raven Circuits", sym="ZABE", opened=d(-60), offer=150.0, source="The Example Times", url="https://example.com/raven"),
                                 dict(key="new", name="Copper Labs", what="A made-up lab", sec="Copper Labs", sym="ZADZ", opened=d(-120), offer=250.0, source="The Example Times", url="https://example.com/copper")])
        store.set("ipos", dict(day=str(end), at=f"{end}T06:20:00", missed=[], asked={}, dates_day=str(end), papers=dict(robot=way("Example Robots, Inc.", -12, newer=paper(-5)), old=way("Raven Circuits, Inc.", -112), new=way("Copper Labs, Inc.", -199)),
                               news=dict(think=dict(title="Made-up Minds talks to made-up banks about its IPO", url="https://example.com/banks", site="example.com", day=far(-9))),
                               dates=[dict(name="Sample Chat, Inc.", day=d(8), sym="CHAT", exchange="Example Exchange", price="21.00-24.00", usd=9e8), dict(name="Nowhere Airlines Corp", day=d(12), sym="NOWH", exchange="Example Exchange", price="14.00-16.00", usd=7e8)]))

    def offers(self, store):
        """A made-up swap that ends in some days, and four made-up offers that pay money: one to wait for, one whose day to buy is the next one, one to tell the broker about, and one that is over. One more is left
        out, because its made-up country keeps a part. And seven older ones, with every ending that there is, for the practice account that does nothing else."""
        end = dt.date.fromisoformat(self.days[-1])
        far, d = lambda n: str(end + dt.timedelta(n)), lambda n: str(cal.add_days(end, n))
        a, b, x, y, v, w = [i for i in np.argsort(-self.usd[-1]) if np.isfinite(self.price[-20:, i]).all() and 20 < self.price[-1, i] < 300][5:11]
        now = lambda i, back=0: float(self.price[-1 - back, i])
        one = lambda i, **kw: dict(cik=9000000 + int(i), company=self.names[i], sym=self.syms[i], raised=[], ratio=None, ratio_day=None, off=None, morning=False, moved=[], papers=[], first=True, filed=far(-24), url="https://example.com/offer",
                                   repriced=[], paid=None, part=None, value=None, value_day=None, many=False) | kw
        both = {"one": one(a, id="one", kind="swap", new=self.syms[b], daughter=self.names[b], per=1.0, dollar=1.0753, limit=round(1.1 * now(a) / now(b), 4), end=d(8), planned=d(5), moved=[[far(-2), d(8)]], filed=far(-14),
                           book="https://example.com/terms"),
                "two": one(x, id="two", kind="range", low=round(now(x) * 1.01, 1), high=round(now(x) * 1.1, 1), end=d(17), planned=d(17), filed=far(-14)),
                "three": one(y, id="three", kind="price", low=round(now(y) * 1.05, 1), high=round(now(y) * 1.05, 1), end=d(6), planned=d(6), repriced=[[far(-3), round(now(y) * .98, 1), round(now(y) * .98, 1), round(now(y) * 1.05, 1), round(now(y) * 1.05, 1)]]),
                "four": one(v, id="four", kind="fund", low=None, high=None, part=98.0, value=round(now(v, 1) * 1.08, 2), value_day=d(-6), end=d(3), planned=d(3)),
                "five": one(w, id="five", kind="price", low=round(now(w, 7) * 1.06, 1), high=round(now(w, 7) * 1.06, 1), paid=round(now(w, 7) * 1.06, 1), end=d(-2), planned=d(-2))}
        some = [i for i in np.argsort(-self.usd[-1]) if np.isfinite(self.price[-260:, i]).all() and self.price[-260:, i].min() > 20 and self.price[-260:, i].max() < 400 and i not in (a, b, x, y, v, w)]
        for i, (key, ago, kind, low, high, paid, off, longer) in zip(some, (("six", 230, "range", 1.00, 1.10, 1.07, 0, 0), ("seven", 195, "price", 1.08, 1.08, 1.08, 0, 0), ("eight", 160, "range", .98, 1.09, 0, 15, 0), ("nine", 130, "price", 1.01, 1.01, 1.01, 0, 0),
                                                                            ("ten", 100, "fund", 1.10, 1.10, 1.09, 0, 0), ("eleven", 75, "range", 1.02, 1.12, 1.03, 0, 10), ("twelve", 48, "price", 1.06, 1.06, 1.06, 0, 0))):
            was, last = now(i, ago), d(20 - ago)
            both[key] = one(i, id=key, kind=kind, filed=d(-ago), planned=last, end=d(20 - ago + longer), moved=[[last, d(20 - ago + longer)]] if longer else [], off=d(off - ago) if off else None, paid=round(was * paid, 2) or None,
                            **(dict(part=98.0, value=round(was * low / .98, 2), value_day=d(-ago - 1)) if kind == "fund" else dict(low=round(was * low, 1), high=round(was * high, 1))))
        z = some[7]
        both["left"] = one(z, id="left", kind="price", low=round(now(z) * 1.05, 1), high=round(now(z) * 1.05, 1), end=d(9), planned=d(9), tax="subject to Exampleland withholding tax at a rate of 25%")
        store.set("special", dict(day=str(end), at=f"{end}T06:21:00", until=str(end), missed=None, seen=11, books=[], odd=[], offers=both))
        store.set("swaps_watch", [dict(name="Sample Motors", sym="SMPL", cik=1, what="It wants to join its made-up business with parts with another made-up company. Its owners will be able to trade their shares for shares of that one. Whoever owns fewer than 100 and "
                                        "trades all of them goes first.", when="next spring", late=far(120), day=far(-20), source="The Example Times", url="https://example.com/motors")])


def small_market(**kw):
    """The made-up world as a Market with adjusted prices, no filings or news."""
    w = World(**{**dict(n=90, years=2.4), **kw})
    c = w.price
    p = np.vstack([c[:1], c[:-1]])
    p = np.where(np.isfinite(p), p, c)
    o = p + (c - p) * .3
    avg = (o + c) / 2
    ind = sorted(set(w.industry))
    return Market(w.days, w.syms, o, np.maximum(o, c) * 1.004, np.minimum(o, c) * .996, c, w.usd / c, c, np.where(np.isfinite(c), w.usd, np.nan),
                  w.spy, w.spy * .9995, avg=avg, names=w.names, sector=w.sector, sectors=SECTORS,
                  industry=[ind.index(x) for x in w.industry], industries=ind, sp500=np.isin(w.syms, w.big()))


class DemoGather:
    """Stands in for the real sources. Everything is already in the database, with the time it became public."""
    demo = True

    def __init__(self, store=None):
        self.store = store

    def prices(self, until):
        pass


def morning(d):
    """6:15 AM Eastern on a given day."""
    d = cal.as_date(d)
    return dt.datetime(d.year, d.month, d.day, 6, 15, tzinfo=cal.ET)


def mornings(first, last):
    """Every Tuesday to Saturday that follows a trading day."""
    d, out = cal.as_date(first), []
    while d <= cal.as_date(last):
        if cal.is_open(d - dt.timedelta(1)):
            out.append(morning(d))
        d += dt.timedelta(1)
    return out


def told(o, day):
    """A made-up offer as its papers told it by the morning of a day."""
    o = dict(o, moved=[m for m in o["moved"] if m[0] < day], repriced=[r for r in o["repriced"] if r[0] < day], off=o["off"] if o["off"] and o["off"] < day else None)
    o["end"] = o["moved"][-1][1] if o["moved"] else o["planned"]
    return dict(o, paid=o["paid"] if o["end"] < day else None)


def play(store, cfg, days=252, say=lambda *a: None, world=None, market=None):
    """Run the real engine once for every morning of the last year of the made-up world."""
    from . import load, offers
    from .run import Engine
    w = world or World()
    if not store.rows("SELECT 1 FROM prices LIMIT 1"):
        w.fill(store)
    m = market or load.market(store, cfg, w.days[-1], keep=w.syms, rows=5000)
    runs, papers = mornings(w.days[-days - 1], cal.as_date(w.days[-1]) + dt.timedelta(1)), store.get("special")
    for k, now in enumerate(runs):
        e = Engine(store, cfg, now, DemoGather(store), say=lambda *a: None, market=m)
        e.show = k == len(runs) - 1                               # the list of ideas is only needed for the last day
        e.run()
        if papers:
            store.set("special", papers | dict(offers={i: told(o, str(now.date())) for i, o in papers["offers"].items() if o["filed"] < str(now.date())}))
            offers.step(store, cfg, now, say=lambda *a: None)
        if k % 50 == 0:
            say(f"  demo: day {k} of {len(runs)}")
    return w, m
