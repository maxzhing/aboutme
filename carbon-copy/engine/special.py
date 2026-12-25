"""Special offers: a company swaps its own shares for shares of a daughter company, or buys some of them back, and whoever owns fewer than 100 goes first. It only watches: nothing
that decides, grades or trades ever reads this.

Every morning it goes through the SEC's lists of new papers, reads the offers of companies whose stock we have prices for, and follows the open ones until they are over. A program does the
reading, by looking for the sentences that such papers always have. What it can't read stays empty, and the page says so, next to a link to the paper itself.

The tests behind it are engine/lab_swaps.py (swaps: passed), and engine/lab_offers.py, engine/lab_lost.py and engine/lab_guess.py (money: failed because there are too few, then passed on offers that nobody
could check before, then passed again with a better guess of the final price). The days and prices that it names are the ones of those rules. What another country keeps is left out (engine/lab_tax.py). The reader was tried on the papers of the 426 old offers of money with a known price: it shows 424 of them, and on the morning of the
day to buy it knew the right price in 418, the right day in 422, and all 7 that were called off. Four have two prices for two kinds of shares, and it says so. Some papers never say
"odd lot", but "small lots" or only the number of shares (`FEW`). It had missed 13 old offers that way, and reads them right now (engine/lab_missed.py)."""
import html
import re
import tomllib
from collections import Counter
from datetime import date, timedelta

from . import cal, config
from .sources import Down, SourceError
from .sources.sec import SECOffers

ODD = (SourceError, KeyError, ValueError, TypeError, IndexError, AttributeError)
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
DATE = rf"(?:(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day,?\s+)?({'|'.join(MONTHS)})\s+(\d{{1,2}}),?\s+(20\d\d)"
USD = r"(?:U\.?S\.?\s*)?(?<![A-RT-Z])\$\s?((?>\d{1,4}(?:,\d{3})*(?:\.\d+)?))(?!\s*(?i:million|billion))"                                        # not C$, HK$ and the like, and not "$15 million"
LONGER = 50                                                               # days by which one paper can move an end. More is a mistake of the reader
BOOKED = 5                                                                # an offer for "whoever owned the stock on" a day until so many days after the paper is only for those who already have it
DRIFT = 0.2                                                               # how far a fund's value can move until the last day
MONEY = ("price", "range", "fund")                                        # the kinds of offers that pay money
FINAL = 4                                                                 # the final number of shares comes in the last trading days. What looks like one before that is the limit
BOOKS = ("S-4", "S-4/A", "424B1", "424B3")                              # the prospectus of a swap: it has all the terms


# ---- reading ------------------------------------------------------------------------------------------------------
def plain(raw):
    """The words of a web page, in one line."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"(?is)<(script|style|ix:header).*?</\1>", " ", raw)))
    return re.sub(r"\s+", " ", t.translate(str.maketrans("\u2019\u2018\u201c\u201d\xa0\u200b", "''\"\"  "))).strip()


def day(month, d, year):
    try:
        return str(date(int(year), MONTHS.index(month.capitalize()) + 1, int(d)))
    except ValueError:
        return None


def most(values):
    """The one that stands there most often, and the first of them if it's a tie."""
    n = Counter(v for v in values if v)
    return max(n, key=n.get) if n else None


def ends(t, loose=False):
    """[(last day, does it end in the morning)] of every sentence that says when the offer expires. Other dates stand near that word too, and they aren't meant: the last day to exercise options,
    the day from which shares can be taken back, and the days left to hand in shares after the end."""
    found = re.finditer(rf"(?i)expir\w*[^$]{{0,160}}?(?:midnight|a\.\s?m\.|p\.\s?m\.)[^$]{{0,80}}?{DATE}", t)
    return [(day(*m.groups()), bool(re.search(r"(?i)\b(?:8:00|9:00|12:01)\s*a\.?\s?m", m[0]))) for m in found if not re.search(r"(?i)guaranteed delivery", t[max(0, m.start() - 60):m.end()])
            and (loose or not re.search(r"(?i)\bexercis|\bwithdraw\b|\bwithdrawn\b|time after|day before|\bif after\b|not (?:yet )?accepted|accepted for payment", m[0]))]


def end(t, after=""):
    """The last day. One that was already over when the paper came out belongs to something else."""
    return most(e for e in ends(t) if (e[0] or "") > after) or most(e for e in ends(t, True) if (e[0] or "") > after) or (None, False)


def swap(t, filed=""):
    """The terms of a swap, from its prospectus or a press release: what one gets for each dollar, the most shares for one share, the end, and whether small owners go first."""
    get = [float(b) / float(a) for a, b in re.findall(r"(?i)for (?:each|every) \$(1(?:\.00)?|100(?:\.00)?) of [^$]{3,160}?\$(\d{1,3}\.\d+|1\d\d)\b", t)]
    off = [float(a or b) for a, b in re.findall(r"(?i)\b(\d{1,2}(?:\.\d+)?)\s?(?:%|percent|per cent)\s+(?:per[- ]share\s+)?discount|discount\s+(?:of|equal to|is|to be)\s+(?:approximately\s+|up to\s+)?(\d{1,2}(?:\.\d+)?)\s?(?:%|percent)", t)]
    dollar, cut = most(x for x in get if 1.02 < x < 1.25), most(x for x in off if 2 <= x <= 20)
    same = None if dollar or cut else most(float(x) for x in re.findall(r"(?i)\b(\d{1,2}\.\d{1,4}) (?:of an? |of one )?(?:shares?|units?)[^.]{3,160}?\bfor each\b[^.]{0,40}?\bshare", t))          # older swaps have a fixed number of shares
    last = end(t, filed)
    few = re.search(r"(?i)(?:fewer|less) than 100", t) and re.search(r"(?i)not be subject to pro-?ration|priority|preference|first|without pro-?ration|odd[- ]lot", t)
    return dict(dollar=round(dollar or 1 / (1 - cut / 100), 4) if dollar or cut else None, limit=most(float(x) for x in re.findall(r"(?i)limit(?:ation)?\b[^.]{0,160}?\b(\d{1,2}\.\d{4})\b", t)),
                ratio=same, end=last[0], morning=last[1], first=bool(few))


