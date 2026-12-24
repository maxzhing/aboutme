"""Reads stories, filings and posts without any cloud AI: plain rules for what happened, and FinBERT on this computer for tone."""
import math
import re
from collections import Counter

import numpy as np

from . import config

# Tickers that are also everyday words. These need a $ or an exchange in front to count.
WORDS = set("""A ALL AN ANY ARE AS ASO AT BE BIG BIT BOOT BOX BRO CAN CAR CARS CASH CAT CF COKE COLD COST CUT DAY DD DO EAT EL ET EVER EYE FAST FIT
FIVE FLEX FOR FUN GAP GO GOOD HAS HE HOPE IBM IT J K KEY L LAND LIFE LOVE LOW LUV M MA MAIN MAN MAR MAX MET MO NET NEW NEXT NICE NOW O OLD ON ONE
OPEN OR OUT PAY PEAK PLAY POOL POST REAL RUN SAFE SEE SHOP SNOW SO SPOT STEM T TAP TEAM TECH TRUE TWO U UP V VERY W WELL WM WORK X Y YOU Z""".split())
SUFFIX = re.compile(r"[,.]?\s+(inc|incorporated|corp|corporation|co|company|companies|ltd|limited|plc|holdings?|group|n\.?v|s\.?a|lp|trust|"
                    r"technologies|technology|international|enterprises|the|class [a-c]|common stock)\b\.?", re.I)
EVENTS = ["earnings beat", "earnings miss", "guidance up", "guidance down", "contract", "new product", "trial or regulator decision", "buyout",
          "share offering", "lawsuit or probe", "recall", "analyst rating", "leadership change", "insider trade", "industry rule or standard",
          "economy or policy", "rumor", "other"]
