"""The short-term rule on the table with the failed companies (engine/lab_short.py): picks worked out by hand, and an industry for everyone."""
import numpy as np

from engine import config, lab_fair, lab_short


def row(i, weight, year, price=50., second=False):
    return dict(id=i, name=str(i), weight=weight, price=price, year=year, next=1.1, how="", known=True, second=second)


KINDS = {i: [("1994-01-01", k)] for i, k in enumerate("AAA BBB CCC DDD EE".replace(" ", ""), 1)}


def test_the_picks_worked_out_by_hand():
    # industry A: 4 + 2 + 2 now, 2 + 1 + 2 a year ago, so it grew to 1.6 times. B: 1.2. C: 1.5. D: 1.0. E is hotter, but there are only 2 companies in it
    rows = [row(1, 4, 2.), row(2, 2, 2.), row(3, 2, 1.), row(4, 9, 1.2), row(5, 1.2, 1.2), row(6, 1.2, 1.2), row(7, 3, 1.5), row(8, 5, 1.5), row(9, 1, 1.5),
            row(10, 20, 1.), row(11, 1, 1.), row(12, 1, 1.), row(13, 6, 5.), row(14, 1, 9.)]
    got = [r["id"] for r in lab_short.pick(rows, "2020-12-31", KINDS)]
    assert got[:3] == [1, 8, 4]                                     # the biggest of A, C and B, in the order of their heat
    assert got[3:] == [13, 14]                                      # the strongest tenth of 14 are the two best ones, the bigger one first
    # the same company isn't bought twice, and the next one steps in only if it is in the strongest tenth too
    assert [r["id"] for r in lab_short.pick([r | dict(year=9.) if r["id"] == 1 else r for r in rows], "2020-12-31", KINDS)] == [1, 8, 4, 14]
    # too cheap, no price a year before, a second kind of shares: none of them can be bought or make an industry hot
    for odd in (dict(price=5.), dict(year=None), dict(second=True)):
        assert 1 not in [r["id"] for r in lab_short.pick([r | odd if r["id"] == 1 else r for r in rows], "2020-12-31", KINDS)]


def test_an_industry_changes_on_its_day():
    kinds = lab_short.industries()
    enron = next(i for i, steps in kinds.items() if len(steps) == 2 and steps[1] == ("1997-01-01", "Power Producers & Renewables"))
    assert [lab_short.of(kinds, enron, d) for d in ("1996-12-31", "1997-06-30")] == ["Oil, Gas & Fuels", "Power Producers & Renewables"]


def test_every_company_has_an_industry_on_every_day():
    table, (days, _, stop), kinds, other = lab_fair.load(), lab_fair.levels(), lab_short.industries(), lab_short.industries(True)
    assert all(lab_short.of(kinds, r["id"], d) and lab_short.of(other, r["id"], d) for d, rows in table.items() for r in rows)
    assert kinds != other and set(kinds) == set(other) == {r["id"] for rows in table.values() for r in rows}
    chosen = lab_short.choices(table, days, stop, kinds)
    assert all(len(x) in (0, 4, 5) and (len(x) == 0) == stop[d] for d, x in chosen.items()) and sum(map(len, chosen.values())) > 440


def test_the_rule_is_the_live_one():
    s = config.load()["short"]
    assert (lab_short.HOT, lab_short.STRONG) == (s["industries"], s["winners"]) and lab_short.FEWEST == config.load()["rider"]["min_industry"]
    assert np.isclose(1 - lab_fair.TENTH, config.load()["rider"]["strongest"]) and lab_fair.LEAST == config.load()["universe"]["min_price"]