def tickers(t):
    """The stock symbols that a paper names, the most frequent one first."""
    return [x for x, _ in Counter(x.strip().replace(" ", ".") for x in re.findall(r"(?i:symbols?|ticker)\s*(?i:of|is|are|:)?\s*[\"'(]+\s*([A-Z][A-Z.\-/ ]{0,6}?)[,.]?[\"')]", t)).most_common()]


def partner(t):
    """How many shares of the partner one share of the new company turns into, if the new company goes into a partner right after the swap."""
    x = most(m[1].lower() for m in re.finditer(r"(?i)each (?:[\w'-]+ ){0,6}?(?:share|unit)[^.]{0,200}?convert(?:ed)? into the right to receive (?:approximately )?(one|\d+(?:\.\d+)?)\b", t))
    return None if x is None else 1.0 if x == "one" else float(x)


def news(t):
    """What a later paper says: later days on which the offer may end, a raised limit, the final number of shares, and whether the offer was called off."""
    words = r"(?:[^.]|[ap]\.\s?m\.)"                                     # one sentence. The points in 5:00 p.m. don't end it
    far = [day(*m.groups()) for m in re.finditer(rf"(?i)exten(?:d|sion){words}{{0,260}}?\b(?:to|until){words}{{0,120}}?{DATE}", t) if not re.search(r"(?i)\b(?:if|will|would|may|might|could|event)\b[^.]{0,120}$", t[:m.start()][-160:])]
    more = re.search(r"(?i)increas\w*[^.]{0,160}limit|limit[^.]{0,160}increas", t)
    return dict(ends=sorted({e for e, _ in ends(t)} | set(far)), limit=swap(t)["limit"] if more else None,
                final=[float(x) for x in re.findall(r"(?i)(?:final|sets) (?:exchange |share )*(?:exchange )?ratio[^.]{0,240}?\b(\d{1,2}\.\d{4})\b", t)],
                off=called_off(t))


OFFER = r"(?:(?:the|its|this|a|our|previously announced|modified|\"?dutch auction\"?|self|issuer|cash|exchange|tender|[a-z]\w+\.?(?: [a-z]\w+\.?){0,3}'s)[\s-]+){0,6}(?:exchange |tender )?offer\b"
ENDS_IT = (rf"\b(?:has|have|had|hereby|is|was|been)\s+(?:been\s+)?(?:hereby\s+)?(?:terminat(?:ed|es|ing)|withdrawn|withdraws|cancel\w*)\s+{OFFER}", r"\b(?:the|this|our|its|tender|exchange) offer (?:has been|was|is hereby|is being) (?:terminated|cancell?ed|withdrawn)\b", rf"\bis (?:being filed to )?(?:a )?terminat(?:e|ion)(?: and withdraw)?(?: of)? {OFFER}",
           rf"\b(?:directors|company|corporation|inc\.?|trust|partnership|fund) (?:terminated|withdrew|cancell?ed) {OFFER}", rf"\bannounc\w+ (?:today )?(?:the|a) (?:termination|cancell?ation|withdrawal) of {OFFER}", rf"\bdecided to (?:terminate|withdraw|cancel)(?: and withdraw)? {OFFER}")
IFFY = r"(?i)\b(?:if|may|might|could|would|will|right to|reserves?|whether|unless|until|event|circumstances)\b[^.;]{0,120}$"         # a sentence about what could happen


def called_off(t):
    """Whether a later paper says that the offer is over without a purchase. Every offer explains when that could happen, and that isn't meant."""
    return not re.search(r"(?i)\b(?:final|preliminary) results of\b", t) and any(not re.search(IFFY, t[max(0, m.start() - 160):m.start()]) for p in ENDS_IT for m in re.finditer("(?i)" + p, t))

PER = r"(?:\s*(?:net\s*)?(?:per|a|for each)\s+(?:common\s+|ordinary\s+|class [ab]\s+)?(?:share|unit|ads|depositary share|american depositary share|interest)s?)?"
MORE, LESS = r"(?:greater|more|higher|in excess)\s+(?:than|of)", r"(?:less|lower)\s+than"
NOR = r"\s*,?\s*(?:and not|nor be|and|nor|or|but)?\s*(?:not|no|nor)?\s*(?:be\s+)?"
RANGE = [(p, high) for p, high in ((rf"(?:not|no)\s+(?:be\s+)?{MORE}\s+{USD}{PER}{NOR}{LESS}\s+{USD}", 1), (rf"(?:in excess of|above|exceeding)\s+{USD}{PER}{NOR}(?:less|lower|below)\s*(?:than)?\s+{USD}", 1), (rf"(?:not|no)\s+(?:be\s+)?{LESS}\s+{USD}{PER}{NOR}{MORE}\s+{USD}", 2),
                                      (rf"(?:between|from|range of|ranging from|range from|range between|of between)\s+{USD}{PER}\s*(?:and|to|through|-|\u2013)\s*{USD}{PER}", 2), (rf"{USD}{PER}\s*(?:to|-|\u2013)\s*{USD}\s*per\s+(?:common\s+)?(?:share|unit)", 2), (rf"either\s+{USD}{PER}\s+or\s+{USD}{PER}", 2))]
