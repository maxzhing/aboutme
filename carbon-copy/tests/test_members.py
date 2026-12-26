"""Who was in the S&P 500, and when. The list decides which stocks the old tests may pick, so a day too early is a look into the future."""
import csv
import gzip

import numpy as np

from engine import history, lab_members as M

LISTS = {kit: history.member_list(kit) for kit in (True, False)}


def on(day, kit=False):
    return {s for s, first, gone in LISTS[kit] if first <= day <= gone}


def test_nobody_is_in_it_before_joining():
    """The days are the ones that S&P announced at the time. The starter kit had all of these in it since January 1, 1999."""
    joined = dict(amzn="2005-11-18", ebay="2002-07-22", goog="2006-03-31", ma="2008-07-18", gs="2002-07-22", nvda="2001-11-30", bkng="2009-11-06", isrg="2008-06-02", crm="2008-09-15", biib="2003-11-13")
    for kit in (True, False):
        for s, day in joined.items():
            before, after = (str(np.datetime64(day) + np.timedelta64(k, "D")) for k in (-1, 4))
            assert s not in on("2001-06-29", kit) and s not in on(before, kit) and s in on(after, kit), s
    assert "tsla" not in on("2020-12-18") and "tsla" in on("2020-12-21")                       # after its huge climb
    assert "smci" not in on("2024-03-15") and "smci" in on("2024-03-19")


def test_the_ones_that_were_thrown_out_count_until_that_day():
    assert "aal" in on("2024-06-01") and "aal" not in on("2024-12-31")
    assert "etsy" in on("2024-06-01") and "etsy" not in on("2024-12-31")
    assert "aa" in on("2016-06-30") and "aa" not in on("2017-06-30") and "hwm" in on("2017-06-30")          # today's Alcoa is only a part of the old one


def test_a_ticker_that_another_company_uses_today_isnt_counted():
    for kit in (True, False):
        assert "lsi" not in {s for s, *_ in LISTS[kit]} and "ir" not in on("2015-06-30", kit) and "ir" in on("2020-06-30", kit) and "tt" in on("2015-06-30", kit)
        assert "biib" not in on("2002-06-28", kit) and "pld" not in on("2009-06-30", kit) and "cb" not in on("2009-06-30", kit)
        assert not {"brk-a", "len-b", "tap-a"} & {s for s, *_ in LISTS[kit]}


def test_the_list_agrees_with_the_funds_reports():
    """On every report day the list may hold as many companies as the fund really owned, plus the ones that left since the report before."""
    n = {}
    for r in csv.DictReader(gzip.open(M.TABLE, "rt", encoding="utf-8")):
        n[r["day"]] = n.get(r["day"], 0) + 1
    renamed = {"mmc", "fi", "eqr", "psky", "para", "igt", "iac", "atge"}                 # these are in today's list under their old and their new ticker. A price file only knows one of them
    for kit in (True, False):
        rows = [r for r in LISTS[kit] if kit or r[0] not in renamed]
        assert rows == sorted(rows) and len(set(rows)) == len(rows) and all(a < b for _, a, b in rows)
        for s in {x[0] for x in rows}:                                     # a company can't be in it twice at once
            mine = [(a, b) for x, a, b in rows if x == s]
            assert all(p[1] <= q[0] for p, q in zip(mine, mine[1:])), s
        for d in sorted(n):
            if d <= ("2020-10-31" if kit else "2026-06-30"):
                assert sum(first <= d < gone for _, first, gone in rows) <= n[d] + 1, d
    assert len(on("2026-12-24")) >= 495 and len(on("2015-06-30")) > 400


def test_members_by_day():
    days = np.array(["2020-12-17", "2020-12-21", "2024-06-03", "2026-03-02"])
    q = history.member_days(["TSLA", "AAL", "NOSUCH"], days)
    assert q[:, 0].tolist() == [False, True, True, True] and q[:, 1].tolist() == [True, True, True, False] and not q[:, 2].any()


def test_a_price_finds_its_company():
    """Two companies and three tickers: one moved like the first company all the time, one like the second for a while and then became another company's, one like nobody."""
    rng = np.random.default_rng(0)
    T = 40
    P = 50 * np.cumprod(1 + rng.normal(0, .1, (T, 2)), 0)
    other = 30 * np.cumprod(1 + rng.normal(0, .1, T))
    P[:5, 0] = np.nan                                                      # the first company joined on the sixth report day
    R = np.stack([50 * np.cumprod(1 + rng.normal(0, .1, T)), np.r_[P[:20, 1], other[20:]], other], 1)
    R[5:, 0] = P[5:, 0] * 2                                                # a split later on changes nothing
    found = M.pairs(P, R)
    assert {(q, j) for q, j, *_ in found} == {(0, 0), (1, 1)} and dict((q, (a, b)) for q, j, a, b in found) == {0: (5, 39), 1: (0, 19)}
    days = [f"{1990 + k}-12-31" for k in range(T)]
    x = M.stretches(days, [7, 8], P, {7: "One", 8: "Two"}, ["ONE", "TWO", "NOBODY"], R, T - 1)
    assert x == {"ONE": [("1995-12-31", M.NEVER, "1994-12-31", "2029-12-31")], "TWO": [("1990-12-31", M.NEVER, "", "2029-12-31")]}


def test_the_exact_day_only_counts_between_two_reports():
    run = [("2005-12-31", "2009-06-30", "2005-09-30", "2009-03-31")]
    assert M.exact(run, [("2005-11-18", "2009-05-11")]) == [("2005-11-18", "2009-05-11")]
    assert M.exact(run, [("1999-01-01", "2099-12-31")]) == [("2005-12-31", "2009-06-30")]                    # the kit's made-up day
    assert M.exact(run, [("2004-01-05", "2010-01-04")]) == [("2005-12-31", "2009-06-30")]                    # a day that the reports contradict
    assert M.exact([("1994-12-31", M.NEVER, "", "2026-06-30")], []) == [("1990-01-01", M.NEVER)]              # already in the first report


def test_what_the_program_learned_and_what_the_page_shows_come_from_the_right_list():
    """The starter kit brings its own odds and training, from the wrong list. They must never come back"""
    import json

    from engine import config, lab_odds
    brain, kit = json.loads((config.ROOT / "engine" / "starter_brain.json").read_text()), config.kit()
    assert "as they were in the index on each day" in brain["made_from"] and abs(sum(brain["votes"].values()) - 100) < .02 and brain["votes_start"] == kit["votes"]
    assert brain["odds_by_time"]["source"] == lab_odds.SOURCE
    for k in ("short", "long"):
        assert all(brain["odds_by_time"][k][t]["beats_fund"] <= kit["odds_by_time"][k][t]["beats_fund"] for t in kit["odds_by_time"][k]), k
    n = [e["right_list"] for e in brain["exams"]["results"]]
    assert n == sorted(n) and n[-1] and not n[0]                                                                  # the old exams stay in the record, marked
