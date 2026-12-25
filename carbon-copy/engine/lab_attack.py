"""The lab, twenty-ninth round: funds that an outside investor pressures to pay out their full value. `python -m engine.lab_attack papers` (only where CONTACT_EMAIL is set)

SET ASIDE before any result was looked at (December 25, 2026), so it doesn't count as a try. This file only lists the papers.

The idea: a closed-end fund often costs less than the things inside it. Whoever owns more than 5% of it and wants a change must say so at the SEC within days (Schedule 13D), and who only holds the shares hands in a shorter paper
(13G). So a first 13D by somebody who isn't the fund's own manager mostly means pressure: buy back shares at their full value, turn into a normal fund, or close. A study of 1988 to 2003 (Bradley, Brav, Goldstein and Jiang, 2010)
saw the gap halve on average. With funds that move like the S&P 500 there would be little luck in it.

WHAT THE COUNT SAYS. The 410 funds of `lab_funds.csv` have 656 such first papers since 1996. 230 are about preferred shares, which banks buy. 93 come from the funds themselves, their managers or other insiders, and 47 are repeats
by the same investor within 3 years. 286 are left, 7 of 10 from only three investors (Saba, Karpus, Bulldog), and in 197 the fund was usable on that day (`lab_funds.usable`). But only 44 of those moved like the S&P 500
(`lab_funds.LIKE`): 26 from 2006 to 2022, 5 in 2023, 11 in 2024 and 2 since.

WHY THAT ISN'T ENOUGH.
  1. Luck stays too big. Over one year, one such fund swings by 15% against the S&P 500. With 44 cases even a real lead of 5% each would only give a t of about 2.2, and 3 is needed. No result could have passed.
  2. The lead would be small even if the study still holds. Half of a usual gap is about 5%, once. But the average fund that moves like the S&P 500 made 3.5% a year less than the S&P 500 fund in 2011 to 2018 and 4.4% less in 2019
     to 2026 (round thirteen). So nearly all of it would go into catching up."""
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