FIXED = [rf"(?:at|for)\s+(?:a\s+|the\s+)?(?:fixed\s+|cash\s+|single\s+)*(?:purchase\s+|offer\s+|tender\s+)?(?:price\s+)?(?:per share\s+)?(?:equal to\s+|of\s+)?{USD}\s*,?\s*(?:net\s*)?(?:to (?:the )?seller[s']*\s*)?(?:in cash\s*)?,?\s*(?:per|a|for each)\s+(?:common\s+|ordinary\s+|class [ab]\s+)?(?:share|unit|ads|depositary share)",
         rf"(?:purchase|offer|tender) price (?:of|is|will be|per share (?:of|is|will be))\s+{USD}"]
WORTH = r"(?:at\s+|equal to\s+|price of\s+|for\s+)?(\d{2,3}(?:\.\d+)?)\s*(?:%|percent)\s+of\s+(?:the\s+|its\s+|their\s+)?(?:fund's\s+|trust's\s+|company's\s+)?(?:then[- ]current\s+)?(?:per share\s+)?(?:net asset value|nav)"
IN_KIND = r"OFFER TO EXCHANGE|(?i:in exchange for\b.{0,60}?portfolio securities)"          # it pays with other papers and not with money
WHOLE = r"(?i)\b(?:shares at|equal to)\s+(?:the |its |their )?(?:fund's |trust's )?net asset value"
dollars = lambda x: float(x.replace(",", ""))


FEW = (r"(?i)odd[\s-]*lot", r"(?i)\bsmall[\s-]lots?\b", r"(?i)\b(?:not|no) more than 99\b|\b99 (?:shares |units )?or (?:fewer|less)\b|\b(?:fewer|less) than (?:100|one hundred)\b(?: \(100\))? (?:\w+ ){0,2}(?:shares|units|ads)")
MAY = r"(?i)\b(?:may|could|not prohibit|not preclude|right to|discretion)\b[^.]{0,280}$"                        # what the company allows itself is no promise
FIRST = (r"first|priority|preference|regardless of|without (?:regard to |being subject to )?prorat|not be subject to prorat|before prorat|other than (?:tenders by )?odd|except (?:for|that)[^.]{0,60}odd|exception of[^.]{0,40}odd"
         r"|accept all (?:shares|units) tendered by any")


ENDINGS = {"inc", "incorporated", "corp", "corporation", "co", "company", "ltd", "limited", "llc", "plc", "lp", "sa", "nv", "trust", "holding", "holdings", "group", "new"}
SAME = (r"not have any special pro|will not (?:receive|have|be given) (?:any )?(?:priority|preference)|odd lots? (?:tenders )?(?:will|shall|are)(?: also)? (?:be )?subject to (?:the same )?pro"
        r"|subject to proration\? yes|proration will apply even if|100 (?:\w+ ){0,3}(?:will|shall) be (?:prorated|subject to the same pro)")          # small owners aren't treated better
OTHER = r"\b(?:preferred|notes|debentures|warrants?|options?|bonds|limited partner|restricted stock|rights to)\b"


def shares(t):
    """Whether a paper is about a company's normal shares. Its first page names them, above the words "title of class". "Warrants to buy common stock" are something else."""
    m = re.search(r"(?i)\(\s*titles? (?:and cusip n\w+\.? )?(?:of|and) (?:each )?class", t[:9000])
    name = t[max(0, m.start() - 200):m.start()] if m else ""
    other, normal = re.search(OTHER, name, re.I), re.search(r"(?i)\b(?:common|ordinary|capital stock|class a|depositary)\b", name)
    return not other or bool(normal and normal.start() < other.start())


def pays_shares(t):
    """Whether it's a swap: the first paper of one talks about exchanging and about a prospectus all the time."""
    return len(re.findall(r"(?i)\bexchange offer|offer(?:s|ing|ed)? to exchange|to exchange (?:up to|all|each|any)", t)) >= 5 and len(re.findall(r"(?i)form [SF]-?4\b|registration statement|prospectus", t)) >= 20


def named(name, t):
    """How often a paper names this company. The SEC's list writes names in its own way: "OLIN CORP" is "Olin Corporation" in the paper. So the endings don't count."""
    words = [w for w in re.split(r"[\s,.&]+", re.sub(r"/\w+/?", " ", name)) if w]
    while words and words[-1].lower() in ENDINGS:
        words.pop()
    return len(re.findall(r"(?i)(?<!\w)" + r"[\s,.&-]+".join(map(re.escape, words[:3])) + r"(?!\w)", t)) if len(" ".join(words)) > 2 else 0


def ranges(t):
    """[(place, lowest price, highest price)]"""
    hits = [(m.start(), dollars(m[3 - high]), dollars(m[high])) for p, high in RANGE for m in re.finditer(p, t, re.I) if not re.search(r"(?i)\bweeks?\b[^.]{0,60}$", t[max(0, m.start() - 90):m.start()])]
    return [h for h in sorted(hits) if 0 < h[1] < h[2] < min(2.2 * h[1], 1e5)]                       # not the lowest and highest price of 52 weeks, and not a company's millions


def few(t):
    """The places where a paper speaks about owners of few shares: as "odd lots", as "small lots", or only with their number. Of the last kind only a promise counts, because many papers quote what the law allows."""
    odd, small, number = ([m.span() for m in re.finditer(p, t)] for p in FEW)
    return odd, small, [(a, b) for a, b in number if not re.search(MAY, t[max(0, a - 300):a])]


