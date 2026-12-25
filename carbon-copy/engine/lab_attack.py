"""The lab, twenty-ninth round: funds that an outside investor pressures to pay out their full value. `python -m engine.lab_attack papers` (only where CONTACT_EMAIL is set)

FIRST STEP, ONLY COUNTING. Nobody looked at a price or a result yet. Whoever owns more than 5% of a company and wants something from it must say so at the SEC within days (Schedule 13D). Who only holds the shares hands in a
shorter paper (13G). So a first 13D for a closed-end fund, by somebody who isn't its own manager, mostly means pressure: buy back shares at their full value, turn into a normal fund, or close. This lists those papers."""
import csv
import re
import sys

from . import config, lab_funds
from .sources.sec import SECOffers
from .special import plain

FIRSTS, LATERS = ("SC 13D", "SCHEDULE 13D"), ("SC 13D/A", "SCHEDULE 13D/A")
CLASS = 110                                                            # letters in front of "(Title of Class of Securities)" that are kept


def every(client, cik):
    """[(day, exact time, form, number of the paper)] of everything that the SEC has under this fund's number, also what others handed in about it."""
    x, out = client.get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")["filings"], []
    for r in [x["recent"]] + [client.get(f"https://data.sec.gov/submissions/{p['name']}") for p in x["files"]]:
        out += zip(r["filingDate"], r["acceptanceDateTime"], r["form"], r["accessionNumber"])
    return sorted(set(out))


def cover(raw):
    """Who handed the paper in, about whom, and for which kind of share."""
    head, _, body = raw.partition("<DOCUMENT>")
    about, _, by = head.partition("FILED BY:")
    names = lambda t: list(dict.fromkeys(n.strip() for n in re.findall(r"COMPANY CONFORMED NAME:\s*([^\r\n]+)", t)))
    kind = re.search(r"<(?:\w+:)?securitiesClassTitle>([^<]+)", body)
    text = plain(body[:60000])
    t = re.search(r"(?i)\(?\s*Title of (?:the )?Class(?:es)? of (?:Equity )?Securities", text)
    return names(by), names(about), (kind[1] if kind else text[max(0, t.start() - CLASS):t.start()] if t else "?").strip()


def papers(client, say=print):
    """One line for each first 13D, and one for each fund with how many papers of both kinds there are."""
    funds = {}
    for r in csv.DictReader(open(lab_funds.LIST)):
        funds.setdefault(int(r["cik"]), []).append(r["symbol"])
    for cik, syms in funds.items():
        rows = every(client, cik)
        firsts = [r for r in rows if r[2] in FIRSTS]
        say("FUND", cik, "/".join(syms), rows[0][0] if rows else "-", rows[-1][0] if rows else "-", len(firsts), sum(r[2] in LATERS for r in rows), " ".join(r[0] for r in rows if r[2] in LATERS), sep="|")
        for day, at, form, paper in firsts:
            by, about, kind = cover(client.get(f"https://www.sec.gov/Archives/edgar/data/{cik}/{paper}.txt", raw=True).decode("utf-8", "replace"))
            say("HIT", cik, "/".join(syms), day, at, form, paper, "; ".join(by)[:200], "; ".join(about)[:100], kind, sep="|")


def main():
    if sys.argv[1:] == ["papers"]:
        client = SECOffers(config.load())
        if client.ready():
            sys.exit(client.ready())
        papers(client)


if __name__ == "__main__":
    main()
