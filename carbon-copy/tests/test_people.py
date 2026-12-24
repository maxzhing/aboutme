"""The tenth round of the lab: who bought what is matched to the right company, nothing is known too early, and the exam can tell real knowledge from luck."""
import numpy as np

from engine import demo, lab, lab_people as P, lab_wide as W

D = lambda s: np.datetime64(s, "D")


def test_every_price_gets_the_right_company():
    spans = [(1, "OLD", D("2005-01-01"), D("2015-10-05"), 90), (2, "OLD", D("2015-10-08"), D("2022-06-01"), 90), (2, "NEW", D("2022-06-03"), D("2026-12-01"), 40),      # reorganized, then renamed
             (3, "ABC", D("2006-01-01"), D("2012-03-01"), 50), (4, "ABC", D("2019-01-01"), D("2026-12-01"), 20),                                                         # one ticker, two companies
             (5, "BRK.B", D("2006-01-01"), D("2026-12-01"), 99)]
    first, last = np.array([D("2004-01-01"), D("2019-02-01"), D("2006-02-01"), D("2004-01-01"), D("2004-01-01")]), np.array([D("2026-12-20"), D("2026-12-20"), D("2012-02-20"), D("2026-12-20"), D("2026-12-20")])
    own = P.owners(["new", "abc", "abc", "brk-b", "nobody"], first, last, spans)
    assert own[1] == [(0, D("2005-01-01"), D("2015-10-08"))] and own[2] == [(0, D("2015-10-08"), P.END)]
    assert [j for j, *_ in own[4]] == [1] and [j for j, *_ in own[3]] == [2] and [j for j, *_ in own[5]] == [3] and len(own) == 5
    ciks, days = np.array([1, 1, 2, 2, 9]), np.array([D("2010-01-01"), D("2016-01-01"), D("2010-01-01"), D("2016-01-01"), D("2016-01-01")])
    col, day, who = P.spread(own, ciks, days, np.arange(5))
    assert who.tolist() == [0, 3] and col.tolist() == [0, 0]            # each number only counts while the company used it
    find = P.number_on(spans)
    assert find("ABC", D("2010-01-01")) == 3 and find("ABC", D("2020-01-01")) == 4 and find("BRK-B", D("2020-01-01")) == 5 and find("ZZZ", D("2020-01-01")) == -1


def test_nothing_is_known_too_early():
    z = dict(bosses_col=np.array([0, 0, 0, 1, 1]), bosses_day=np.array([D("2020-01-10"), D("2020-01-20"), D("2020-01-20"), D("2020-01-21"), D("2019-10-01")]), bosses_who=np.array([7, 7, 8, 7, 9]))
    assert P.people(z, "bosses", D("2020-01-20"), 3).tolist() == [2, 0, 0]                 # the same person counts once, tomorrow's purchase and one from over 90 days ago don't
    assert P.people(z, "bosses", D("2020-01-21"), 3).tolist() == [2, 1, 0]
    z = dict(investors_col=np.array([0, 1, 1, 2, 0]), investors_day=np.array([D("2020-02-14"), D("2020-02-14"), D("2020-05-15"), D("2020-05-15"), D("2019-01-01")]), investors_who=np.array([1, 1, 1, 1, 2]))
    assert P.fans(z, D("2020-05-14"), 3).tolist() == [1, 1, 0]                             # investor 2's last report is too old
    assert P.fans(z, D("2020-05-15"), 3).tolist() == [0, 1, 1]                             # only the newest report counts


def test_the_jump_after_a_report_is_the_live_clue():
    from engine.analysts import growth
    m = demo.small_market(n=30, years=3.4)
    t, day = 600, m.days.astype("datetime64[D]")
    rng = np.random.default_rng(0)
    k = rng.integers(500, 640, 30)                                                         # some reports are too old, some come later
    z = dict(reports_col=np.arange(30), reports_day=day[k])

    class Book:
        def report_day(self, syms):
            return [str(day[i]) if i <= t else None for i in k]

    class View:
        n, days, f, spy, book, syms = 30, m.days, m.f, m.spy, Book(), m.syms
    View.t = t
    a, b = P.reaction(m, z, t), growth.reaction(View, P.FRESH)
    assert np.allclose(a, b, equal_nan=True) and 5 < np.isfinite(a).sum() < 28


def test_the_live_clues_are_the_tested_ones():
    from engine.book import OLD_BOOK, PEOPLE_DAYS, Book
    from engine.sources import Investors
    assert (PEOPLE_DAYS, OLD_BOOK, Investors.places) == (P.BACK, P.STALE, P.PLACES)
    rng, n, z, b = np.random.default_rng(3), 25, {}, Book()
    syms, day = [f"S{i}" for i in range(n)], np.datetime64("2024-01-01") + rng.integers(0, 700, 900)
    z["congress_col"], z["congress_day"], z["congress_who"] = rng.integers(0, n, 900), day, rng.integers(0, 40, 900)
    for i, d, w in zip(z["congress_col"], day, z["congress_who"]):
        b.add("congress", syms[i], str(d), f"m{w}")
    col, days, who = [], [], []
    for w in range(9):
        for d in np.datetime64("2024-01-01") + rng.integers(0, 700, 6):                    # some investors stop reporting for a long time
            for i in rng.permutation(n)[:10]:
                col.append(i), days.append(d), who.append(w)
                b.add("investors", syms[i], str(d), f"i{w}")
                b.reports[f"i{w}"].add(str(d))
    z["investors_col"], z["investors_day"], z["investors_who"] = np.array(col), np.array(days), np.array(who)
    b.covers("congress", "2024-01-01"), b.covers("investors", "2024-01-01")
    seen = 0
    for d in np.arange("2024-03-01", "2026-03-01", 11, "datetime64[D]"):
        v, fans = b.as_of(str(d)), P.fans(z, d, n)
        assert v.congress_buyers(syms).tolist() == P.people(z, "congress", d, n).tolist()
        got = v.famous_holders(syms)
        assert got.tolist() == fans.tolist() or np.isnan(got).all() and not fans.any()
        seen += fans.sum()
    assert seen > 500