def money(docs, name, filed):
    """The terms of an offer that pays money: one price, a range of prices, or a part of what a fund's holdings are worth. docs: [(type, words)] of one paper."""
    main = [d for d in docs if re.match(r"SC TO|EX-9(?:9|(?!9))(?!\.?\s*\(?[BDGH]\b)|EX-1", d[0], re.I)] or docs         # "EX-9" is a slip that a company made in 2006
    asks = lambda d: bool(re.search(r"(?i)offer(?:s|ing)? (?:to (?:re)?purchase|by|for cash)|to (?:re)?purchase (?:for cash|up to)|tender offer", d[1][:4000])) and not re.search(r"(?i)letter of transmittal|notice of guaranteed", d[1][:900])
    book = lambda d: bool(re.match(r"(?i)EX-99\.?\s*\(?A\)?\.?\s*\(?1\)?\.?\s*(?:\(?(?:A|I|1)\)?)?$", d[0])) and len(d[1]) > 25000
    big = min(main, key=lambda d: (0 if book(d) else 1 if asks(d) and not d[0].upper().startswith("SC TO") else 2 if asks(d) else 3, -len(d[1])))[1]
    t, head, cover = " ".join(d[1] for d in main), big[:9000], docs[0][1][:9000]
    places = few(t)
    odd = [t[max(0, a - 260):b + 260] for x in places for a, b in x]
    out = dict(kind=None, low=None, high=None, part=None, value=None, value_day=None, many=False, end=None, morning=False, first=False, held=None)
    if not odd or re.search(IN_KIND, " ".join(d[1][:9000] for d in docs[:3])):
        return out
    fund = re.search(r"(?i)net asset value", head) and re.search(r"(?i)\b(?:fund|trust|investment company|capital corp)", name + " " + head[:1500])
    r = ranges(head) or ranges(cover)
    one = [(m.start(), dollars(m[1])) for x in (head, cover) for p in FIXED for m in re.finditer(p, x, re.I)]
    part = [(m.start(), float(m[1])) for m in re.finditer(WORTH, head, re.I)] or ([(m.start() + 9000, float(m[1])) for x in (big, cover) for m in re.finditer(WORTH, x, re.I)] if fund else [])
    part = [x for x in part if 80 <= x[1] <= 101] or [(m.start(), 100.0) for x in (head,) for m in re.finditer(WHOLE, x) if fund]
    r = r if not (r and part and part[0][0] < r[0][0]) else []
    if r or not (part or one or fund) and (r := ranges(big)):
        out |= dict(kind="range", low=r[0][1], high=r[0][2], many=len({x[1:] for x in r if x[0] < len(head)}) > 1)           # two prices for two kinds of shares
    elif part:
        day_of, usd = worth(t, filed) or (None, None)
        out |= dict(kind="fund", part=part[0][1], value=usd, value_day=day_of)
    elif one:
        out |= dict(kind="price", low=min(one)[1], high=min(one)[1])
    first = date.fromisoformat(filed)
    fair = lambda found: [d for d in found if d[0] and str(first + timedelta(12)) <= d[0] <= str(first + timedelta(150))]
    ways = ((rf"(?:EXPIRE|EXPIRATION|TERMINATION DATE|TERMINATE)[^$]{{0,200}}?{DATE}", big), (rf"EXPIR[^$]{{0,300}}?{DATE}", t), (rf"(?:until|through|before|by)\s[^$]{{0,60}}?{DATE}", t))
    for e in (fair(ends(t)), *(fair((day(*m.groups()), False) for m in re.finditer(p, x, re.I))[:8] for p, x in ways)):
        if e:
            out["end"], out["morning"] = most(e)
            break
    out["first"] = any(re.search(FIRST, x, re.I) for x in odd) and not any(re.search(SAME, x, re.I) for x in odd)
    near = " ".join(t[max(0, a - 500):b + 700] for a, b in next(x for x in places if x))                # "fewer than 100 shares" stands in many places that are about something else
    owned = re.finditer(rf"(?i)(?:as of|at|on|since)\s+(?:the )?(?:close of business on )?{DATE}[^.]{{0,120}}(?:and (?:who )?(?:continue|continues)|fewer than 100|less than 100|owned|beneficially)|(?:owned|held)[^.]{{0,80}}as of (?:the )?(?:close of business on )?{DATE}", near)
    held = next((m for m in owned if not re.search(r"(?i)directors|as a group|of those|trading day|by the fund", m[0]) and (day(*(m.groups()[:3] if m[1] else m.groups()[3:])) or "9") <= str(first + timedelta(BOOKED))), None)
    out["held"] = held[0][:160] if held else None
    return out


ABROAD = (r"\bsubject to (?:a |an )?(?:\d+\s?% )?(?!U\b|United|Federal|Backup|States|American|Any|The)([A-Z][a-z]+)(?: (?:federal|anticipatory|dividend|non-resident|income|tax))* withholding\b"
          r"[^.]{0,80}?\b\d+(?:\.\d+)?\s?%(?![^.]{0,60}\bgain)")             # a tax on the gain alone can't turn a gain into a loss


def kept(t):
    """The words with which a paper says that another country keeps part of the money, or None. In Canada a buy-back counts as a dividend, and owners in the U.S. lose 15% of nearly all of it. That's more than
    such an offer brings. Some papers say that it won't happen to them."""
    return next((m[0][:200] for m in re.finditer(ABROAD, t) if not re.search(rf"\bnot be subject to (?:any )?{m[1]}\b[^.]{{0,40}}\bwithholding", t)), None)


FEE = r"(?i)calculation of (?:the )?(?:registration |filing )?fee.{0,2500}?check (?:the )?(?:following )?(?:appropriate )?box"          # on the first page, with a price that was only estimated


