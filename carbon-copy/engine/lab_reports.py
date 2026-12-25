"""Reads the official reports of Vanguard's index funds: which stocks a fund owned on the last day of a quarter, how many shares, and what they were worth.

Value divided by shares is the price of that day, also for companies that failed later. That's why the lab uses them: every free price file leaves out most of the companies that failed.
A table only counts if the values of all its stocks add up to the total that the report prints."""
from __future__ import annotations

import html
import re

NUMBER = re.compile(r"\$?\s?\(?\d{1,3}(?:,\d{3})*\)?|\$?\s?\d+")
JUNK = re.compile(r"[-=_\s.]*|<[^>]*>|[$*^,~#@!+§†‡¤•\s\d.%()]+|--|\(continued\)")
HEAD = re.compile(r"(?i)\W*(market|shares?|value|0*|percentage|ofnet|assets|marketvalue.*|value\W+0*|shares\W+0*|caption|table|[sc]|.*index(fund|trust).*|total\d+largeststocks|scheduleofinvestments.*|statementofnetassets.*)\W*")          # without spaces
MONTH = "January|February|March|April|May|June|July|August|September|October|November|December"


def loose(words: str) -> str:
    """Some reports have spaces inside the words ("Com m on Stoc k s"), so a space may stand anywhere."""
    return r"\s+".join(r"\s?".join(w) for w in words.split())


START = re.compile(rf"(?i){loose('Common Stock')}\s?s?\s*(?:\(\s*[\d.\s]+%\s*\)|(?=\n\s*-{{5,}})|(?=[ \t]*\n))")
END = re.compile(rf"(?i){loose('Common Stock')}\s?s?\s*(?:\(\s*[\d.\s]+%\s*\)\s*)?(?:\(\d\)|\d)?(?:\s|<[sc]>)*\(\s*{loose('Cost')}[^)]*\)?")


def number(s: str) -> int:
    return int(re.sub(r"\D", "", s))


def cells(text: str):
    """Every piece of text or number in reading order. Lines without tabs are cut at two or more spaces."""
    for line in text.split("\n"):
        for c in re.split(r"\t|\s{2,}|\s\$\s?", line):
            c = c.strip()
            if re.fullmatch(r"[\s.$\d,]+", c): c = re.sub(r"[\s.]", "", c)          # dots that lead to a number, and spaces inside it
            m = re.fullmatch(r"(.*[A-Za-z.)&'’].*?[.\sA-Za-z)])\s?(\d(?:\s?\d){0,2}\s?(?:,(?:\s?\d){3})+)", c)          # "Coca-Cola Enterprises Inc. 2,506,383" in one piece
            if m: yield m[1].strip(); yield re.sub(r"\s", "", m[2])
            elif c: yield c


def clean(name: str) -> str:
    """The company's name without footnote marks, the page's heading, or the heading of its industry, like "Technology (15.1%)"."""
    name = html.unescape(re.sub(r"<[^>]*>", " ", name))
    name = re.sub(r"(?i)^.*(?:-{5,}|={5,}|\(continued\)|^page \d+(?=\s))\s*", "", name)
    name = re.sub(rf"(?i)^.*(?:(?:{MONTH})\s+\d{{1,2}},\s*\d{{4}}|statement of net assets(?:\s*\(continued\))?|schedule of investments)\s*", "", name)
    name = re.sub(r"^.*\(\s*[\d.\s]+%\s*\)\s*(?:\(\d\)\s*|\d\s+)?", "", name)
    name = re.sub(r"^(?:[*^~#@!+†‡§,•-]|\(\d\)|\d(?=\s)|o\s+(?=[A-Z])|\s)+", "", name)
    return re.sub(r"\s+", " ", re.sub(r"\s*\(\d\)\s*$", "", name)).strip()


