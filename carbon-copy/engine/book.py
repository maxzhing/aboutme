"""Everything about companies that isn't a price: filings, insider trades, news, posts, themes. Each row has the time it became
public, and a BookView only hands out rows that were public by its cutoff."""
import bisect
from collections import defaultdict
from datetime import date, timedelta

import numpy as np

from .fundamentals import FEATURES, Company

COL = {k: i for i, k in enumerate(FEATURES)}
STALE = 270                      # days after which the last filed numbers no longer count
PEOPLE_DAYS = 90                 # how far back purchases in Congress count
OLD_BOOK = 200                   # days after which a famous investor's last report no longer counts
QUARTER = (75, 105)              # days between two purchases of the same insider that follow a plan
QUIET = 14                       # days without any new report from Congress after which its list counts as missing
TROUBLE_FORMS = ("NT 10-K", "NT 10-Q")
OFFER_FORMS = ("424B1", "424B2", "424B3", "424B4", "424B5", "424B7", "S-1", "F-1")      # an S-3 only registers shares that may be sold one day
SURE_OFFERS = ("424B1", "424B4", "S-1", "F-1")                                          # these sell shares even when nobody has read them yet
FORMS = {"8-K": "Announced something important (form 8-K)", "10-K": "Filed its yearly report", "10-Q": "Filed its quarterly report", "NT 10-K": "Said its yearly report will be late",
         "NT 10-Q": "Said its quarterly report will be late", "SC 13D": "An investor who wants changes bought a big stake", "SCHEDULE 13D": "An investor who wants changes bought a big stake",
         "424B5": "Offered new shares or bonds", "DEFM14A": "Asked shareholders to vote on a buyout"}
SLOW_NEWS = {"guidance up", "guidance down", "contract"}


class Book:
    def __init__(self):
        self.fund = {}                                 # sym -> (filed days, features)
        self.splits = defaultdict(list)                # sym -> [(day, ratio)]
        self.lines = defaultdict(lambda: defaultdict(list))   # kind -> sym -> [(public_at, ...)] kept in order
        self.form4 = {}                                # sym -> the last day its insider trades were read one by one
        self.form4_all = "9999"                        # until this day, everyone's were read
        self.congress_until = "9999"                   # the newest report from Congress that was read
        self.reports = defaultdict(set)                # famous investor -> the times of all reports
        self.since = {}                                # kind -> first day this source covers. Without it the data is missing
        self.stage_line = defaultdict(list)            # theme -> [(public_at, stage)]
        self._ready = False

    def add_company(self, sym, rows, splits=()):
        self.splits[sym] = sorted(splits)
        self.fund[sym] = Company(rows, splits).table()

    def add(self, kind, sym, public_at, *rest):
        self.lines[kind][sym].append((str(public_at), *rest))
        self._ready = False

    def covers(self, kind, since):
        self.since[kind] = min(str(since), self.since.get(kind, "9999"))

    def as_of(self, day):
        if not self._ready:
            for kind in self.lines.values():
                for line in kind.values():
                    line.sort(key=lambda r: r[0] if "T" in r[0] else r[0] + "T98")
            for line in self.stage_line.values():
                line.sort()
            self._ready = True
        return BookView(self, str(day))