def changed(t, low, high):
    """The new terms, if a later paper changes the price of an offer that pays money: (lowest, highest). Its explanations of what would happen "if we increase the price" don't count."""
    t, out = re.sub(FEE, " ", t), []
    for m in re.finditer(r"(?i)\b(?:increas|decreas|rais|reduc|lower|adjust)(?:e|ed|es|ing)\b[^.$]{0,260}?\b(?:pric(?:e|es)|range)\b", t):
        if re.search(IFFY, t[max(0, m.start() - 160):m.start()]):
            continue
        near = t[m.start():m.end() + 260]
        r, to = [x[1:] for x in ranges(near)], re.search(rf"(?i)\bto {USD}\s*(?:per|a|in cash|net)\b", near)
        out += [(r[0][1],) * 2 if low == high else r[0]] if r else [(dollars(to[1]),) * 2] if to and low == high else []        # "from $17.00 to $17.25 per share" isn't a range
    return most(x for x in out if x != (low, high) and low / 2 < x[0] <= x[1] < 2 * high)


def paid(t, low, high, near=None):
    """What was paid for a share in the end, from a paper after the last day. The range itself stands there again too, so it's taken out first. Funds of one family share a paper, so the number that is nearest counts there."""
    t = re.sub(FEE, " ", t)
    if low != high:
        for p, _ in RANGE:
            t = re.sub(p, " ", t, flags=re.I)
    found = [(dollars(m[1] or m[2]), t[max(0, m.start() - 40):m.end()]) for m in re.finditer(rf"(?i)\b(?:price|rate)\b[^$]{{0,90}}?{USD}|\b(?:at|for)\s+{USD}{PER}", t)]
    fits = [(x, bool(re.search(r"(?i)at or below|either|deemed", words))) for x, words in found if low * .999 <= x <= high * 1.001 and not re.search(r"(?i)maximum|minimum|exercise price|into the market", words)]
    if near:
        return min((x for x, _ in fits), key=lambda x: abs(x - near), default=None)
    return most(x for x, edge in fits if not edge) or most(x for x, _ in fits)              # "offered at or below $33.00" can be the highest price, and not the one that was paid


def worth(t, filed):
    """The last value of one share that a fund writes in its offer: (day, dollars)."""
    here, a, b = rf"\b({'|'.join(MONTHS)}) (\d{{1,2}}) ?, ?(20\d\d)", r"(?:U\.?S\.? ?)?\$ ?(\d+\.\d\d)", r"(?:net asset value|NAV)"
    found = [(day(m[2], m[3], m[4]), float(m[1])) for m in re.finditer(rf"(?i){b}(?: \([^)]*\))?,? (?:per (?:common |fund )?share )?(?:of|was|is|equal to) {a}[^$]{{0,150}}?{here}", t)]
    found += [(day(m[1], m[2], m[3]), float(m[4])) for m in re.finditer(rf"(?i){here},? (?:the )?(?:fund's )?{b}(?: per (?:common |fund )?share)? (?:was|of) {a}", t)]
    return max((x for x in found if x[0] and x[0] <= filed), default=None)


def follow(o, t, seen):
    """What a paper of the day `seen` changes in an offer. A new end only counts if it's later than the old one, and the final number only if it fits the limit and comes at the end."""
    n = news(t)
    for e in n["ends"]:
        if e and o["end"] and o["end"] < e <= str(cal.as_date(o["end"]) + timedelta(LONGER)):
            o["moved"].append([seen, e])
            o["end"] = e
            if o.get("ratio_day"):                                       # with a new end, the number is worked out anew
                o["ratio"] = o["ratio_day"] = None
    if n["limit"] and o.get("limit") and o["limit"] < n["limit"] < 2 * o["limit"]:
        o["raised"].append([seen, n["limit"]])
        o["limit"] = n["limit"]
    fits = [x for x in n["final"] if o.get("limit") and o["limit"] / 2 < x <= o["limit"] * 1.0001]
    if fits and not o.get("ratio") and o["end"] and cal.days_between(seen, o["end"]) <= FINAL:
        o["ratio"], o["ratio_day"] = most(fits), seen
    if n["off"] and not o["off"]:
        o["off"] = seen
    if o["kind"] in MONEY and fair(o)[0] and o["end"] and not o["off"]:
        pay(o, t, seen)
    return o


def fair(o, when=None):
    """The least and the most that an offer of money can pay for one share, as far as it's known now, or was known on the morning of a day. A fund pays a part of what its holdings are worth in the end, so
    the last value that it wrote stands in for that."""
    if o["kind"] == "fund":
        return (round(o["part"] / 100 * o["value"], 4),) * 2 if o.get("value") else (None, None)
    news = [r for r in o.get("repriced") or [] if when and r[0] >= when]                         # what came later wasn't known then
    return tuple(news[0][1:3]) if news else (o["low"], o["high"])


def dearest(o, cfg, when=None):
    """The highest price at which the tested rule buys, in whole cents. The purchase and its costs have to stay so much below what the offer should pay. That's the middle between the most it can pay and what the
    stock costs, or the least it can pay if the stock costs less: hardly anybody sells to the company for less than the market pays (engine/lab_guess.py)."""
    low, high = fair(o, when)
    if not low:
        return None
    less, cost = 1 - cfg["special"]["cheaper"], 1 + cfg["account"]["cost_per_side"]
    inside = high * less / (2 * cost - less)                             # the price p at which p * cost = (p + high) / 2 * less
    return int((inside if inside >= low else (low + high) / 2 * less / cost) * 100 + 1e-6) / 100


def brings(o, price, cfg):
    """(what one share should bring more than it costs, what the offer should pay for it), in dollars, if it's bought at this price, or at the highest price of the rule if it costs more. A broker's fee comes off
    that, and it can be more than 99 shares bring (engine/lab_fee.py)."""
    (low, high), p = fair(o), min(price, dearest(o, cfg))
    pays = (max(low, p) + high) / 2
    return round(pays - p * (1 + cfg["account"]["cost_per_side"]), 4), round(pays, 4)