def test_money_from_copying_by_hand():
    nan = np.nan
    sig, size = np.array([[5, 3, 3, nan], [nan, 4, nan, nan]]), np.array([[1., 1, 2, 1], [1, 1, 1, 1]])
    ret, fund = np.array([[.10, 0, -.20, .5], [0, .30, 0, 0]]), np.array([.02, .01])
    r, held = P.copy(sig, size, ret, fund, places=2)                                       # the tie goes to the more traded stock
    assert held.tolist() == [2, 1]
    assert abs(r[0] - (.5 * .10 - .5 * .20 - .001)) < 1e-12
    w = np.array([.55, 0, .40]) / .95
    assert abs(r[1] - (.5 * 1.30 + .5 * 1.01 - 1 - .001 * (w[0] + .5 + w[2] + .5))) < 1e-12
    r, held = P.copy(np.full((2, 4), nan), size, ret, fund)
    assert held.tolist() == [0, 0] and np.allclose(r, [.02 - .001, .01])                   # nobody bought: everything in the fund


def test_two_kinds_of_shares_count_once():
    a = P.once(np.array([7, 7, 3, -1, -1]), np.array([[1., 2, 1, 0, 1], [3, 2, 0, 1, 1]]))
    assert a.tolist() == [[0, 2, 1, 0, 1], [3, 0, 0, 1, 1]]


def world(knows, seed=0):
    """A made-up market where 3 or more people buy some stocks each month. If they know something, they buy what goes up next."""
    m = demo.small_market(n=150, years=6.2)
    rng, n, day = np.random.default_rng(seed), len(m.syms), m.days.astype("datetime64[D]")
    z = {f"{f}_{x}": [] for f in P.FACTS for x in ("col", "day", "who")}
    for t in range(253, len(day) - 70, 5):
        after = m.f[t + 64] / m.f[t + 1] - 1 + rng.normal(0, .15, n)
        best = np.argsort(-np.nan_to_num(after, nan=-9))[:12] if knows else rng.permutation(n)[:12]
        for f in ("bosses", "congress"):
            for who in range(3):
                z[f"{f}_col"] += best.tolist()
                z[f"{f}_day"] += [day[t]] * 12
                z[f"{f}_who"] += [who] * 12
        for who in range(3):
            z["investors_col"] += best.tolist(); z["investors_day"] += [day[t]] * 12; z["investors_who"] += [who] * 12
        z["reports_col"] += best.tolist(); z["reports_day"] += [day[t]] * 12; z["reports_who"] += [0] * 12
    z = {k: np.array(v, "datetime64[D]" if k.endswith("day") else "i8") for k, v in z.items()} | dict(number=np.arange(n))
    return m, z, (("first", "old", str(m.days[300]), str(m.days[900])), ("second", "old", str(m.days[900]), str(m.days[1450])))


def test_the_exam_finds_people_who_know_and_not_those_who_guess(monkeypatch):
    monkeypatch.setattr(P, "LATER", "1900-01-01")
    got = {}
    for knows in (True, False):
        m, z, eras = world(knows)
        got[knows] = P.exam(dict(old=m), dict(old=z), dict(old=W.places(m) <= 120), eras)
    for f in ("bosses", "congress", "investors"):
        a, b = got[True][f], got[False][f]
        assert a["t"] > P.BAR and a["copy_passes"] and a["all"][1] > P.BAR and all(v[0] > 0 for v in a["score"].values()), (f, a)
        assert b["t"] < P.BAR and not b["copy_passes"] and abs(b["all"][1]) < P.BAR, (f, b)
        assert set(a["money"]) == {"first", "second"} and all(len(v) == 4 for v in a["money"].values())
    fine, bad = {"a": dict(with_3_buyers=.1, others=.09)}, {"a": dict(with_3_buyers=.3, others=.09)}
    lists = {"long": got[True], "members": got[True]}
    assert P.judge(lists, fine)["bosses is a good clue"] and P.judge(lists, fine)["copy bosses, long"]
    assert not P.judge(lists, bad)["bosses is a good clue"] and not P.judge(lists, bad)["copy bosses, long"] and P.judge(lists, bad)["copy congress, long"]
    assert not P.judge({"long": got[False], "members": got[False]}, fine)["bosses is a good clue"]


def test_the_rule_is_strict():
    fund, base = dict(a=[100] * 4, b=[100] * 4), dict(a=[90] * 4, b=[105] * 4)
    good = dict(a=[110, 120, 99, 130], b=[110, 120, 130, 99])
    assert P.verdict(good, fund, base, 2.6) and not P.verdict(good, fund, base, 2.4)
    assert not P.verdict(dict(good, a=[110, 99, 99, 130]), fund, base, 3)                  # only 2 of 4 start days ahead
    assert not P.verdict(dict(good, b=[104, 104, 104, 104]), fund, base, 3)                # ahead of the fund, behind the random picker
    assert P.rank_score(np.arange(200.), np.arange(200.) ** 2) > .999 and np.isnan(P.rank_score(np.zeros(200), np.arange(200.)))
    assert abs(P.average([.1, .3] * 60)[0] - .2) < 1e-9 and lab.LATE == (0, 5, 10, 15)
