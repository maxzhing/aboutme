"""Round twenty-four: the offers that the reader had missed. The rule itself is tested in test_offers.py and test_guess.py."""
from datetime import date

import numpy as np

from engine import lab_guess as G, lab_missed as M, lab_offers as L, lab_tax as X


def test_the_table():
    rows, known = L.table(M.TABLE), {o["accession"] for o in L.table()}
    assert len(rows) == 13 and len({o["accession"] for o in rows}) == 13 and not known & {o["accession"] for o in rows}            # no test has used them
    assert set(rows[0]) == set(L.table()[0]) and all(o["count"] == "yes" and o["accession"] not in X.FREE for o in rows)
    for o in rows:
        assert date.fromisoformat(o["seen"] or o["filed"]) <= date.fromisoformat(o["filed"]) < date.fromisoformat(o["planned"]) <= date.fromisoformat(o["ended"]), o["company"]
        assert bool(o["paid"]) != bool(o["stopped"]) and (o["kind"] == "nav") == bool(o["pct"] and o["nav"]) and bool(o["new_low"]) == bool(o["changed"]), o["company"]
        assert max(o["high"] or 0, o["new_high"] or 0, (o["nav"] or 0) * (o["pct"] or 0) / 100) > L.LEAST, o["company"]
        if o["paid"] and o["kind"] != "nav":
            assert (o["new_low"] or o["low"]) <= o["paid"] <= (o["new_high"] or o["high"]), o["company"]
    assert set(M.LISTS) <= {o["accession"] for o in rows if not o["symbol"]}


def test_the_pass_rule():
    assert M.verdict([.03, .02, -.01, .04, .01])["passed"]
    assert M.verdict([.03, .02, .04, .01])["parts"] == (False, True, True)                                                         # too few to say anything
    assert M.verdict([.01, .01, .01, -.09, .01])["parts"] == (True, False, True) and M.verdict([.09, .09, -.01, -.01, -.01])["parts"] == (True, True, False)
    assert M.verdict([])["parts"] == (False, False, False)


def test_each_offer_goes_through_the_rule_of_round_twenty_one(monkeypatch):
    """Every stock costs the same every day, once in the price files and once on the SEC's lists. What it makes must be what the rule of round twenty-one makes."""
    days = np.arange("2000-01-03", "2021-01-01", dtype="datetime64[D]")
    days = days[np.is_busday(days)]
    flat, f = np.ones(len(days)), (days, np.ones(len(days)), np.ones(len(days)))
    offers = L.table(M.TABLE)
    price = {o["accession"]: (o["pct"] * o["nav"] / 100 if o["kind"] == "nav" else o["low"]) * .95 for o in offers}
    first = {o["symbol"]: o for o in reversed(offers) if o["symbol"]}                  # two companies are in the table twice, so only the first offer of each has its price
    monkeypatch.setattr(L, "prices", lambda syms, d: {s: np.array([flat * price[first[s]["accession"]], flat * price[first[s]["accession"]], flat * 0, flat]) for s in syms})
    monkeypatch.setattr(M.Z, "closes", lambda d, path: {a: flat * price[a] for a in M.LISTS})
    monkeypatch.setattr(L, "fits", lambda *x: True)
    monkeypatch.setattr(M.Z, "fits", lambda *x: True)
    seen = {}
    got = {x[0]["accession"]: x for x in M.bought(f, lambda o, x, who: seen.setdefault(o["accession"], who))}
    assert len(seen) == 13 and sum(w == "missing" for w in seen.values()) == 4 and seen["0001193805-20-000336"] == "no time"       # called off before the day to buy
    for o in (*first.values(), *(o for o in offers if o["accession"] in M.LISTS)):
        if o["stopped"]:
            continue
        x, p = got[o["accession"]], price[o["accession"]]
        day = int(np.searchsorted(days, np.datetime64(o["planned"]), "right")) - 1 - L.LATE
        assert (x[1], x[2], x[6]) == ("old", day, "paid") and x[4] == p, o["company"]
        assert abs(x[5] - (o["paid"] / (p * (1 + L.COST)) - (1 - L.FUND) ** 2)) < 1e-9 and G.who(o, days[day], p) == "old"