class BookView:
    def __init__(self, book, cutoff):
        """cutoff: a day (everything stamped on it counts as public) or an exact time, like the morning a run starts."""
        self.__book = book
        self.day = cutoff[:10]
        self.end = cutoff if "T" in cutoff else cutoff + "T99"
        # Numbers with a date but no time count from the end of that day, so an early run can't use today's.
        self.full = self.day if "T" not in cutoff else (date.fromisoformat(self.day) - timedelta(1)).isoformat()

    def _line(self, kind, sym, days=None):
        line = self.__book.lines[kind].get(sym, ())
        hi = bisect.bisect_right(line, self.end, key=lambda r: r[0] if "T" in r[0] else r[0] + "T98")
        lo = 0 if days is None else bisect.bisect_left(line, self.back(days), key=lambda r: r[0])
        return line[lo:hi]

    def back(self, days):
        return (date.fromisoformat(self.day) - timedelta(days)).isoformat()

    def has(self, kind):
        return self.__book.since.get(kind, "9999") <= self.day

    # ---- filed numbers -----------------------------------------------------------------------------
    def _row(self, sym):
        if sym not in self.__book.fund:
            return None
        filed, table = self.__book.fund[sym]
        i = bisect.bisect_right(filed, self.full) - 1
        if i < 0 or filed[i] < self.back(STALE):
            return None
        return table[i]

    def fact(self, syms, key):
        k = COL[key]
        rows = self._rows(syms)
        return rows[:, k].copy()

    def _rows(self, syms):
        if getattr(self, "_cache", None) is None:
            out = np.full((len(syms), len(FEATURES)), np.nan)
            for i, s in enumerate(syms):
                r = self._row(s)
                if r is not None:
                    out[i] = r
            self._cache = out
        return self._cache

    def _since_filed(self, sym):
        """Splits after the last filing, so a share count matches today's price."""
        filed, _ = self.__book.fund[sym]
        i = bisect.bisect_right(filed, self.full) - 1
        x = 1.0
        for d, r in self.__book.splits.get(sym, ()):
            if filed[i] < d <= self.full:
                x *= r
        return x

    def shares_now(self, syms):
        x = self.fact(syms, "shares")
        for i, s in enumerate(syms):
            if np.isfinite(x[i]) and self.__book.splits.get(s):
                x[i] *= self._since_filed(s)
        return x

    def share_growth(self, syms):
        with np.errstate(all="ignore"):
            g = self.fact(syms, "shares") / self.fact(syms, "shares_year_ago") - 1
        return np.where(np.abs(g) < 1, g, np.nan)            # a change over 100% is a merger or a filing mistake

    def old_price_to_sales(self, v):
        """The stock's own average price-to-sales 1, 2 and 3 years ago."""
        out = np.full((3, v.n), np.nan)
        for j, back in enumerate((252, 504, 756)):
            if v.t < back:
                continue
            day = str(v.days[v.t - back])
            for i, s in enumerate(v.syms):
                if s in self.__book.fund:
                    filed, table = self.__book.fund[s]
                    k = bisect.bisect_right(filed, day) - 1
                    if k >= 0 and table[k, COL["sales_ttm"]] > 0:
                        x = 1.0
                        for d, r in self.__book.splits.get(s, ()):
                            if filed[k] < d <= day:
                                x *= r
                        out[j, i] = v.raw[v.t - back, i] * table[k, COL["shares"]] * x / table[k, COL["sales_ttm"]]
        with np.errstate(all="ignore"):
            return np.nanmean(out, 0)

    # ---- events ------------------------------------------------------------------------------------
    def report_day(self, syms):
        """Day of each company's last earnings release: the 8-K with item 2.02, or else its 10-Q or 10-K."""
        out = []
        for s in syms:
            line = [r for r in self._line("filings", s, 200) if r[1] == "8-K" and "2.02" in r[2] or r[1] in ("10-Q", "10-K")]
            first = [r for r in line if r[1] == "8-K"] or line
            out.append(first[-1][0][:10] if first else None)
        return out

    def guidance(self, syms):
        if not self.has("guidance"):
            return np.full(len(syms), np.nan)
        return np.array([float(np.clip(sum(r[1] for r in self._line("guidance", s, 91)), -1, 1)) for s in syms])

    def insider_buyers(self, syms, days):
        """How many different insiders bought on the open market. Whoever bought a quarter earlier too does it by a plan, mostly with the dividends, so it says nothing."""
        if not self.has("insiders"):
            return np.full(len(syms), np.nan)

        def count(s):
            bought, first = defaultdict(list), date.fromisoformat(self.back(days))
            for r in self._line("insiders", s, days + QUARTER[1]):
                if r[2] == "P":
                    bought[r[1]].append(date.fromisoformat(r[0][:10]))
            return float(sum(any(d >= first and not any(QUARTER[0] <= (d - x).days <= QUARTER[1] for x in line) for d in line) for line in bought.values()))
        return np.array([count(s) if self.knows_insiders(s) else np.nan for s in syms])

    def knows_insiders(self, sym):
        """The SEC's file of everyone's trades ends with the last quarter. After that, a stock counts only if its own forms were read."""
        return max(self.__book.form4_all, self.__book.form4.get(sym, "")) >= self.back(5)

    def officer_sellers(self, sym, days):
        return len({r[1] for r in self._line("insiders", sym, days) if r[2] == "S" and r[3] and not r[4]})

    def congress_buyers(self, syms):
        """How many different members of Congress reported that they bought it."""
        if not self.has("congress") or self.__book.congress_until < self.back(QUIET):
            return np.full(len(syms), np.nan)
        return np.array([float(len({r[1] for r in self._line("congress", s, PEOPLE_DAYS - 1)})) for s in syms])

    def famous_holders(self, syms):
        """How many famous investors have it among their 10 biggest stocks, in the newest report of each."""
        newest = {}
        for who, line in self.__book.reports.items():
            known = [d for d in line if self.back(OLD_BOOK - 1) <= d and (d if "T" in d else d + "T98") <= self.end]
            if known:
                newest[who] = max(known)
        if not self.has("investors") or not newest:
            return np.full(len(syms), np.nan)
        return np.array([float(sum(newest.get(r[1]) == r[0] for r in self._line("investors", s, OLD_BOOK - 1))) for s in syms])

    def short_interest(self, syms):
        if not self.has("shorts"):
            return np.full(len(syms), np.nan)
        sh = self.shares_now(syms)
        out = np.full(len(syms), np.nan)
        for i, s in enumerate(syms):
            line = self._line("shorts", s, 60)
            if line and sh[i] > 0:
                out[i] = line[-1][1] / sh[i]
        return out

    def activist(self, syms):
        if not self.has("filings"):
            return np.full(len(syms), np.nan)
        return np.array([float(any(r[1] in ("SC 13D", "SCHEDULE 13D") for r in self._line("filings", s, 126))) for s in syms])

    def customers(self):
        out = {}
        for s in self.__book.lines["links"]:
            line = self._line("links", s, 450)
            if line:
                newest = line[-1][0]
                out[s] = [(r[1], r[2]) for r in line if r[0] == newest]
        return out

    def trouble(self, sym, days):
        """Late filing, auditor quit, withdrawn financials, or anything that would be an emergency for a held stock. Returns the reason, or None."""
        for r in reversed(self._line("filings", sym, days)):
            if r[1] in TROUBLE_FORMS:
                return "Filed its report late"
            if r[1].startswith("8-K") and "4.02" in r[2]:
                return "Said its old financials can't be relied on"
            if r[1].startswith("8-K") and "4.01" in r[2] and r[3] == "resigned":      # most auditor changes are routine
                return "Its auditor quit"
        return self.emergency(sym, days)

    def buyout(self, sym):
        for r in reversed(self._line("filings", sym, 400)):
            if r[1] in ("DEFM14A", "PREM14A", "SC 14D9") or r[3] == "buyout":        # the buyer files the SC TO-T, so that one says nothing about who gets bought
                return True
        return False

    def offering(self, sym, days):
        return any(r[1] in OFFER_FORMS and (r[3] == "offering" or r[3] is None and r[1] in SURE_OFFERS) for r in self._line("filings", sym, days))

    def emergency(self, sym, days):
        for r in reversed(self._line("filings", sym, days)):
            if r[1].startswith("8-K"):
                if "4.02" in r[2]:
                    return "It said that its past financials can't be relied on"
                if "1.03" in r[2]:
                    return "It filed for bankruptcy"
                if r[3] == "delisting":                          # item 3.01 is also used for moving to another exchange
                    return "It got a delisting notice"
            if r[3] == "fraud":
                return "It was charged with fraud"
        return None

    def next_report(self, sym):
        """The next earnings date, if a source has published one."""
        days = [r[1] for r in self._line("calendar", sym, 120) if r[1] > self.day]
        return min(days) if days else None

    def filed(self, sym):
        """The day its newest financial numbers were filed."""
        if self._row(sym) is None:
            return None
        filed, _ = self.__book.fund[sym]
        return filed[bisect.bisect_right(filed, self.full) - 1]

    def what_is_known(self, sym):
        """The facts behind a stock's score, each with the time it became public: [(text, public_at)], newest first."""
        out = []
        if self.filed(sym):
            out.append(("Financial numbers from its newest report", self.filed(sym)))
        for r in self._line("stories", sym, 30)[-3:]:
            out.append((f"{r[3]} ({'SEC filing' if r[4] == 'sec' else r[4]})", r[0]))
        for r in self._line("filings", sym, 120)[-4:]:
            out.append((FORMS.get(r[1], f"Filed form {r[1]}") if not (r[1].startswith("8-K") and "2.02" in r[2]) else "Reported its earnings", r[0]))
        buys = [r for r in self._line("insiders", sym, 90) if r[2] == "P"]
        if buys:
            n = len({r[1] for r in buys})
            out.append((f"{n} insider{'s' if n > 1 else ''} bought shares in the last 90 days", buys[-1][0]))
        short = self._line("shorts", sym, 60)
        if short:
            out.append(("Newest count of shares sold short", short[-1][0]))
        return sorted(out, key=lambda x: x[1], reverse=True)

    # ---- news and posts ----------------------------------------------------------------------------
    def stories(self, sym, days=30):
        return self._line("stories", sym, days)

    def news_impulse(self, syms, trading_days):
        """Impulses added up. Each one halves every 10 trading days, or every 30 for guidance and contracts."""
        if not self.has("news"):
            return np.full(len(syms), np.nan)
        read = self.__book.lines["news_read"]
        cal = [str(d) for d in trading_days[-130:]]
        out = np.full(len(syms), np.nan)
        for i, s in enumerate(syms):
            if not read.get(s) or not self._line("news_read", s, 14):
                continue                                             # this stock's news wasn't read, so it is missing and not zero
            x = 0.0
            for r in self._line("stories", s, 180):
                age = len(cal) - bisect.bisect_left(cal, r[0][:10])
                x += r[1] * .5 ** (max(age - 1, 0) / (30 if r[2] in SLOW_NEWS else 10))
            out[i] = np.clip(x, -3, 3)
        return out

    def crowd(self, syms):
        """Change in mood, and how unusual the number of posts is compared with the stock's own 60 days."""
        mood, chat = np.full(len(syms), np.nan), np.full(len(syms), np.nan)
        if not self.has("crowd"):
            return mood, chat
        for i, s in enumerate(syms):
            line = self._line("crowd", s, 90)
            if len(line) < 10:
                continue
            p = np.array([r[1] for r in line], float)
            m = np.array([r[2] for r in line], float)
            chat[i] = (np.log1p(p[-1]) - np.log1p(p[:-1]).mean()) / max(np.log1p(p[:-1]).std(), .25)
            mood[i] = np.nanmean(m[-5:]) - np.nanmean(m[:-5])
        return mood, chat

    def stages(self):
        out = {}
        for name, line in self.__book.stage_line.items():
            i = bisect.bisect_right(line, self.end, key=lambda r: r[0])
            if i:
                out[name] = line[i - 1][1]
        return out
