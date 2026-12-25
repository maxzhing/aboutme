"""SEC EDGAR: financials with their filing dates, 8-Ks, insider trades, share offerings and 10-K text. No key, but it asks for a contact email."""
import io
import json
import re
import zipfile
from datetime import date, datetime
from xml.etree import ElementTree

from .. import cal, config
from ..fundamentals import CONCEPT, is_report
from .base import Row, Source, SourceError

FORMS = ("8-K", "10-K", "10-Q", "NT 10-K", "NT 10-Q", "S-1", "S-3", "S-3ASR", "424B1", "424B2", "424B3", "424B4", "424B5", "424B7", "SC 13D",
         "SCHEDULE 13D", "DEFM14A", "PREM14A", "SC 14D9", "SC TO-T")
SECTORS = [((100, 999), "Consumer Staples"), ((1000, 1299), "Materials"), ((1300, 1399), "Energy"), ((1400, 1499), "Materials"), ((1500, 1799), "Industrials"),
           ((2000, 2199), "Consumer Staples"), ((2200, 2399), "Consumer Discretionary"), ((2400, 2499), "Materials"), ((2500, 2599), "Consumer Discretionary"),
           ((2600, 2699), "Materials"), ((2700, 2799), "Communication Services"), ((2830, 2836), "Health Care"), ((2840, 2844), "Consumer Staples"),
           ((2800, 2899), "Materials"), ((2900, 2999), "Energy"), ((3000, 3299), "Materials"), ((3300, 3399), "Materials"), ((3400, 3499), "Industrials"),
           ((3533, 3533), "Energy"), ((3559, 3559), "Information Technology"), ((3570, 3579), "Information Technology"), ((3500, 3599), "Industrials"),
           ((3630, 3659), "Consumer Discretionary"), ((3660, 3699), "Information Technology"), ((3600, 3629), "Industrials"), ((3711, 3716), "Consumer Discretionary"),
           ((3751, 3751), "Consumer Discretionary"), ((3700, 3799), "Industrials"), ((3826, 3826), "Health Care"), ((3841, 3851), "Health Care"),
           ((3800, 3899), "Information Technology"), ((3900, 3999), "Consumer Discretionary"), ((4000, 4799), "Industrials"), ((4800, 4899), "Communication Services"),
           ((4953, 4959), "Industrials"), ((4900, 4991), "Utilities"), ((5047, 5047), "Health Care"), ((5122, 5122), "Health Care"), ((5140, 5159), "Consumer Staples"),
           ((5170, 5172), "Energy"), ((5000, 5199), "Industrials"), ((5400, 5499), "Consumer Staples"), ((5912, 5912), "Consumer Staples"),
           ((5331, 5331), "Consumer Staples"), ((5200, 5999), "Consumer Discretionary"), ((6500, 6599), "Real Estate"), ((6798, 6798), "Real Estate"),
           ((6324, 6324), "Health Care"), ((6000, 6799), "Financials"), ((7000, 7099), "Consumer Discretionary"), ((7370, 7379), "Information Technology"),
           ((7310, 7319), "Communication Services"), ((7300, 7399), "Industrials"), ((7500, 7599), "Consumer Discretionary"), ((7800, 7899), "Communication Services"),
           ((7900, 7999), "Consumer Discretionary"), ((8000, 8099), "Health Care"), ((8200, 8299), "Consumer Discretionary"), ((8731, 8731), "Health Care"),
           ((8700, 8799), "Industrials")]


def sector_of(sic):
    """One of the 11 sectors from an SEC industry code. The first range that fits wins, so narrow ranges come first."""
    if not sic:
        return None
    best = None
    for (a, b), name in SECTORS:
        if a <= int(sic) <= b and (best is None or b - a < best[0]):
            best = (b - a, name)
    return best[1] if best else None


def public_time(accepted, filed):
    """When a filing reached the public, in New York time. The SEC's data service gives UTC: Apple's 4:30 PM releases say 21:30 in winter and 20:30 in summer."""
    if not accepted:
        return filed
    return datetime.fromisoformat(accepted.replace("Z", "+00:00")).astimezone(cal.ET).strftime("%Y-%m-%dT%H:%M:%S")


