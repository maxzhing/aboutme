"""The lab, a correction: Canada keeps part of the money. `python -m engine.lab_tax`

This isn't a test of a new idea. It corrects a mistake in rounds eleven, seventeen and twenty-one, found on December 25, 2026, while the papers for the next round were read.

THE MISTAKE. When a Canadian company buys back its own shares with such an offer, nearly all of the money counts as a dividend there, and Canada keeps 15% of it if the owner lives in the U.S. (25% elsewhere).
Selling the same shares on the market costs nothing of the kind, and the papers themselves suggest that. Rounds eleven, seventeen and twenty-one counted the full price. For offers that bring 2 to 4%, a cut of
4 to 12% turns a gain into a loss.

WHO IS HIT. The words "subject to Canadian withholding tax at a rate of 25%" stand in the first paper, so it's known before the day to buy. `special.kept` looks for them. I ran it over the first papers of all 797
offers that count in the table: it finds 16, and 6 of them were bought. At one of these, Seaspan, the words are only about a case that the company rules out. So the program leaves out one good offer in 797 for no
reason, and that's cheaper than the other mistake. In no other country did owners in the U.S. lose a part of the whole price: Israel takes a part of the gain, and nothing from whoever signs that they live elsewhere,
and Ireland makes an exception for shares that are traded on a stock exchange (Global Indemnity, 2012).

THE SWAPS DON'T HAVE IT. 25 of the 26 were made by American companies. The 26th, Medtronic (2026), is Irish, and its prospectus says that such a tax shouldn't arise. The same goes for the one that is planned: Eaton is
Irish too, and its draft says that the deal only happens if its tax lawyers confirm that owners from elsewhere have no Irish tax to pay on it. So the lookout doesn't ask this question about swaps. A false alarm would
hide the best kind of offer.

THE CORRECTION. The lookout and the third practice account leave such offers out. So they are taken out of the tests too, and the verdicts are worked out again. For information: what the rule would have brought if
it had bought them all the same.

THE RESULT. Five offers lose 5 to 12% of their money: Magna (2007) -0.3% becomes -8.6%, MDS (2010) -0.9% becomes -6.9%, AuRico (2013) -1.8% becomes -6.4%, XBiotech (2020) +36.6% becomes +20.5%, and Algoma (2022)
-2.8% becomes -11.7%. Without these five and Seaspan:
  Round eleven          101 offers instead of 102, +3.6% better than the fund on average instead of +3.9%. It had failed anyway.
  Round seventeen       51 instead of 54, +4.9% instead of +4.7%, 80% better than the fund, t 6.7. It still passes all four parts.
  Round twenty-one      76 instead of 78, +2.2% instead of +2.1%, 78%, t 5.0. It still passes all three parts.
  All offers of money   234 instead of 240, +3.3% instead of +3.4%, 75%, t 8.9. The 12 since 2023 made as much as the fund (-0.1%).
With the 26 swaps it's 260 offers, 199 of them better than the fund. All in one account, the lead over the fund a year since 2001 (last 10 years, since 2023), and years ahead:
  $5,000,  at most 10% in one offer: +3.8% (+1.9%, +0.5%), 23 of 26.   25%: +9.0% (+4.7%, +1.7%), 23 of 26.   50%: +13.1% (+7.6%, +3.6%), 23 of 26.
  $10,000, at most 10%:              +3.8% (+2.0%, +0.6%), 23 of 26.   25%: +7.2% (+3.7%, +1.8%), 23 of 26.   50%:  +9.9% (+5.7%, +3.3%), 24 of 26.
  $20,000, at most 10%:              +3.2% (+1.6%, +0.7%), 23 of 26.   25%: +5.0% (+2.9%, +1.7%), 24 of 26.   50%:  +6.6% (+4.4%, +3.6%), 24 of 26.
Rounds nineteen and twenty failed with these offers in them, and weren't run again.

ROUND TWENTY-TWO WAS SET ASIDE FOR THE SAME REASON, before any price was looked up, so it doesn't count as a try. It was meant to give the rule the offers that no test had used: Canadian companies hand in another form
(SC13E4F), and so do outsiders who bid for a company (SC TO-T). I read 25 papers of the first kind, from 2002 on. 16 of them are about normal shares that cost enough, and in all 16 Canada takes its cut. Of 7 outsiders only
two let owners of fewer than 100 shares go first, but the shares of one weren't traded (Belk, 2003), and the other paid with shares (CVR Energy for CVR Refining, 2018)."""
import json

import numpy as np

from . import config, lab_first as F, lab_guess as G, lab_lost as Z, lab_offers as L

CUT = .15                                                              # what Canada keeps of a dividend that goes to the U.S.
FREE = {"0001047469-07-006540": 42.14, "0000950123-10-014409": 5.23, "0001047469-12-011306": 5.78, "0001387131-20-000238": 8.86, "0001193125-22-177083": 5.43,            # the part of each share's price that isn't
        "0001193125-11-338868": None}                                                                                                                              # taxed, in Canadian dollars, from the papers
