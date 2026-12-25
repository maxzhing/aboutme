"""The lab: which other papers promise something to owners of few shares? `python -m engine.lab_search count` or `... list <words> <kinds of papers> <first day>`

It only counts and lists papers, with the full-text search of the SEC's own website (2001 until today). No prices, no results, so it isn't a test. It only runs where CONTACT_EMAIL is set.

Why: the only thing that passed fair tests are offers in which owners of fewer than 100 shares go first (rounds eleven, sixteen and seventeen). Those were found by the kind of paper, SC TO-I and the
prospectus of a swap. If other kinds of papers make such a promise often enough, they are worth a test of their own."""
import sys
from collections import Counter
from datetime import date

from . import config
from .sources.sec import SEARCH, SEC

PHRASES = ('"odd lot"', '"odd lots"', '"odd-lot holders"', '"fewer than 100 shares"', '"less than 100 shares"', '"99 or fewer shares"', '"99 shares or less"', '"100 or fewer shares"', '"100 shares or less"',
           '"fewer than 100 shares" "without proration"', '"less than 100 shares" "without proration"', '"fewer than 100 shares" "not be subject to proration"', '"less than 100 shares" "not be subject to proration"',
           '"fewer than 100 shares" "cash election"', '"less than 100 shares" "cash election"', '"100 or fewer shares" "cash election"', '"100 shares or less" "cash election"',
           '"fewer than 100 shares" "small holders"', '"odd lot" "premium" "voluntary"', '"small shareholder" "without proration"', '"small lot" "proration"')
SINCE, UNTIL, PAGE, MOST = "2001-01-01", "2026-12-24", 100, 3000


def ask(client, words, forms="", start=0, since=SINCE, until=UNTIL):
    q = {"q": words, "dateRange": "custom", "startdt": since, "enddt": until, **({"forms": forms} if forms else {}), **({"from": start} if start else {})}
    return client.get(SEARCH, q)


def count(client, say=print):
    """How many papers use these words, by kind of paper, and how many of them are from the last ten years."""
    for words in PHRASES:
        x, new = ask(client, words), ask(client, words, since="2017-01-01")
        kinds = {b["key"]: b["doc_count"] for b in x.get("aggregations", {}).get("form_filter", {}).get("buckets", [])}
        late = {b["key"]: b["doc_count"] for b in new.get("aggregations", {}).get("form_filter", {}).get("buckets", [])}
        say(f"COUNT {words}: {x['hits']['total']['value']} papers, since 2017 {new['hits']['total']['value']}. " + ", ".join(f"{k} {n} ({late.get(k, 0)})" for k, n in kinds.items()))


def listing(client, words, forms, since=SINCE, say=print):
    """One line for each paper: day, form, number of the paper, companies."""
    start, seen, years = 0, set(), Counter()
    while start < MOST:
        x = ask(client, words, forms, start, since, str(date.today()))
        hits = x["hits"]["hits"]
        for h in hits:
            s = h["_source"]
            if s["adsh"] not in seen:
                seen.add(s["adsh"])
                years[s["file_date"][:4]] += 1
                say("HIT", s["file_date"], s["form"], s["adsh"], h["_id"].split(":")[-1], "; ".join(s["display_names"])[:160], sep="|")
        start += len(hits)
        if len(hits) < PAGE or start >= x["hits"]["total"]["value"]:
            break
    say(f"DONE {words} in {forms or 'everything'}: {len(seen)} papers. {dict(sorted(years.items()))}")


def main(what="count", words="", forms="", since=SINCE):
    client = SEC(config.load())
    if client.ready():
        sys.exit(client.ready())
    count(client) if what == "count" else [listing(client, w.strip(), forms, since) for w in words.split("|")]


if __name__ == "__main__":
    main(*sys.argv[1:])