def facts_from(cik, data):
    """companyfacts JSON -> rows. Every filing of a number stays its own row, so corrections count only from their own day."""
    for space in ("us-gaap", "dei"):
        for tag, body in (data.get("facts", {}).get(space) or {}).items():
            if tag not in CONCEPT:
                continue
            for unit, items in body.get("units", {}).items():
                if unit not in ("USD", "shares", "USD/shares"):
                    continue
                for x in items:
                    if x.get("val") is not None and x.get("filed") and x.get("end") and is_report(x.get("form")):
                        yield Row("fact", cik, dict(concept=tag, start=x.get("start") or "", end=x["end"], value=float(x["val"]), form=x.get("form")), x["end"], x["filed"])


UNITS = (["USD"], ["shares"], ["USD", "shares"])
XBRL = "{http://www.xbrl.org/2003/instance}"


def report_numbers(cik, raw, form, filed):
    """The same rows, out of the data file of one report. Numbers about only a part of the company, like one product or one subsidiary, have a "segment"."""
    x, when, best = ElementTree.fromstring(raw), {}, {}
    for c in x.iter(XBRL + "context"):
        if c.find(f".//{XBRL}segment") is None and c.find(f".//{XBRL}scenario") is None and int(c.findtext(f".//{XBRL}identifier") or 0) == cik:
            day = lambda name: (c.findtext(f".//{XBRL}{name}") or "").strip()[:10]
            when[c.get("id")] = (day("startDate"), day("endDate") or day("instant"))
    unit = {u.get("id"): [m.text.split(":")[-1] for m in u.iter(XBRL + "measure")] for u in x.iter(XBRL + "unit")}
    for t in x:
        space, _, tag = t.tag.rpartition("}")
        if tag in CONCEPT and re.search(r"/(us-gaap|dei)/", space) and t.get("contextRef") in when and unit.get(t.get("unitRef")) in UNITS and (t.text or "").strip():
            fine = float(t.get("decimals", "0").replace("INF", "99"))                   # a number can stand there twice, and once it is rounded
            key = (tag, *when[t.get("contextRef")])
            if key not in best or fine > best[key][0]:
                best[key] = (fine, float(t.text))
    for (tag, start, end), (_, v) in best.items():
        yield Row("fact", cik, dict(concept=tag, start=start, end=end, value=v, form=form), end, filed)


SEARCH = "https://efts.sec.gov/LATEST/search-index"             # the full-text search of the SEC's own website