SIZES, PARTS = (5000, 10000, 20000), (.10, .25, .50, 1.0)


def cut(o, dollar):
    """The part of the money that Canada keeps. dollar: what a Canadian dollar cost on the last day."""
    free = FREE[o["accession"]]
    return CUT * (1 - free * dollar / float(o["paid"])) if free else 0.


def main():
    f = L.fund()
    days, r = f[0], G.bought(f)
    year, first, until = (lambda x: int(str(days[x[2]])[:4])), L.ERAS[0][0], L.ERAS[-1][1]
    fx, lost = L.prices(["FXC"], days)["FXC"][1], {o["accession"] for o in Z.table()}
    hit = [x for x in r if x[0]["accession"] in FREE]
    r2 = [x for x in r if x not in hit]
    after = {}
    print(f"{len(hit)} of the {len(r)} offers that were bought say that Canada keeps a part:")
    for x in hit:
        k = cut(x[0], fx[int(np.searchsorted(days, np.datetime64(x[0]["ended"])))] / 100)
        after[x[0]["accession"]] = x[5] - k * float(x[0]["paid"]) / (x[4] * (1 + L.COST))
        print(f"   {x[0]['company']}, {days[x[2]]}: Canada keeps {k:.1%} of the money, so {x[5]:+.1%} becomes {after[x[0]['accession']]:+.1%}")
    save = {}

    def row(name, xs):
        s = F.numbers(xs, G.BEST)
        save[name] = s | dict(wins=int((np.array(xs) > 0).sum()))
        print(f"   {name}: {s['offers']} offers, {save[name]['wins']} better than the fund ({s['won']:.0%}), average {s['mean']:+.2%} (middle {s['middle']:+.2%}, t {s['t']:.1f}), worst {s['worst']:+.1%}, without the 5 best {s['rest']:+.2%}")
    kinds = (("round eleven", lambda x: x[1] == "old" and x[0]["accession"] not in lost), ("round seventeen", lambda x: x[1] == "old" and x[0]["accession"] in lost), ("the old rule", lambda x: x[1] == "old"),
             ("round twenty-one, its exam", lambda x: x[1] == "new" and year(x) <= G.EXAM), ("all offers of money", lambda x: True), ("since 2023", lambda x: year(x) > G.EXAM), ("2013 to 2022", lambda x: 2013 <= year(x) <= 2022))
    for title, rows, lead in (("AS IT WAS TOLD", r, lambda x: x[5]), ("CORRECTED, WITHOUT THEM", r2, lambda x: x[5]), ("for information, bought all the same", r, lambda x: after.get(x[0]["accession"], x[5]))):
        print(f"\n{title}")
        for name, which in kinds:
            row(f"{title}: {name}", [lead(x) for x in rows if which(x)])
    v = Z.verdict([x[5] for x in r2 if x[1] == "old" and x[0]["accession"] in lost])
    print(f"\nRound seventeen's rule, corrected: {'PASSED' if v['passed'] else 'failed'}, parts {v['parts']}")
    swaps = [(*v["days"], v["price"], v["lead"], int(v["bought"][:4])) for v in json.load(open(config.data_dir("lab") / "swaps.json"))["the rule"]["each"]]
    line, years, n = (lambda x: (x[2], x[3], x[4], x[5], year(x))), range(first, until + 1), G.EXAM - first + 1
    acc = {(kind, size, part): Z.account([line(x) for x in r2 if kind == "new" or x[1] == "old"] + swaps, size, part, years) for kind in ("old", "new") for size in SIZES for part in PARTS}
    w = G.verdict([x[5] for x in r2 if x[1] == "new" and year(x) <= G.EXAM], *({(s, p): acc[k, s, p][:n] for s in G.SIZES for p in G.PARTS} for k in ("old", "new")))
    print(f"Round twenty-one's rule, corrected: {'PASSED' if w['passed'] else 'failed'}, parts {w['parts']}")
    both = np.array([x[5] for x in r2] + [x[3] for x in swaps])
    print(f"\nOffers of money and swaps together: {len(both)}, {(both > 0).sum()} better than the fund, {both.mean():+.2%} on average. In one account, corrected (old guess | new guess):")
    table = []
    for size in SIZES:
        for part in PARTS:
            a, b = acc["old", size, part], acc["new", size, part]
            table.append([size, part, b.mean(), b[-10:].mean(), b[-4:].mean(), int((b > 0).sum()), b.min()])
            print(f"   ${size:>6,} at most {part:>4.0%}: " + " | ".join(f"{x.mean():+.2%} a year, last 10 years {x[-10:].mean():+.2%}, since 2023 {x[-4:].mean():+.2%}, ahead in {(x > 0).sum()} of {len(x)}, worst {x.min():+.1%}" for x in (a, b)))
    json.dump(dict(rows=save, seventeen=v, twenty_one=w, both=[len(both), int((both > 0).sum()), both.mean()], table=table, after=after), open(config.data_dir("lab") / "tax.json", "w"), indent=1, default=float)


if __name__ == "__main__":
    main()