RULES = [      # the first rule that fits wins
    ("industry rule or standard", r"post-quantum|quantum-(safe|resistant|proof)|\bnist\b|new (industry )?(rule|standard|regulation)s?\b|(rule|standard|mandate|regulation)s? (for|on|across) (the )?\w+( \w+)? (industry|sector|makers|firms|companies|banks)|regulators? (propose|finali[sz]e|adopt)\w* .*(rule|standard)|(warn|urge)\w* .*(industry|agencies|companies|firms) to (adopt|switch|migrate|move)|industry-wide"),
    ("rumor", r"\brumou?r|reportedly|people familiar|sources say|said to be (exploring|considering|weighing|in talks)|is (exploring|considering|weighing) (a )?(sale|bid|takeover|merger)|in (early |advanced )?talks|speculation|could be a (takeover|buyout) target"),
    ("recall", r"\brecall(s|ed|ing)?\b(?!.*\bearnings call)"),
    ("insider trade", r"\b(ceo|cfo|director|insider|chairman|officer|founder)s?\b.* (buys|bought|sells|sold|purchases?d?|unloads?) .*(shares|stock|stake)|insider (buying|selling)|form 4\b"),
    ("share offering", r"(public|secondary|stock|share|equity|follow-on|at-the-market) offering|(prices|announces|launches) .*offering of .*(shares|stock|convertible)|convertible (senior )?notes|sell .*new shares|dilut"),
    ("analyst rating", r"(upgrad|downgrad|initiat|reiterat)\w*|price target|\b(buy|sell|hold|outperform|underperform|overweight|underweight) rating|analysts? (at|from) "),
    ("buyout", r"\b(to (acquire|buy|merge with)|acquires?|acquisition of|buyout|takeover|merger agreement|to be (acquired|bought)|go(es|ing)? private|agreed to (be )?(buy|bought|acquire))\b"),
    ("guidance up", r"(rais|lift|boost|hik|increas|up)\w* .*(guidance|outlook|forecast|full-year|profit view|targets?\b(?! price))|(guidance|outlook|forecast) (is )?(raised|lifted|above|tops)|guides? (above|higher)|sees .* above (estimates|consensus)"),
    ("guidance down", r"(cut|lower|slash|trim|reduc|withdraw|suspend|pull)\w* .*(guidance|outlook|forecast|full-year|profit view)|(guidance|outlook|forecast) (is )?(cut|lowered|below|disappoint\w*|falls short|weak)|weak (guidance|outlook|forecast)|profit warning|warns (on|of) .*(profit|sales|revenue|earnings|quarter)|guides? (below|lower)"),
    ("earnings miss", r"(miss(es|ed)?|below|fall(s)? short|short of|disappoint\w*) .*(earnings|estimates?|expectations?|consensus|revenue|profit|eps|quarter)|(earnings|profit|revenue|sales|eps|results|quarter\w*) .*(miss(es|ed)?|below|fall(s)? short|disappoint\w*|plunge[sd]?|slump\w*|drop\w*|falls?|decline\w*)|(swings|widens) .*loss|wider(-than-expected)? loss"),
    ("earnings beat", r"(beat|top|exceed|surpass|crush|smash)\w* .*(earnings|estimates?|expectations?|consensus|revenue|profit|eps|forecasts?|street)|(earnings|profit|revenue|sales|eps|results|quarter\w*) .*(beats?|tops?|exceed\w*|surpass\w*|jump\w*|soar\w*|surge\w*|rises?|climb\w*|record|better than)|record (quarter\w*|revenue|profit|sales|earnings)|narrower(-than-expected)? loss"),
    ("trial or regulator decision", r"\bfda\b|phase (1|2|3|i|ii|iii)\b|clinical|trial (data|results|met|fail)|late-stage|ema (approv|recommend)|(approv|clear|reject)\w* .*(drug|device|therapy|vaccine|treatment)|breakthrough (therapy|device)|regulatory approval"),
    ("lawsuit or probe", r"lawsuit|\bsue[sd]?\b|\bsuing\b|probe|investigat\w*|subpoena|\bdoj\b|antitrust|class action|settle[sd]?\b|settlement|\bfine[sd]?\b|charged|indict|fraud|court|jury|patent infring"),
    ("leadership change", r"\b(ceo|cfo|coo|chief \w+( \w+)? officer|chairman|president)\b.*(step|resign|depart|retire|leav|replac|oust|fire|named|appoint|hire|succeed|join)\w*|(names|appoints|hires|taps|ousts|fires) .*(ceo|cfo|coo|chief|chairman|president)|names .*new chief|new (ceo|cfo|chief executive)"),
    ("contract", r"(wins?|won|award\w*|secur\w*|sign\w*|land\w*|receiv\w*) .*(contract|deal|order|agreement|award)|\$[\d.,]+ ?(billion|million|bn|m|b)\b.*(contract|order|deal)|(contract|order) (from|with|worth)|partner(s|ship|ed)? with|supply agreement|(expands|extends) .*(deal|partnership|agreement)"),
    ("economy or policy", r"\bfed\b|federal reserve|interest rates?|rate (cut|hike)|inflation|\bcpi\b|jobs report|payrolls|tariffs?|\bgdp\b|recession|white house|congress|treasury yields?|trade war|government shutdown|executive order"),
    ("new product", r"(launch|unveil|introduc|debut|releas|reveal|roll)\w* .*|new (product|chip|phone|model|platform|drug|service|device|software|robot)\b"),
]
RULES = [(k, re.compile(p, re.I)) for k, p in RULES]
# How big an event usually is when the story names no dollar figure.
USUAL_SIZE = {"earnings beat": .6, "earnings miss": .6, "guidance up": .8, "guidance down": .8, "contract": .4, "new product": .3,
              "trial or regulator decision": .8, "buyout": 1.0, "share offering": .6, "lawsuit or probe": .4, "recall": .4, "analyst rating": .2,
              "leadership change": .3, "insider trade": .2, "industry rule or standard": .3, "economy or policy": .2, "rumor": .2, "other": .2}