class SEC(Source):
    name, label = "sec", "SEC EDGAR"
    used_for = "Financials, filings and insider trades"

    def ready(self):
        return None if config.secret("CONTACT_EMAIL") else "The SEC asks for a contact email. Put CONTACT_EMAIL in .env"

    def headers(self):
        return {"User-Agent": f"carbon-copy personal research {config.secret('CONTACT_EMAIL') or ''}".strip(), "Accept-Encoding": "gzip, deflate"}

    def tickers(self):
        for r in self.get("https://www.sec.gov/files/company_tickers.json").values():
            yield r["ticker"].replace("-", "."), int(r["cik_str"]), r["title"]

    def company(self, cik):
        """Industry code and recent filings of one company."""
        x = self.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        rows, r = [], x["filings"]["recent"]
        for i, form in enumerate(r["form"]):
            base = form.removesuffix("/A")
            if base in FORMS or form in FORMS:
                n, doc = r["accessionNumber"][i], r["primaryDocument"][i]
                url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{n.replace('-', '')}/{doc}"
                rows.append(Row("filing", cik, dict(id=n, form=form, items=r["items"][i], url=url), r["filingDate"][i], public_time(r["acceptanceDateTime"][i], r["filingDate"][i])))
        forms4 = [(r["accessionNumber"][i], r["primaryDocument"][i], public_time(r["acceptanceDateTime"][i], r["filingDate"][i]))
                  for i, f in enumerate(r["form"]) if f == "4"]
        sic = int(x["sic"]) if x.get("sic") else None
        return dict(sic=sic, sector=sector_of(sic), name=x.get("name"), exchanges=x.get("exchanges")), rows, forms4

    def facts(self, cik):
        return facts_from(cik, self.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"))

    def report(self, cik, url, form, at):
        """The numbers of one report, for when the SEC's list of all numbers leaves it out."""
        folder = url.rsplit("/", 1)[0]
        doc = next((i["name"] for i in self.get(folder + "/index.json")["directory"]["item"] if i["name"].endswith("_htm.xml")), None)
        filed = at[:10] if at[11:16] <= "17:30" else str(cal.next_day(at[:10]))              # what comes later in the evening gets the date of the next working day
        return list(report_numbers(cik, self.get(f"{folder}/{doc}", raw=True), form, filed)) if doc else []

    def bulk(self, ciks, progress=lambda *a: None):
        """All company history from one big file (about 1.3 GB), instead of thousands of calls. Resumes a cut-off download."""
        path = config.data_dir("cache", self.name) / "companyfacts.zip"
        part = path.with_suffix(".part")
        if not path.exists():
            at = part.stat().st_size if part.exists() else 0
            with self.client.stream("GET", "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip",
                                    headers={**self.headers(), **({"Range": f"bytes={at}-"} if at else {})}) as r:
                if r.status_code not in (200, 206):
                    raise SourceError(f"SEC bulk file: HTTP {r.status_code}")
                total = int(r.headers.get("content-length", 0)) + (at if r.status_code == 206 else 0)
                with open(part, "ab" if r.status_code == 206 else "wb") as f:
                    for b in r.iter_bytes(1 << 20):
                        f.write(b)
                        progress("company history", f.tell(), total)
            part.rename(path)
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            for cik in ciks:
                n = f"CIK{cik:010d}.json"
                if n in names:
                    yield from facts_from(cik, json.loads(z.read(n)))

    def insider_quarter(self, year, quarter):
        """One quarter of all insider trades, from the SEC's own data set."""
        raw = self.get(f"https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{year}q{quarter}_form345.zip", raw=True)
        z = zipfile.ZipFile(io.BytesIO(raw))

        def table(name):
            lines = z.read(name).decode("utf-8", "replace").splitlines()
            head = lines[0].split("\t")
            for line in lines[1:]:
                yield dict(zip(head, line.split("\t")))
        subs = {r["ACCESSION_NUMBER"]: r for r in table("SUBMISSION.tsv")}
        who = {}
        for r in table("REPORTINGOWNER.tsv"):
            who.setdefault(r["ACCESSION_NUMBER"], r)
        for r in table("NONDERIV_TRANS.tsv"):
            s, o, code = subs.get(r["ACCESSION_NUMBER"]), who.get(r["ACCESSION_NUMBER"]), r.get("TRANS_CODE")
            if s and o and code in ("P", "S"):
                day = _day(s["FILING_DATE"])
                usd = _num(r.get("TRANS_SHARES")) * _num(r.get("TRANS_PRICEPERSHARE"))
                yield Row("insider", int(s["ISSUERCIK"]), dict(id=r["ACCESSION_NUMBER"], person=o["RPTOWNERCIK"], officer=int("officer" in o.get("RPTOWNER_RELATIONSHIP", "").lower()),
                                                              code=code, plan=int(s.get("AFF10B5ONE", "0") in ("1", "true")), usd=usd), day, day)

    def form4(self, cik, accession, doc, public_at):
        doc = doc.split("/")[-1]
        raw = self.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{accession.replace('-', '')}/{doc}", raw=True)
        return insider_rows(cik, accession, raw, public_at)

    def about(self, url):
        """The SEC number of the company that a form 13D is about. The SEC lists the form under the company that wrote it too."""
        got = re.search(rb"(?i)<(?:\w+:)?issuerCIK>\s*0*(\d+)", self.get(re.sub(r"/xsl[^/]*/", "/", url), raw=True))      # without the folder that only makes it look nice
        return int(got[1]) if got else None

    def text(self, url):
        raw = self.get(url, raw=True)
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(rb"(?is)<(script|style|ix:header).*?</\1>", b" ", raw).decode("utf-8", "replace"))).replace("&nbsp;", " ").replace("&#160;", " ").replace("&amp;", "&").strip()

    def press_release(self, url):
        """The exhibit 99 press release that comes with an earnings 8-K."""
        folder = url.rsplit("/", 1)[0]
        x = self.get(folder + "/index.json")
        names = [i["name"] for i in x["directory"]["item"]]
        ex = [n for n in names if re.search(r"(ex|exh|exhibit|dex)[-_]?99", n, re.I) and n.lower().endswith((".htm", ".html", ".txt"))]
        return self.text(f"{folder}/{ex[0]}") if ex else ""

    def fetch(self, since, ciks=()):
        for cik in ciks:
            _, rows, _ = self.company(cik)
            yield from (r for r in rows if r.public_at >= str(since))


