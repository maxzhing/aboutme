"""Fetches everything a run needs, from the cheapest question to the most expensive one. One broken source never stops a run."""
import json
import re
import tomllib
from collections import defaultdict
from datetime import timedelta

import numpy as np
import pandas as pd

from . import cal, config, history, text
from .book import OLD_BOOK, PEOPLE_DAYS
from .sources import EVERY, Down, NotYet, SourceError, X, save


class Patience:
    """One missing document is skipped and tried again on the next run. Several refusals in a row mean that the site wants us to stop."""

    def __init__(self, most=5):
        self.most, self.row = most, 0

    def ask(self, call):
        try:
            x = call()
        except Down:
            raise
        except SourceError as e:
            self.row += 1
            if self.row >= self.most:
                raise Down(f"{e}, {self.most} times in a row")
            return None
        self.row = 0
        return x


class Gather:
    """The real sources. The demo has its own class with the same four methods."""
    demo = False
    batch = 100                                                    # stocks between two saves, so a first run that is cut off keeps what it has read

    def __init__(self, store, cfg, now, say=print, make=None):
        self.store, self.cfg, self.now, self.say = store, cfg, now, say
        self.src = {}
        for cls in EVERY:
            self.src[cls.name] = cls(cfg, store=store) if cls is X else cls(cfg)
        if make:
            self.src.update(make)
        self.reader = None

    # ---- plumbing --------------------------------------------------------------------------------
    def stamp(self):
        return self.now.strftime("%Y-%m-%dT%H:%M:%S")

    def safe(self, name, work):
        """Run one source. Whatever goes wrong is written down and shown in the app."""
        s = self.src[name]
        why = s.ready()
        if why:
            self.store.health(name, "off", why, 0, self.stamp())
            return None
        try:
            n = work(s)
            self.store.health(name, True, "", n or 0, self.stamp())
            return n
        except NotYet as e:
            self.store.health(name, "waiting", str(e), 0, self.stamp())
        except (SourceError, KeyError, ValueError, TypeError, IndexError) as e:
            self.store.health(name, False, str(e) if isinstance(e, SourceError) else f"{s.label} sent something unexpected ({type(e).__name__})", 0, self.stamp())
        finally:
            self.store.commit()
        return None

    def covers(self, kind, day):
        c = self.store.get("covers", {})
        c[kind] = min(str(day), c.get(kind, "9999"))
        self.store.set("covers", c)

    # ---- stage 1: prices and company math ------------------------------------------------------------
    def prices(self, until):
        have = {r[0] for r in self.store.rows("SELECT DISTINCT day FROM prices WHERE src='massive'")}
        want = [d for d in cal.range_days(cal.add_days(until, -(self.cfg["sources"]["first_load_days"] - 1)), until) if str(d) not in have]

        def massive(s):
            n = 0
            for k, d in enumerate(reversed(want), 1):              # newest first, so a cut-off first load is already useful
                try:
                    n += save(self.store, s.day(d))
                except NotYet:
                    if k == 1:
                        raise
                    break                                           # older than the free plan goes
                self.store.set("loading", dict(done=k, total=len(want)) if len(want) > 5 else None)
                self.store.commit()
                if len(want) > 5 and k % 10 == 0:
                    self.say(f"  prices: {k} of {len(want)} days")
            self.store.set("loading", None)
            week = str(cal.last_saturday(self.now.date()))
            if self.store.get("companies_week") != week:
                n += save(self.store, s.companies(week))
                self.store.set("companies_week", week)
            since = self.store.get("actions_until") or str(cal.add_days(until, -self.cfg["sources"]["first_load_days"]))
            n += save(self.store, s.actions(cal.add_days(since, -3), until))
            self.store.set("actions_until", str(until))
            # splits and dividends of the next trading day. They were announced long ago, and the visits need them to know what the account is worth
            self.store.set("ahead", [[str(r.about_date), r.key, r.value["kind"], r.value["value"]] for r in s.actions(self.now.date(), cal.fill_day(self.now))])
            return n
        got = self.safe("massive", massive)

        def backup(s):
            index = self.store.get("sp500")
            weekly = not index or index["looked"] <= str(cal.add_days(until, -5))
            if weekly:                                                                # which companies are in the S&P 500, once a week
                self.store.set("sp500", dict(zip(("day", "syms"), s.members(until)), looked=str(until)))
            last = self.store.rows("SELECT MAX(day) FROM prices WHERE src='backup'")[0][0]
            if last and (last >= str(until) or have and got is not None and not weekly):
                return self.forgotten() if self.store.get("compared") != last else 0
            rows = list(s.fetch(cal.as_date(until) - timedelta(1250), until))
            self.restate(rows, last)
            self.store.db.execute("DELETE FROM prices WHERE src='backup'")      # this file restates its own past after every dividend
            n = save(self.store, rows)
            return n + save(self.store, s.fund()) + save(self.store, s.vix()) + self.forgotten()
        self.say("  backup prices")
        self.safe("usdata", backup)
        self.labels()

    def restate(self, rows, last):
        """The backup file changes old prices after a split or dividend. Turn that into a change in share count, so held stocks keep their value."""
        if not last or self.store.rows("SELECT 1 FROM prices WHERE src='massive' LIMIT 1"):
            return
        old = dict(self.store.rows("SELECT sym, c FROM prices WHERE src='backup' AND day=?", (last,)))
        nxt = str(cal.next_day(last))
        for r in rows:
            if r.about_date == last and r.key in old and abs(old[r.key] / r.value["c"] - 1) > 1e-4:
                self.store.put("actions", [dict(sym=r.key, day=nxt, kind="adjust", value=old[r.key] / r.value["c"], src="backup")])

    def forgotten(self):
        """The main price service forgets a few spin-offs and special dividends. The stock then seems to fall on a day when its owners lost nothing. The backup file has them
        inside its prices. So where the backup did much better on a day and the gap is still there a day later, its owners were given something worth the difference."""
        q = "SELECT day, sym, c FROM prices WHERE src=? AND day>=? AND sym IN (SELECT value FROM json_each(?))"
        first, syms = self.store.rows("SELECT MIN(day) FROM prices WHERE src='massive'")[0][0], json.dumps((self.store.get("sp500") or {}).get("syms") or [])
        if not first:
            return 0
        main, back = (pd.read_sql_query(q, self.store.db, params=(x, first, syms)).pivot(index="day", columns="sym", values="c") for x in ("massive", "backup"))
        self.store.set("compared", self.store.rows("SELECT MAX(day) FROM prices WHERE src='backup'")[0][0])
        days, names = main.index.intersection(back.index), main.columns.intersection(back.columns)
        if len(days) < 3 or not len(names):
            return 0
        main, back = main.loc[days, names].ffill().to_numpy(float), back.loc[days, names].ffill().to_numpy(float)
        gap, at, taken = (back[1:] / back[:-1]) / (main[1:] / main[:-1]), {s: i for i, s in enumerate(names)}, set()
        for s, d, kind, x in self.store.rows("SELECT sym, day, kind, value FROM actions WHERE day>? AND day<=? AND kind IN ('split','dividend')", (days[0], days[-1])):
            t = days.searchsorted(d) - 1
            if s in at:
                gap[t, at[s]] *= 1 / x if kind == "split" else max(.05, 1 - x / main[t, at[s]])
                taken |= {(t, at[s])} if kind == "split" else set()
        least, slip, n = 1 + self.cfg["sources"]["forgotten_gap"], 1 + self.cfg["sources"]["forgotten_gap"] / 2, 0
        for i, s in enumerate(names):
            for t in range(len(gap) - 2, -1, -1):                          # the newest first
                x = gap[t, i]
                if not x >= least or (t, i) in taken or not np.nanprod(gap[max(0, t - 1):t + 2, i]) >= slip or not 1 / 1.1 < np.nanprod(gap[t + 1:, i]) < 1.1:
                    continue                                               # it was a slip in the backup, or the ticker belonged to another company then
                gap[t, i] = 1
                n += self.store.put("actions", [dict(sym=s, day=days[t + 1], kind="split", value=round(x, 4), src="backup")])
                self.owed(s, days[t + 1], main[t, i] * (1 - 1 / x))
        return n

    def owed(self, sym, day, usd):
        """The practice accounts that held it on that day get the value now, like a dividend that comes late. A day that isn't booked yet needs nothing: it comes with the split."""
        held = any(p["since"] < day for a in (self.store.get("accounts") or {}).values() for h in a["halves"].values() for q, p in h["pos"].items() if q == sym)
        if held and day <= (self.store.get("last_day") or ""):
            nxt = str(cal.fill_day(self.now))
            self.store.put("actions", [dict(sym=sym, day=nxt, kind="late", value=round(usd, 4), src="backup")])
            self.store.set("ahead", (self.store.get("ahead") or []) + [[nxt, sym, "late", round(usd, 4)]])

    def labels(self):
        """Names, sectors and the 70 or so industries, from the free company list."""
        if self.store.get("labels_done") == self.store.rows("SELECT COUNT(DISTINCT sym) FROM prices WHERE day>=?", (str(cal.add_days(self.now.date(), -10)),))[0][0]:
            return
        try:
            lab = history.labels()
        except OSError:
            return
        have = {r["sym"]: r for r in self.store.dicts("SELECT * FROM companies")}
        rows = []
        for (s,) in self.store.rows("SELECT DISTINCT sym FROM prices"):
            name, sector, industry = lab.get(s.lower().replace(".", "-"), (None, None, None))
            r = have.get(s) or dict(sym=s, cik=None, name=None, type=None, sic=None, sector=None, industry=None, joined=None, gone=None)
            r.update(name=r["name"] or name or s, sector=r["sector"] or sector, industry=industry or r["industry"])
            rows.append(r)
        self.store.put("companies", rows, replace=True)
        self.store.set("labels_done", self.store.rows("SELECT COUNT(DISTINCT sym) FROM prices WHERE day>=?", (str(cal.add_days(self.now.date(), -10)),))[0][0])
        self.store.commit()

    def moved(self, old, new):
        """A company that reorganizes can get a new SEC number. Its history comes along, so its numbers don't start from zero."""
        if old:
            self.store.db.execute("INSERT OR IGNORE INTO facts(cik, concept, start, end, value, filed, form) SELECT ?, concept, start, end, value, filed, form FROM facts WHERE cik=?", (new, old))
            self.store.db.execute("UPDATE filings SET cik=? WHERE cik=?", (new, old))
            self.store.db.execute("UPDATE OR IGNORE insiders SET cik=? WHERE cik=?", (new, old))

    def company_math(self, syms):
        """Financials, filings, insider trades, short interest and the economy's numbers."""
        until = self.now.date()
        self.say(f"  company numbers for {len(syms)} stocks")

        def sec(s):
            n = 0
            ciks = {r["sym"]: r["cik"] for r in self.store.dicts("SELECT sym, cik FROM companies")}
            if any(not ciks.get(x) for x in syms) or self.store.get("ciks_month") != str(until)[:7]:
                for t, c, _ in s.tickers():
                    if t in ciks and ciks[t] != c:
                        self.moved(ciks[t], c)
                        ciks[t] = c
                        self.store.db.execute("UPDATE companies SET cik=? WHERE sym=?", (c, t))
                self.store.set("ciks_month", str(until)[:7])
            want = [ciks[x] for x in syms if ciks.get(x)]
            loaded = {r[0] for r in self.store.rows("SELECT DISTINCT cik FROM facts")}
            new = [c for c in want if c not in loaded]
            if len(new) > 700:                                     # one big file beats hundreds of calls
                n += save(self.store, s.bulk(new, lambda what, a, b: None))
            elif new:
                for k, c in enumerate(new, 1):
                    try:
                        n += save(self.store, s.facts(c))
                    except Down:
                        raise
                    except SourceError:                            # some companies have no numbers on file
                        pass
                    if k % 100 == 0:
                        self.say(f"  company history: {k} of {len(new)}")
                        self.store.commit()
            for x, old in self.cfg["old_sec_numbers"].items():
                if ciks.get(x) in new and ciks[x] != old:
                    n += save(self.store, s.facts(old))
                    self.moved(old, ciks[x])
            checked, form4, patience = self.store.get("filings_checked", {}), self.store.get("form4_read", {}), Patience()

            def keep():
                self.store.set("filings_checked", checked)
                self.store.set("form4_read", form4)
                self.store.commit()
            try:
                for k, x in enumerate(syms, 1):
                    if k % self.batch == 0:
                        keep()
                        if n:
                            self.say(f"  company filings: {k} of {len(syms)}")
                    c = ciks.get(x)
                    if not c or checked.get(x) == str(until):
                        continue
                    got = patience.ask(lambda c=c: s.company(c))
                    if got is None:
                        continue
                    info, rows, forms4 = got
                    before = {r[0] for r in self.store.rows("SELECT id FROM filings WHERE cik=?", (c,))}
                    n += save(self.store, rows)
                    self.store.db.execute("UPDATE companies SET sic=?, sector=COALESCE(?, sector) WHERE sym=?", (info["sic"], info["sector"], x))
                    if before and any(r.value["form"] in ("10-K", "10-Q") and r.value["id"] not in before for r in rows):
                        n += save(self.store, s.facts(c))              # new numbers were filed
                    if x in form4:                                     # its insider trades are followed one by one
                        n += self.form4s(s, c, forms4, form4[x])
                        form4[x] = str(until)
                    checked[x] = str(until)
            finally:
                keep()
            self.covers("filings", until - timedelta(400))
            n += self.lost(s, want, until, patience)
            for i, url in self.store.rows(f"""SELECT id, url FROM filings WHERE form IN ('SC 13D','SCHEDULE 13D') AND read=0 AND public_at>=?
                                              AND cik IN ({','.join('?' * len(want))})""", (str(until - timedelta(130)), *want)):
                about = patience.ask(lambda url=url: s.about(url))
                if about:                                          # it counts for the company whose shares were bought, not for the one that bought them
                    self.store.db.execute("UPDATE filings SET cik=?, read=1 WHERE id=?", (about, i))
            return n
        self.safe("sec", sec)
        have, want, y, q = self.store.get("insiders_quarters", []), [], until.year, (until.month - 1) // 3 + 1
        for _ in range(3):
            y, q = (y, q - 1) if q > 1 else (y - 1, 4)
            want.append(f"{y}Q{q}")
        if set(want) - set(have) and self.store.get("insiders_tried") != str(until):
            def quarters(s):
                n = 0
                for k in reversed(want):
                    if k not in have:
                        try:
                            n += save(self.store, s.insider_quarter(int(k[:4]), int(k[5])))
                        except Down:
                            raise
                        except SourceError:                        # the newest quarter comes out a few weeks after it ends
                            break
                        have.append(k)
                self.store.set("insiders_quarters", have)
                self.store.set("insiders_tried", str(until))
                if have:
                    last, first = max(have), min(have)
                    self.store.set("insiders_until", f"{last[:4]}-{('03-31', '06-30', '09-30', '12-31')[int(last[5]) - 1]}")
                    self.covers("insiders", f"{first[:4]}-{('01', '04', '07', '10')[int(first[5]) - 1]}-01")
                return n
            self.safe("sec", quarters)
        self.safe("fred", lambda s: save(self.store, s.fetch(until - timedelta(400))))

        def shorts(s):
            last = self.store.rows("SELECT MAX(day) FROM shorts")[0][0]
            n = save(self.store, s.fetch((cal.as_date(last) + timedelta(1)) if last else until - timedelta(70), until))
            if self.store.rows("SELECT 1 FROM shorts LIMIT 1"):
                self.covers("shorts", until - timedelta(60))
            return n
        self.safe("finra", shorts)

        def people(s):
            rows = list(s.fetch(until - timedelta(OLD_BOOK)))
            if rows:
                self.covers(s.name, until - timedelta(OLD_BOOK - PEOPLE_DAYS))
                self.store.set(f"{s.name}_until", max(r.public_at for r in rows)[:10])
            return save(self.store, rows)
        for name in ("congress", "investors"):
            self.safe(name, people)
        self.safe("finnhub", lambda s: save(self.store, s.fetch(until - timedelta(7))))

    def lost(self, s, ciks, until, patience):
        """Since the end of April 2026, the SEC's list of all numbers leaves out some reports, mostly those that a company files together with its subsidiaries.
        They are read one by one."""
        since, have, ciks, empty = str(until - timedelta(400)), defaultdict(set), set(ciks), self.store.get("reports_empty", [])
        for c, d in self.store.rows("SELECT DISTINCT cik, filed FROM facts WHERE filed>=?", (since,)):
            have[c].add(d)
        n, k = 0, 0
        for i, c, url, form, at in self.store.rows("SELECT id, cik, url, form, public_at FROM filings WHERE form IN ('10-K','10-Q') AND public_at>=? ORDER BY public_at", (since,)):
            if c not in ciks or i in empty or not url or have[c] & {str(cal.as_date(at) + timedelta(d)) for d in range(5)}:
                continue
            got = patience.ask(lambda: s.report(c, url, form, at))
            if got:
                n, k = n + save(self.store, got), k + 1
            elif got is not None:
                empty.append(i)                                    # a report without numbers that a computer can read
        self.store.set("reports_empty", empty)
        if k:
            self.say(f"  {k} reports were missing from the SEC's list of numbers and were read one by one")
        return n

    def form4s(self, s, cik, forms4, since):
        return sum(save(self.store, s.form4(cik, acc, doc, at)) for acc, doc, at in forms4 if at[:10] >= since)

    def insiders(self, s, syms):
        """The SEC's file of all insider trades ends with the last quarter. For the best ideas and everything held, read the ones since."""
        read, n = self.store.get("form4_read", {}), 0
        ciks = {r["sym"]: r["cik"] for r in self.store.dicts("SELECT sym, cik FROM companies")}
        for x in syms:
            if x not in read and ciks.get(x):
                n += self.form4s(s, ciks[x], s.company(ciks[x])[2], self.store.get("insiders_until") or str(self.now.date() - timedelta(95)))
                read[x] = str(self.now.date())
                self.store.set("form4_read", read)
        return n

    def serious(self, v):
        """Buyouts, auditors, delisting and fraud matter for every stock, because the Rider and short term can pick any of them."""
        self.reader = self.reader or text.Reader()
        only, syms, patience = "AND form LIKE '8-K%' AND (items LIKE '%1.01%' OR items LIKE '%3.01%' OR items LIKE '%4.01%' OR items LIKE '%8.01%')", list(v.syms), Patience()

        def work(s):
            n = 0
            for k in range(0, len(syms), self.batch):
                found = defaultdict(list)
                try:
                    n += self.filing_text(s, v, syms[k:k + self.batch], found, only, patience)
                finally:
                    self.read(v, found)
                    self.store.commit()
                if n > 200:
                    self.say(f"  serious filings: {min(k + self.batch, len(syms))} of {len(syms)} stocks, {n} read")
            return n
        self.safe("sec", work)

    # ---- stage 2: news and filing text ---------------------------------------------------------------
    def news(self, v, syms):
        self.reader = self.reader or text.Reader()
        self.say(f"  news for {len(syms)} stocks")
        since = self.now.date() - timedelta(30)
        found = defaultdict(list)
        done = self.store.get("news_read", {})

        def finnhub(s):
            n = 0
            for x in syms:
                line = done.get(x) or []
                start = cal.as_date(line[-1]) - timedelta(1) if line else since
                got = list(s.news(x, start, self.now.date()))
                found[x] += got
                done.setdefault(x, []).append(str(self.now.date()))
                done[x] = sorted(set(done[x]))[-60:]
                n += len(got)
            return n
        self.safe("finnhub", finnhub)

        def gdelt(s):
            n = 0
            for x in syms[:self.cfg["sources"]["gdelt_top"]]:
                got = list(s.news(x, text.short_name(v.names[v.at[x]]), self.now.date() - timedelta(3)))
                found[x] += got
                n += len(got)
            return n
        self.safe("gdelt", gdelt)
        self.safe("sec", lambda s: self.filing_text(s, v, syms, found))
        self.safe("sec", lambda s: self.insiders(s, syms))
        self.safe("x", lambda s: self.voices(s, v, syms[:10], found))
        self.read(v, found)
        self.store.set("news_read", done)
        if done:
            self.covers("news", min(d[0] for d in done.values() if d))
        self.store.commit()

    def voices(self, s, v, syms, found):
        """What official and company accounts said about the best ideas. One search for all of them, because every post costs money."""
        with open(config.ROOT / "voices.toml", "rb") as f:
            people = tomllib.load(f)["voice"]
        names = {x: text.short_name(v.names[v.at[x]]) for x in syms}
        who, what = " OR ".join(f"from:{p['x']}" for p in people), " OR ".join(f'"{n}"' for n in names.values())
        got = s.posts(f"({who}) ({what}) lang:en -is:retweet", 10)
        for p in got:
            for x, n in names.items():
                if n.lower() in p["text"].lower():
                    found[x].append(dict(id=f"{p['id']}-{x}", sym=x, public_at=p["at"], source="X", title=p["text"][:280], body="", trust=min(q["trust"] for q in people)))
        return len(got)

    def filing_text(self, s, v, syms, found, only="", patience=None):
        """Read new 8-Ks and offerings once: what happened, and did it change its forecast? Read new 10-Ks for customers and themes."""
        n, patience = 0, patience or Patience()
        names = {text.short_name(v.names[i]).lower(): x for x, i in v.at.items()}
        ciks = {r["sym"]: r["cik"] for r in self.store.dicts("SELECT sym, cik FROM companies")}
        for x in syms:
            c, since = ciks.get(x) or -1, str(self.now.date() - timedelta(100))
            notes = "FROM filings WHERE cik=? AND read=0 AND public_at>=? AND form IN ('424B2', '424B3')"
            if not only and self.store.rows(f"SELECT COUNT(*) {notes}", (c, since))[0][0] > 12:      # a bank that sells notes every day isn't offering shares
                self.store.db.execute(f"UPDATE filings SET read=1, text='debt' WHERE id IN (SELECT id {notes})", (c, since))
            rows = self.store.dicts(f"SELECT * FROM filings WHERE cik=? AND read=0 AND public_at>=? {only} ORDER BY public_at DESC LIMIT 12", (c, since))
            for r in rows:
                form, items = r["form"], r["items"] or ""
                tag = ""
                worth = form.startswith(("424B", "S-1", "F-1")) or form.startswith("8-K") and any(i in items for i in ("1.01", "2.02", "3.01", "4.01", "7.01", "8.01")) or form == "10-K"
                if worth and r["url"]:
                    body = patience.ask(lambda: s.text(r["url"]))
                    if body is None:
                        continue                                   # still unread, so the next run tries it again
                    if form == "10-K":
                        for c, part in text.customers_in(body, names).items():
                            if c != x:
                                self.store.put("links", [dict(sym=x, customer=c, share=part, public_at=r["public_at"])])
                        self.theme_shares(x, body)
                    else:
                        tag = text.tag_filing(form, items, body, v.names[v.at[x]])
                    if form.startswith("8-K") and "2.02" in items:
                        try:
                            body = s.press_release(r["url"]) or body
                        except SourceError:
                            pass
                        g = text.guidance_from(body)
                        self.covers("guidance", self.now.date() - timedelta(90))
                        if g:
                            word = "raises" if g > 0 else "cuts"
                            found[x].append(dict(id=f"sec-{r['id']}", sym=x, public_at=r["public_at"], source="sec", kind="filing", title=f"{v.names[v.at[x]]} {word} its full-year guidance", body=""))
                    n += 1
                self.store.db.execute("UPDATE filings SET read=1, text=? WHERE id=?", (tag, r["id"]))
        return n

    def theme_shares(self, sym, body):
        """How much of a company's business is in a theme: halfway between the starting estimate and how often its 10-K talks about it."""
        from . import themes
        all_ = themes.load()
        parts = self.store.get("theme_parts") or {}
        for t in all_:
            if sym in t["companies"]:
                parts.setdefault(t["name"], {})[sym] = round((float(t["companies"][sym]) + themes.mentions(body, t)) / 2, 3)
                self.store.set("theme_parts", parts)

    def read(self, v, found):
        """Turn raw stories into impulses."""
        sales = v.book.fact(v.syms, "sales_ttm") if v.book is not None else np.full(v.n, np.nan)
        wiggle = v.own_vol / np.sqrt(252)
        for x, stories in found.items():
            i = v.at[x]
            old = self.store.dicts("SELECT id, title FROM stories WHERE sym=? AND public_at>=?", (x, str(self.now.date() - timedelta(30))))
            seen = {r["id"] for r in old}

            def already(g, i=i):
                k = int(np.searchsorted(v.days, g["public_at"][:10], "right" if g["public_at"][11:16] >= "16:00" else "left")) - 1      # the last close before the story came out
                k = max(0, min(k, v.t))
                move = v.f[-1, i] / v.f[k, i] - v.spy[-1] / v.spy[k]
                return float(move / wiggle[i]) if wiggle[i] > 0 and np.isfinite(move) else 0.0
            fresh = [s for s in stories if s["id"] not in seen]
            rows = text.read(fresh, x, v.names[i], self.reader, sales[i], [r["title"] for r in old], already)
            self.store.put("stories", [r for r in rows if r["about"] > 0])

    # ---- stage 3: posts and tweets ---------------------------------------------------------------------
    def crowd(self, v, syms, held):
        self.reader = self.reader or text.Reader()
        self.say(f"  posts for {len(syms)} stocks")
        day = str(self.now.date())
        posts = defaultdict(list)

        def collect(s):
            n = 0
            for x in syms:
                got = list(s.posts(x))
                posts[x] += got
                n += len(got)
            return n
        self.safe("bluesky", collect)
        self.safe("stocktwits", collect)

        def tweets(s):
            n = 0
            each = max(10, s.left() // max(1, 4 * len(syms[:10])))
            for x in list(dict.fromkeys(list(held) + syms[:10])):
                got = s.posts(f"${x} lang:en -is:retweet", each)
                posts[x] += got
                n += len(got)
            return n
        self.safe("x", tweets)
        rows = []
        for x, ps in posts.items():
            r = summarize(ps, day, self.reader)
            if r:
                rows.append(dict(sym=x, day=day, src="all", **r))
        self.store.put("crowd", rows, replace=True)
        if rows:
            self.covers("crowd", day)
        self.store.commit()

    # ---- monthly: the boom radar -------------------------------------------------------------------------
    def radar(self, v):
        from . import radar
        return radar.measure(self, v)


def summarize(posts, day, reader):
    """One day's posts about one stock, after dropping copies and people who post it over and over."""
    seen, by, kept = set(), defaultdict(int), []
    for p in posts:
        k = re.sub(r"\W+", " ", re.sub(r"https?://\S+", "", p["text"].lower())).strip()[:120]
        by[p["author"]] += 1
        if k in seen or by[p["author"]] > 3 or len(re.findall(r"\$[A-Za-z]{1,5}\b", p["text"])) > 6:
            continue
        seen.add(k)
        kept.append(p)
    today = [p for p in kept if p["at"][:10] >= str(cal.as_date(day) - timedelta(1))]
    if not posts:
        return None
    mood = [p.get("label") if p.get("label") is not None else None for p in today]
    tones = iter(reader.tone([p["text"] for p, m in zip(today, mood) if m is None]))
    mood = [m if m is not None else next(tones) for m in mood]
    return dict(posts=len(today), authors=len({p["author"] for p in today}), mood=float(np.mean(mood)) if mood else 0.0, copies=1 - len(kept) / len(posts))