def pay(o, t, seen):
    """What a later paper says about the money: a new price on the way, and after the last day the price that was paid. The final result comes after a first count, so the last paper counts."""
    low, high = fair(o)
    if seen <= o["end"]:
        new = changed(t, low, high) if o["kind"] != "fund" else None
        if new:
            o["repriced"].append([seen, low, high, *new])                # the day, the old terms and the new ones
            o["low"], o["high"] = new
    else:
        o["paid"] = (paid(t, low * (1 - DRIFT), high * (1 + DRIFT), low) if o["kind"] == "fund" else paid(t, low, high)) or o["paid"]


# ---- the daily look -----------------------------------------------------------------------------------------------
def traded(s, today):
    """{number of a company at the SEC: its stock symbols}, for everything that had a price in the last days. All other offers are for shares that nobody can buy on the stock market."""
    out = {}
    for cik, sym in s.rows("SELECT cik, sym FROM companies WHERE cik IS NOT NULL AND sym IN (SELECT DISTINCT sym FROM prices WHERE day>=?)", (str(cal.add_days(today, -5)),)):
        out.setdefault(cik, []).append(sym)
    return out


def symbol(names, mine):
    """The company's own symbol: the first one that the paper names, or else its shortest one."""
    return next((x for x in names if x in mine), min(mine, key=lambda x: (len(x), x)))


def take(q, name, cik, paper, seen, mine, books):
    """One new offer, or None if small owners don't go first in it."""
    docs = [(kind, plain(page)) for kind, page in q.documents(cik, paper)]
    t = docs[0][1]
    o = dict(id=paper, cik=cik, company=name, filed=seen, url=f"https://www.sec.gov/Archives/edgar/data/{cik}/{paper}-index.htm", papers=[paper], moved=[], raised=[], off=None, ratio=None, ratio_day=None)
    if not shares(t):
        return None
    if pays_shares(t):
        return prospectus(q, o | dict(kind="swap", sym=symbol(tickers(t), mine)), t, mine, books)
    m, words = money(docs, name, seen), " ".join(x for _, x in docs)
    return o | m | dict(kind=m["kind"] or "unread", planned=m["end"], repriced=[], paid=None, tax=kept(words), sym=symbol(tickers(words), mine)) if m["first"] and not m["held"] and m["end"] else None


def prospectus(q, o, t, mine, books):
    """A swap with the terms from its prospectus. That one comes from the new company or from its partner, on the same day or a little earlier, and the offer names them both."""
    often = Counter({b["name"]: named(b["name"], t) for b in books})        # the banks that help are named too, but not as often as the two companies
    best = [name for name, n in often.most_common(3) if n]
    for b in sorted((b for b in books if b["name"] in best), key=lambda b: (b["day"], b["form"].startswith("424")), reverse=True)[:6]:
        try:
            page = next(url for _, _, n, url in q.later(b["cik"], b["day"], b["day"], BOOKS) if n == b["id"])
            words = plain(q.get(page, raw=True).decode("utf-8", "replace"))
        except Down:
            raise
        except (SourceError, StopIteration):                             # one that can't be opened: perhaps the next one has the terms too
            continue
        x, new = swap(words, o["filed"]), [y for y in tickers(words) if y not in mine]
        if new and x["end"] and (x["dollar"] and x["limit"] or x["ratio"]):
            return o | x | dict(planned=x["end"], new=new[0], daughter=b["name"], per=partner(words) or 1.0, book=page)
    return o | dict(end=None, first=False)                               # tried again tomorrow


def update(q, o, today):
    """Reads what came after the offer: a new end, a higher limit, the final number of shares, the end of it all."""
    for seen, _, paper, _ in q.later(o["cik"], o["filed"], today, ("SC TO-I/A", "425")):
        if paper not in o["papers"]:
            follow(o, " ".join(plain(page) for _, page in q.documents(o["cik"], paper)), seen)
            o["papers"].append(paper)


def over(o, today, days=0):
    """Whether it ended, or was called off, more than so many days ago."""
    return (o["off"] or o["end"] or str(cal.as_date(o["filed"]) + timedelta(LONGER))) < str(today - timedelta(days))