def rows(text: str) -> list[tuple]:
    """Every (name, shares, value in $1,000) in a piece of a table."""
    out, name, numbers = [], [], []
    for c in cells(text):
        if re.fullmatch(r"\$?\s?[-–—]+", c) and len(numbers) == 1: c = "0"          # "—" means worth less than $500
        if NUMBER.fullmatch(c):
            numbers.append(number(c))
            if len(numbers) == 2:
                who = clean(" ".join(name))
                if who and numbers[0] > 0 and numbers[1] < numbers[0] * 1000: out.append((who, *numbers))          # no share costs $1,000,000, so that would be a sum in between
                name, numbers = [], []
        elif not JUNK.fullmatch(c) and not HEAD.fullmatch(re.sub(r"\s", "", c)):
            if numbers: name, numbers = [], []          # a sum in between, it belongs to no stock
            name.append(c)
    return out


def tables(text: str) -> list[dict]:
    """Every table of common stocks: its rows, the sum of the values, and the total that the report prints. "Common stocks" can stand in several places before a table, so it takes the start that fits the printed total best."""
    out, last = [], 0
    for end in END.finditer(text):
        starts = [m.end() for m in START.finditer(text, last, end.start())]
        printed = [number(c) for c in cells(text[end.end():end.end() + 160]) if NUMBER.fullmatch(c)] + [number(x) for x in re.findall(r"\d[\d,]{4,}", text[end.start():end.end()])]
        printed = [x for x in printed if x]
        best, tail = None, []
        for a, b in reversed(list(zip(starts, starts[1:] + [end.start()]))):
            tail = rows(text[a:b]) + tail
            total = sum(r[2] for r in tail)
            near = min(printed, key=lambda x: abs(x - total)) if printed else 0
            miss = abs(total / near - 1) if near else 9
            if best is None or miss < best[0]: best = (miss, tail, total, near)
        if best: out.append({"rows": best[1], "sum": best[2], "printed": best[3]})
        last = end.end()
    return out


SHORT = {"incorporated": "inc", "corporation": "corp", "company": "co", "companies": "cos", "limited": "ltd", "international": "intl", "laboratories": "labs", "manufacturing": "mfg", "brothers": "bros",
         "industries": "inds", "holdings": "holding", "communications": "comm", "technologies": "tech", "technology": "tech", "financial": "finl", "services": "svcs", "service": "svcs", "systems": "sys",
         "american": "amer", "national": "natl", "group": "grp", "products": "prod", "and": "&", "insurance": "ins", "pharmaceuticals": "pharm", "pharmaceutical": "pharm", "resources": "res", "associates": "assoc"}
DROP = {"inc", "corp", "co", "cos", "ltd", "plc", "the", "sa", "nv", "lp", "llc", "ag", "se", "com", "new", "de", "grp", "holding", "&", "trust", "reit", "lc"}


def key(name: str) -> str:
    """One way to write a name, so that "The Coca-Cola Co." and "Coca-Cola Co." are the same."""
    n = re.sub(r"[.'’]", "", re.sub(r"\(.*?\)|\bcom(mon)? (stock|shares)\b|\bordinary shares\b", " ", name.lower().replace("’", "'").replace("–", "-")))
    kind = re.search(r"\b(?:class|cl|series) ([a-z])\b", n)
    abroad = " adr" if re.search(r"\badrs?\b", n) else ""
    n = re.sub(r"[^a-z0-9& ]", " ", re.sub(r"\b(?:class|cl|series) [a-z]\b|\badrs?\b|\bnon-?voting\b|\bvoting\b", " ", n))
    words = [SHORT.get(w, w) for w in n.split()]
    return " ".join([w for w in words if w not in DROP] or words) + (f" |{kind[1]}" if kind else "") + abroad


def quarter(filed: str) -> str:
    """The last day of the quarter that a report is about. It's filed within three months after it."""
    year, month = int(filed[:4]), int(filed[5:7])
    return f"{year - 1}-12-31" if month <= 3 else f"{year}-{('03-31', '06-30', '09-30')[(month - 4) // 3]}"