TRUST = {"sec": 1.0, "company": .8, "major": .8, "trade": .6, "blog": .3, "crowd": .1}
MAJOR = ("reuters", "bloomberg", "wall street journal", "wsj", "associated press", "cnbc", "financial times", "new york times", "dow jones",
         "barron", "marketwatch", "washington post", "bbc", "the economist")
COMPANY = ("business wire", "businesswire", "globenewswire", "globe newswire", "pr newswire", "prnewswire", "accesswire")
BLOG = ("seeking alpha", "seekingalpha", "motley fool", "fool.com", "zacks", "benzinga", "medium", "substack", "insidermonkey", "tipranks", "yahoo")
MONEY = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)\s*(trillion|billion|million|bn|mn|tn|b|m|t)?\b", re.I)
SCALE = {"trillion": 1e12, "tn": 1e12, "t": 1e12, "billion": 1e9, "bn": 1e9, "b": 1e9, "million": 1e6, "mn": 1e6, "m": 1e6}
UP = """beat beats top tops topped exceed exceeds surpass record strong stronger growth grow grows rise rises rose gain gains jump jumps jumped soar soars
surge surges surged climb climbs upgrade upgraded upgrades raise raises raised lift lifts boost boosts approve approved approves approval win wins won award awarded secures profit
profitable outperform bullish positive success successful breakthrough expand expands accelerate accelerates improved improves higher rally rallies dividend buyback""".split()
DOWN = """miss misses missed below weak weaker weakness fall falls fell drop drops dropped decline declines plunge plunges plunged slump slumps sink sinks tumble tumbles
downgrade downgraded downgrades cut cuts lower lowers lowered slash slashes warn warns warning loss losses lawsuit sue sued sues probe investigation fraud recall recalls recalled
reject rejected rejects fail fails failed bankruptcy default delay delays delayed underperform bearish negative disappoint disappoints disappointing resign resigns layoffs layoff
halt halts suspended dilution offering fine fined charged breach""".split()