def look(s, cfg, now, say=print, make=None, days=1):
    """Once every so many days. It never stops a run: whatever goes wrong is written down, and the next look goes on where this one stopped."""
    c, today, x = cfg["special"], now.date(), s.get("special") or {}
    if x.get("day") and x["day"] > str(today - timedelta(days)):
        return x
    x = dict(until=x.get("until") or str(today - timedelta(c["search_days"])), offers=x.get("offers") or {}, books=x.get("books") or [], seen=x.get("seen") or 0,
             odd=[y for y in x.get("odd") or [] if y["day"] >= str(today - timedelta(c["keep_days"]))], day=x.get("day"))
    q, mine, why = make or SECOffers(cfg), traded(s, today), None
    stop = q.clock() + c["minutes"] * 60

    def attempt(work, name, url):
        if q.clock() > stop:
            raise Down("it took too long, so the rest is read tomorrow")
        try:
            return work()
        except Down:
            raise
        except ODD as e:                                                 # one odd paper doesn't stop the others
            x["odd"] = [y for y in x["odd"] if y["url"] != url] + [dict(company=name, url=url, day=str(today), why=type(e).__name__)]
    try:
        if q.ready():
            raise Down(q.ready())
        for d in q.days(x["until"], today):
            rows = q.papers(d, ("SC TO-I", *BOOKS))
            x["books"] = [b for b in x["books"] if b["day"] >= str(cal.as_date(d) - timedelta(c["book_days"]))] + [dict(day=d, form=form, name=name, cik=cik, id=n) for form, name, cik, n in rows if form in BOOKS]
            for form, name, cik, n in rows:
                if form == "SC TO-I" and cik in mine and n not in x["offers"]:
                    x["seen"] += 1
                    o = attempt(lambda: take(q, name, cik, n, d, mine[cik], x["books"]), name, f"https://www.sec.gov/Archives/edgar/data/{cik}/{n}-index.htm")
                    if o:
                        x["offers"][n] = o
            x["until"] = d
        for n, o in list(x["offers"].items()):
            if o["kind"] != "swap" and not {"repriced", "tax"} <= set(o):              # read by an older version of this program, which didn't look for all of it
                x["offers"][n] = o = attempt(lambda: take(q, o["company"], o["cik"], n, o["filed"], mine.get(o["cik"], [o["sym"]]), x["books"]), o["company"], o["url"]) or o
            if o["kind"] == "swap" and not o["end"] and not over(o, today):
                x["offers"][n] = o = attempt(lambda: prospectus(q, o, plain(q.documents(o["cik"], n)[0][1]), mine.get(o["cik"], [o["sym"]]), x["books"]), o["company"], o["url"]) or o
            if not over(o, today, c["after_days"]):
                attempt(lambda: update(q, o, today), o["company"], o["url"])
        x["day"] = str(today)
    except ODD as e:
        why = str(e)[:120]
    x["offers"] = {n: o for n, o in x["offers"].items() if o["kind"] == "swap" or not over(o, today, c["keep_days"])}
    x.update(at=now.strftime("%Y-%m-%dT%H:%M:%S"), missed=why)
    s.set("special", x)
    s.commit()
    left = [o for o in x["offers"].values() if not over(o, today)]
    held = sum(bool(o.get("tax")) for o in left)
    say(f"Looked for special offers. Open: {sum(o['kind'] == 'swap' for o in left)} that swap shares, {sum(o['kind'] != 'swap' for o in left)} that pay money." +
        (f" Left out: {held}, because another country keeps a part." if held else "") + (f" The SEC didn't fully answer: {why}" if why else ""))
    return x


# ---- what the app shows -------------------------------------------------------------------------------------------
def short(name):
    """MiniMed Group, Inc. Common Stock -> MiniMed"""
    words = re.sub(r"(?i)\s+(?:class [a-z]\b|common|ordinary|american depositary|series [a-z]\b|/\w+/?).*$", "", name or "").replace(",", " ").split()
    while len(words) > 1 and words[-1].lower().strip(".&") in ENDINGS | {""}:
        words.pop()
    return " ".join(words[1:] if len(words) > 1 and words[0].lower() == "the" else words)


def value(o, a, b):
    """What one gets for each dollar of the old stock at these prices: (at least, at most)."""
    if o["kind"] == "swap":
        each = b * o["per"] / a                                          # what one share of the new company is worth, for one old share
        x = o["ratio"] * each if o["ratio"] else min(o["dollar"], o["limit"] * each)
        return [round(x, 4)] * 2 if .5 < x < 2 else None                 # everything else would be a mistake of the reader
    return [round(o["low"] / a, 4), round(o["high"] / a, 4)] if o["low"] else None


def last_day(o, end):
    """The last day with an open market before the offer ends."""
    d = cal.as_date(end)
    return cal.prev_day(d) if o["morning"] or not cal.is_open(d) else d


def buying(o, c):
    """The day on which the tested rule buys: so many trading days before the end, as the end was known on that morning. An end that is moved later doesn't change it any more. None if it's too late."""
    ends = [(o["filed"], o["planned"]), *o["moved"], (None, None)]
    for (seen, end), (then, _) in zip(ends, ends[1:]):
        d = str(cal.add_days(last_day(o, end), -c["buy_days"]))
        if not then or d <= then:
            return d if d > seen else None


def called(s, sym, other):
    """A company's name in short. `other`: the name in the paper, if we don't know the stock."""
    return short((s.rows("SELECT name FROM companies WHERE sym=?", (sym,)) or [(other,)])[0][0] or other)


def odd(o, price, c):
    """Whether it seems to pay so much or so little for a stock of this price that something must have been read wrong."""
    return not 1 / c["odd_price"] < sum(fair(o)) / 2 / price < c["odd_price"]


def show(s, cfg, o, now):
    c, known = cfg["special"], str(cal.last_unlocked(now))
    last = lambda sym: (s.rows("SELECT c, day FROM prices WHERE sym=? AND day<=? AND c IS NOT NULL ORDER BY day DESC, src='backup' LIMIT 1", (sym, known)) or [(None, None)])[0]
    a, on = last(o["sym"])
    out = {k: o.get(k) for k in ("id", "kind", "sym", "new", "filed", "url", "book", "end", "first", "dollar", "limit", "ratio", "low", "high", "part", "off")}
    out |= dict(name=called(s, o["sym"], o["company"]), price=a, day=on, moved=bool(o["moved"]), worth=None, brings=None)
    if o["end"]:
        end = last_day(o, o["end"])
        out |= dict(last=str(end), buy=buying(o, c), sell=str(cal.add_days(end, c["sell_days"])))
    if o["kind"] == "swap" and o["end"]:
        b, other = last(o["new"])
        out |= dict(partner=called(s, o["new"], o["daughter"]), new_price=b)
        if a and b and on == other and (x := value(o, a, b)):
            cost = cfg["account"]["cost_per_side"]
            out |= dict(worth=x, brings=(round(a * (x[0] * (1 - cost) - 1 - cost), 4), round(a * x[0], 4)))
    elif o["kind"] in MONEY and o["end"]:
        out |= cash(s, cfg, o, a, end, out["buy"], known)
    return out