def _num(s):
    try:
        return float(s)
    except (TypeError, ValueError):
        return 0.0


def _day(s):
    """'31-MAR-2025' or '2025-03-31' -> '2025-03-31'."""
    if re.match(r"\d{4}-", s):
        return s[:10]
    d, m, y = s.split("-")
    return date(int(y), "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split().index(m.upper()) + 1, int(d)).isoformat()


def insider_rows(cik, accession, raw, public_at):
    """Open-market buys and sells from one Form 4."""
    x = ElementTree.fromstring(raw)
    if int((x.findtext("issuer/issuerCik") or "").strip() or cik) != cik:          # this company bought shares of another one
        return
    plan = int((x.findtext("aff10b5One") or "0").strip() in ("1", "true"))
    owner = x.find("reportingOwner")
    if owner is None:
        return
    person = (owner.findtext("reportingOwnerId/rptOwnerCik") or "").strip()
    officer = int((owner.findtext("reportingOwnerRelationship/isOfficer") or "0").strip() in ("1", "true"))
    total = {}
    for t in x.iterfind("nonDerivativeTable/nonDerivativeTransaction"):
        code = (t.findtext("transactionCoding/transactionCode") or "").strip()
        if code in ("P", "S"):
            total[code] = total.get(code, 0) + _num(t.findtext("transactionAmounts/transactionShares/value")) * _num(t.findtext("transactionAmounts/transactionPricePerShare/value"))
    for code, usd in total.items():
        yield Row("insider", cik, dict(id=accession, person=person, officer=officer, code=code, plan=plan, usd=usd), public_at[:10], public_at)


class SECSearch(SEC):
    name, label = "sec", "SEC full-text search"
    used_for = "How many filings mention a theme"

    def count(self, phrase, start, end, also="", forms="10-K,10-Q,8-K"):
        """How many companies used a phrase in their filings between two dates."""
        x = self.get(SEARCH, {"q": f'"{phrase}"' + (f' "{also}"' if also else ""), "dateRange": "custom", "startdt": str(start), "enddt": str(end), "forms": forms})
        names = (x.get("aggregations", {}).get("entity_filter", {}) or {}).get("buckets") or []
        return dict(filings=int(x["hits"]["total"]["value"]), companies=len(names))

    def find(self, name, since, until):
        """The SEC number of a company that handed in public papers for an opening, if its name there starts with this one."""
        x = self.get(SEARCH, {"q": f'"{name}"', "entityName": name, "dateRange": "custom", "startdt": str(since), "enddt": str(until), "forms": "S-1,S-1/A,F-1,F-1/A"})
        for b in x["aggregations"]["entity_filter"]["buckets"]:
            m = re.fullmatch(r"(.+?)\s*(?:\([^()]*\)\s*)?\(CIK (\d+)\)", b["key"])
            if m and re.match(rf"{re.escape(name)}\b", m[1], re.I):
                return int(m[2])
        return None

    def way(self, cik, until):
        """How far one company is on its way to the stock market, from its own list of papers. Its secret ones show up here later, together with the public ones."""
        x = self.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        r = x["filings"]["recent"]
        rows = sorted((d, i, f) for i, (f, d) in enumerate(zip(r["form"], r["filingDate"])) if d <= str(until))

        def pick(forms, which=-1, after="", before="9999"):
            hit = [(d, i) for d, i, f in rows if f in forms and after <= d <= before]
            return dict(day=hit[which][0], url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{r['accessionNumber'][hit[which][1]].replace('-', '')}/{r['primaryDocument'][hit[which][1]]}") if hit else None
        final = pick(("424B1", "424B4"), 0)                              # the first one comes with the first day. Papers after it are about selling more shares
        end = final["day"] if final else "9999"
        papers = pick(("S-1", "F-1"), before=end)
        if not papers:
            return None
        day = papers["day"]
        return dict(cik=cik, name=x["name"], sic=int(x.get("sic") or 0), sym=(x.get("tickers") or [None])[0], exchange=(x.get("exchanges") or [None])[0], papers=papers, newer=pick(("S-1/A", "F-1/A"), after=day, before=end), secret=(pick(("DRS",), before=day) or {}).get("day"),
                    gone=(pick(("RW",), after=day, before=end) or {}).get("day"), final=final and final["day"])


class SECOffers(SEC):
    name, label = "sec", "SEC EDGAR"
    used_for = "Special offers for owners of fewer than 100 shares"

    def days(self, after, until):
        """The days after one date and up to another whose list of new papers is out."""
        out = set()
        for y, q in sorted({(d.year, (d.month + 2) // 3) for d in cal.range_days(after, until)}):
            for i in self.get(f"https://www.sec.gov/Archives/edgar/daily-index/{y}/QTR{q}/index.json")["directory"]["item"]:
                m = re.fullmatch(r"master\.(\d{4})(\d\d)(\d\d)\.idx", i["name"])
                out |= {"-".join(m.groups())} if m else set()
        return sorted(d for d in out if str(after) < d <= str(until))

    def papers(self, day, forms):
        """[(form, company, its number, the paper's number)] of one day."""
        y, m, d = day.split("-")
        raw = self.get(f"https://www.sec.gov/Archives/edgar/daily-index/{y}/QTR{(int(m) + 2) // 3}/master.{y}{m}{d}.idx", raw=True).decode("latin-1")
        rows = [r.split("|") for r in raw.splitlines() if r.count("|") == 4]                  # number|company|form|date|file
        return list(dict.fromkeys((r[2], r[1], int(r[0]), r[4].rsplit("/", 1)[-1].removesuffix(".txt")) for r in rows if r[2] in forms))

    def documents(self, cik, paper):
        """[(type, the page itself)] of everything that was handed in together."""
        raw = self.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{paper}.txt", raw=True).decode("utf-8", "replace")
        out = []
        for part in raw.split("<DOCUMENT>")[1:]:
            kind, body = re.search(r"<TYPE>([^\r\n<]+)", part), part.partition("<TEXT>")[2].partition("</TEXT>")[0]
            if kind and not re.match(r"(?i)graphic|zip|excel|xml|json|cover|ex-101|ex-filing", kind[1]) and not re.match(r"\s*<(?:PDF|XML)>|\s*begin \d{3} ", body):
                out.append((kind[1].strip(), re.sub(r"\A\s*<XBRL>", "", body)))       # a page with numbers for computers in it is still a page
        return out

    def later(self, cik, after, until, forms):
        """[(day, form, the paper's number, address of its main page)] of one company, oldest first. Only its newest thousand papers are looked at."""
        r = self.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"]["recent"]
        rows = zip(r["filingDate"], r["form"], r["accessionNumber"], r["primaryDocument"])
        return sorted((d, f, n, f"https://www.sec.gov/Archives/edgar/data/{cik}/{n.replace('-', '')}/{doc}") for d, f, n, doc in rows if f in forms and str(after) <= d <= str(until))