def clean(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w$%.&' -]", " ", s or "")).strip()


def tokens(s):
    return [w for w in re.findall(r"[a-z0-9$%.']+", (s or "").lower()) if len(w) > 2 or w[0] == "$"]


def likeness(a, b):
    """0 to 1: how much two texts share, by weight of their words."""
    x, y = Counter(tokens(a)), Counter(tokens(b))
    if not x or not y:
        return 0.0
    dot = sum(x[w] * y[w] for w in x)
    return dot / math.sqrt(sum(v * v for v in x.values()) * sum(v * v for v in y.values()))


def merge_copies(stories, same=.8):
    """Group near-identical stories. Keep the earliest one, and count the outlets."""
    out = []
    for s in sorted(stories, key=lambda s: s["public_at"]):
        for g in out:
            if g["sym"] == s["sym"] and likeness(g["title"], s["title"]) >= same:
                g["sources"].add(s["source"])
                g["outlets"] = len(g["sources"])
                break
        else:
            out.append({**s, "sources": {s["source"]}, "outlets": 1})
    return out


def short_name(name):
    old = None
    n = (name or "").strip()
    while n != old:
        old, n = n, re.sub(r"\s+and$", "", SUFFIX.sub("", n).strip(" ,.&"))
    return n


def about(title, body, sym, name, event=None, keyword_only=False):
    """1.0 if the company is the subject, 0.3 if it is one of a list, 0 if only a keyword links them."""
    if keyword_only:
        return 0.0
    n = short_name(name)
    low, first = f" {title} ".lower(), (body or "")[:600]
    ticker = rf"(\$|\(?(NYSE|NASDAQ|Nasdaq)\s?:\s?){re.escape(sym)}\b"
    plain = rf"\b{re.escape(sym)}\b"
    by_ticker = re.search(ticker, title) or (sym not in WORDS and len(sym) > 1 and re.search(plain, title))
    named = len(n) > 2 and re.search(rf"\b{re.escape(n.lower())}\b", low)
    in_body = (len(n) > 2 and n.lower() in first.lower()) or re.search(ticker, first)
    if not (by_ticker or named):
        return .3 if in_body else 0.0
    others = len(re.findall(r"\$[A-Z]{1,5}\b|\b(?:NYSE|NASDAQ)\s?:\s?[A-Z]+", title)) + title.count(",")
    listed = others >= 2 or re.search(r"\b(stocks|shares of|movers|names|etfs?|sector|peers|and others|among)\b", low) and event not in ("share offering", "insider trade", "leadership change")
    x = .3 if listed else 1.0
    if event in ("industry rule or standard", "economy or policy"):
        x = min(x, .3)                               # a rule for everyone is never mainly about one company
    return x


def event(title, body=""):
    for text in (title, (body or "")[:400]):
        for k, p in RULES:
            if p.search(text or ""):
                return k
    return "other"


def dollars(text):
    best = 0.0
    for m in MONEY.finditer(text or ""):
        unit = (m.group(2) or "").lower()
        after = (text or "")[m.end():m.end() + 12].lower()
        if not unit or after.startswith((" a share", " per share", " price")):
            continue
        best = max(best, float(m.group(1).replace(",", "")) * SCALE[unit])
    return best or None


def size_of(text, kind, sales):
    """Dollars in the story against the last 12 months of sales."""
    usd = dollars(text)
    if usd and sales and np.isfinite(sales) and sales > 0 and kind not in ("industry rule or standard", "economy or policy", "analyst rating"):
        part = usd / sales
        return .2 if part < .01 else .6 if part <= .10 else 1.0
    return USUAL_SIZE[kind]


def source_trust(source):
    s = (source or "").lower()
    if s in TRUST:
        return TRUST[s]
    if "sec.gov" in s or s.startswith("sec "):
        return TRUST["sec"]
    for names, k in ((MAJOR, "major"), (COMPANY, "company"), (BLOG, "blog")):
        if any(n in s for n in names):
            return TRUST[k]
    return TRUST["trade"]


def freshness(title, earlier):
    """1 minus how much it repeats this company's stories of the last 30 days."""
    return 1.0 - max((likeness(title, t) for t in earlier), default=0.0)


def impulse(about_, tone, size, new, trust, move_already_made):
    """move_already_made is in daily wiggles, and 0 if the stock went the other way."""
    return about_ * tone * size * new * trust * (1 - min(1.0, max(0.0, move_already_made) / 3))


def word_tone(text):
    """A rough stand-in used only when FinBERT isn't installed. The app says so when it is in use."""
    w = tokens(re.sub(r"profit (warning|falls?|drops?)", "warning", (text or "").lower()))
    a, b = sum(x in UP for x in w), sum(x in DOWN for x in w)
    return 0.0 if a + b == 0 else .8 * (a - b) / (a + b)


class Reader:
    """FinBERT on the CPU. Trained on 2008 to 2014 text, so it can't remember what stocks did lately."""

    def __init__(self, folder=None):
        self.folder = folder or config.home() / "data" / "models" / "finbert"
        self.session = None
        if (self.folder / "model.onnx").exists() and (self.folder / "tokenizer.json").exists():
            import onnxruntime as ort
            from tokenizers import Tokenizer
            opts = ort.SessionOptions()
            opts.log_severity_level = 3
            self.session = ort.InferenceSession(str(self.folder / "model.onnx"), opts, providers=["CPUExecutionProvider"])
            self.tok = Tokenizer.from_file(str(self.folder / "tokenizer.json"))
            self.tok.enable_truncation(128)
            self.tok.enable_padding()
        self.kind = "FinBERT" if self.session else "word list"

    def tone(self, texts):
        """From -1 to 1 for each text."""
        if not texts:
            return []
        if not self.session:
            return [word_tone(t) for t in texts]
        out = []
        names = {i.name for i in self.session.get_inputs()}
        for k in range(0, len(texts), 16):
            e = self.tok.encode_batch([t or "" for t in texts[k:k + 16]])
            feed = {"input_ids": np.array([x.ids for x in e], np.int64), "attention_mask": np.array([x.attention_mask for x in e], np.int64),
                    "token_type_ids": np.array([x.type_ids for x in e], np.int64)}
            y = self.session.run(None, {a: b for a, b in feed.items() if a in names})[0]
            p = np.exp(y - y.max(1, keepdims=True))
            p /= p.sum(1, keepdims=True)
            out += [float(q[0] - q[1]) for q in p]            # the model's order is positive, negative, neutral
        return out


def read(stories, sym, name, reader, sales=None, earlier=(), already=lambda s: 0.0):
    """Turn raw stories about one company into rows with every part of the impulse written down."""
    out, seen = [], list(earlier)
    groups = merge_copies(stories)
    tones = reader.tone([g["title"] for g in groups])
    for g, tone in zip(groups, tones):
        kind = event(g["title"], g.get("body"))
        a = about(g["title"], g.get("body"), sym, name, kind, g.get("keyword_only", False))
        z = size_of(f"{g['title']} {(g.get('body') or '')[:400]}", kind, sales)
        new = freshness(g["title"], seen)
        t = g.get("trust") or source_trust(g["source"])
        did = already(g) if a > 0 else 0.0
        did = max(0.0, did * (1 if tone >= 0 else -1))
        out.append(dict(id=g["id"], sym=sym, public_at=g["public_at"], source=g["source"], kind=g.get("kind", "news"), title=g["title"],
                        body=(g.get("body") or "")[:500], outlets=g["outlets"], event=kind, about=a, tone=tone, size=z, fresh=new, trust=t,
                        priced=did, impulse=impulse(a, tone, z, new, t, did)))
        seen.append(g["title"])
    return out


# ---- filings ---------------------------------------------------------------------------------------------
MERGER = re.compile(r"agreement and plan of merger")
PAID_OUT = re.compile(r"(each|every) (issued and outstanding )?share .{0,300}(converted into|right to receive)", re.S)
FRAUD = re.compile(r"\b(charged (it |the company |us )?with|indicted (for|on)|indictment (charging|alleging|for)|(civil|criminal) charges of|(securities and exchange commission|\bsec|department of justice|attorney general|attorney's office)\b.{0,80}\b(filed|brought|unsealed) .{0,60}(complaint|charges|indictment))\b.{0,160}?\b(securities |accounting |wire )?fraud\b", re.S)
SHORTFALL = re.compile(r"not in compliance|non-?compliance|no longer (meets|satisfies|complies|in compliance)|fail(s|ed|ure)? to (meet|satisfy|comply|maintain|timely)|deficienc|delisting determination|(delist|suspend trading in) (the company|our|its)")


def buys_the_other(t, name):
    """In a merger filing: is this company the buyer? The buyer owns the shell company that does the merging."""
    who = [r"the company"] + ([re.escape(short_name(name).lower())] if short_name(name) else [])
    who = "|".join(who)
    return bool(re.search(rf"subsidiary of ({who})\b", t) or re.search(rf"\b({who})\b[^.;]{{0,80}}\(\W{{0,3}}(parent|the purchaser|acquiror|acquirer|buyer)\W{{0,3}}\)", t))


def tag_filing(form, items, text, name=""):
    """One word that says what matters in a filing: buyout, fraud, delisting, resigned, dismissed, offering, debt. Or nothing.
    A lawsuit by shareholders isn't a fraud charge. Only the police, a prosecutor or a regulator can bring one."""
    t, items = (text or "")[:60000].lower(), items or ""
    if form.startswith("8-K"):
        if "1.01" in items and MERGER.search(t) and PAID_OUT.search(t) and not buys_the_other(t, name):
            return "buyout"
        if FRAUD.search(t):
            return "fraud"
        if "3.01" in items and SHORTFALL.search(t) and not re.search(r"voluntar\w+", t):
            return "delisting"
        if "4.01" in items:
            return "resigned" if re.search(r"resign|declin\w+ to stand", t) else "dismissed"
    if form.startswith(("424B", "S-1", "F-1")):
        if re.search(r"notes due|senior notes|debentures|% notes|medium-term notes|structured|linked (to|notes)|preferred stock", t[:8000]) and not re.search(r"convertible|shares of (our )?common stock", t[:3000]):
            return "debt"
        return "offering"
    return ""


def guidance_from(text):
    """+1 if a press release raises guidance, -1 if it cuts it, 0 if it says neither."""
    t = clean(text)[:40000]
    up = re.search(r"\b(rais(es|ed|ing)|increas(es|ed|ing)|lift(s|ed)) (its |our |the )?((full|fiscal)[- ]year |fy ?\d* |annual |\d{4} )*(\w+ ){0,3}(guidance|outlook|forecast)", t, re.I)
    down = re.search(r"\b(lower(s|ed|ing)|reduc(es|ed|ing)|cut(s|ting)?|withdr(aws|ew|awing)|suspend(s|ed|ing)) (its |our |the )?((full|fiscal)[- ]year |fy ?\d* |annual |\d{4} )*(\w+ ){0,3}(guidance|outlook|forecast)", t, re.I)
    return (1 if up else 0) - (1 if down else 0)


CUSTOMER = re.compile(r"([A-Z][\w&.'-]+(?:[ ,]+(?:[A-Z][\w&.'-]+|of|and|&)){0,4}?),?\s+(?:accounted for|represented|comprised|contributed)\s+(?:approximately |about |more than |over )?(\d{1,2}(?:\.\d+)?)\s?%\s+of\s+(?:our |the Company's |its |total |consolidated |net )*(?:net )?(?:sales|revenues?)")


def customers_in(text, by_name):
    """Big customers named in a 10-K: {ticker: share of sales}. by_name maps a short lower-case name to a ticker."""
    out = {}
    for m in CUSTOMER.finditer(text or ""):
        k = short_name(m.group(1)).lower()
        for key in (k, " ".join(k.split()[-2:]), k.split()[-1] if k else ""):
            if key in by_name:
                out[by_name[key]] = max(out.get(by_name[key], 0), float(m.group(2)) / 100)
                break
    return out


def mentions(text, phrases, exclude=()):
    t = (text or "").lower()
    for e in exclude:
        t = t.replace(e.lower(), " ")
    return sum(len(re.findall(rf"\b{re.escape(p.lower())}", t)) for p in phrases)


STOP = set("the of and to in a for on our we is or as by with that are be from this at an which may not have has it its such any other these their will can been were was if no us all more".split())


def phrases_of(text):
    """2 and 3 word phrases in a filing, counted once per filing."""
    w = re.findall(r"[a-z][a-z-]+", (text or "").lower())
    out = set()
    for n in (2, 3):
        for i in range(len(w) - n + 1):
            p = w[i:i + n]
            if not any(x in STOP or len(x) < 3 for x in p) and readable(p):
                out.add(" ".join(p))
    return out


def readable(words):
    """Is it something a person would write? Filings also hold codes for computers, like us-gaap researchanddevelopmentexpense."""
    return all(len(x) <= 20 and "gaap" not in x and "xbrl" not in x for x in words)


def new_phrases(before, now, times=3, companies=5):
    """Phrases that grew at least 3 times, across at least 5 companies. before and now map a company to its phrases."""
    a, b = Counter(p for s in before.values() for p in s), Counter(p for s in now.values() for p in s)
    na, nb = max(len(before), 1), max(len(now), 1)
    out = [(p, n, a[p]) for p, n in b.items() if n >= companies and (n / nb) >= times * max(a[p], 1) / na]
    return sorted(out, key=lambda x: (-x[1] / (x[2] + 1), x[0]))