def cash(s, cfg, o, price, end, buy, known="9999"):
    """What to know about an offer that pays money: the least and the most it can pay, the highest price to buy at, the morning from which a stock that costs more than that is sold in the market, the day
    on which the money is back, and what the stock cost on the day to buy. `fit`: its average price of that day was low enough, and that is what the tested rule asks. `got`: it was low enough at some
    moment, so an owner with a limit order can have shares, and still has to tell the broker."""
    c, (low, high) = cfg["special"], fair(o)
    out = dict(low=low, high=high, value=o.get("value"), value_day=o.get("value_day"), many=bool(o.get("many")), changed=(o.get("repriced") or [None])[-1], paid=o.get("paid"), most=dearest(o, cfg),
               look=str(cal.add_days(end, 1 - c["look_days"])), back=str(cal.add_days(end, c["back_days"])), was=None, fit=None, odd=False)
    if low and price:
        out |= dict(worth=value(dict(o, low=low, high=high), price, None), odd=odd(o, price, c), brings=brings(o, price, cfg))
    then = s.rows("SELECT COALESCE(vw, c), COALESCE(l, vw, c) FROM prices WHERE sym=? AND day=? AND day<=? AND c IS NOT NULL ORDER BY src='backup' LIMIT 1", (o["sym"], buy, known))
    if then and low:                                                     # the day to buy is over: was it cheap enough on that day?
        out |= dict(was=then[0][0], fit=then[0][0] <= dearest(o, cfg, buy), got=min(then[0]) <= dearest(o, cfg, buy))
    return out


def announced(s):
    """Swaps that haven't started yet. A person wrote them down in offers.toml. The demo brings its own, all made up."""
    mine = s.get("swaps_watch")
    if mine is not None:
        return mine
    with open(config.ROOT / "offers.toml", "rb") as f:
        return tomllib.load(f)["swap"]


def build(s, cfg, now):
    """The one that ends first on top. One that is over stays for some days, so that its last step isn't forgotten."""
    x, c, today, rows, taxed = s.get("special") or {}, cfg["special"], now.date(), [], []
    for o in (x.get("offers") or {}).values():
        try:
            if o.get("tax") and not over(o, today):
                taxed.append(called(s, o["sym"], o["company"]))
            elif not o.get("tax") and not over(o, today, c["after_days"]):
                rows.append(show(s, cfg, o, now))
        except ODD:                                                      # an odd one can't take the page down with it
            continue
    rows.sort(key=lambda r: r["end"] or "9999")
    low = cfg["universe"]["min_price"]
    cheap = [r for r in rows if r["kind"] != "swap" and r["price"] and (r.get("was") or r["price"]) < low]
    started = lambda w: any(o.get("kind") == "swap" and o.get("cik") == w["cik"] and o["filed"] >= w["day"] for o in (x.get("offers") or {}).values())
    soon = [{k: w[k] for k in ("name", "sym", "what", "when", "day", "source", "url")} | dict(late=str(today) >= w["late"]) for w in announced(s) if not started(w)]
    return dict(day=x.get("day"), missed=x.get("missed"), odd=x.get("odd") or [], swaps=[r for r in rows if r["kind"] == "swap"], cash=[r for r in rows if r["kind"] != "swap" and r not in cheap],
                soon=soon, cheap=len(cheap), taxed=taxed, low=low, least=c["least"], buy_days=c["buy_days"], sell_days=c["sell_days"], back_days=c["back_days"], look_days=c["look_days"], cheaper=c["cheaper"])


def main(first, last):
    """`python -m engine.special 2026-09-10 2026-10-16`: what it would have known on each of these mornings, straight from the SEC, and the
    sentences that name the last day. It uses a memory of its own, without prices."""
    import tempfile
    from datetime import datetime

    from . import config
    from .store import Store
    cfg, first, last = config.load(), date.fromisoformat(first), date.fromisoformat(last)
    with tempfile.TemporaryDirectory() as home:
        s, q, old = Store(f"{home}/try.db"), SECOffers(cfg), {}
        every = {sym: (cik, name) for sym, cik, name in q.tickers()}
        s.put("companies", [dict(sym=k, cik=v[0], name=v[1]) for k, v in every.items()])
        s.put("prices", [dict(sym=k, day="9999-12-31", src="none") for k in every])
        s.set("special", dict(until=str(first - timedelta(cfg["special"]["book_days"]))))
        every_day, q.days = q.days, lambda a, b: every_day(a, b - timedelta(1))      # in the morning, that day's own list isn't out yet
        while first <= last:
            if cal.is_open(first - timedelta(1)):
                x = look(s, cfg, datetime(first.year, first.month, first.day, 6, 20, tzinfo=cal.ET), lambda text: None, q)
                for n, o in x["offers"].items():
                    new = {k: v for k, v in o.items() if k not in ("papers", "cik", "id") and v not in (None, [], False)}
                    if n not in old and o["end"]:                        # the sentences behind the last day, to check them by eye
                        y, m, d = o["end"].split("-")
                        words, date_there = plain(q.get(o["book"], raw=True).decode("utf-8", "replace")) if o.get("book") else " ".join(plain(p) for _, p in q.documents(o["cik"], n)), f"{MONTHS[int(m) - 1]} {int(d)}, {y}"
                        for hit in list(re.finditer(re.escape(date_there), words))[:3]:
                            print("    ...", words[max(0, hit.start() - 230):hit.end() + 40], flush=True)
                    if new != old.get(n):
                        print(first, o["company"], {k: v for k, v in new.items() if v != old.get(n, {}).get(k)}, f"{len(o['papers'])} papers", flush=True)
                    old[n] = new
                if x["missed"] or first == last:
                    print(first, "missed:", x["missed"], "| offers looked at:", x["seen"], "| odd:", x["odd"], "| calls so far:", q.calls, flush=True)
            first += timedelta(1)


if __name__ == "__main__":
    import sys
    main(*sys.argv[1:3])
