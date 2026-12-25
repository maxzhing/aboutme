"""Round 15: riding winners with the failed companies included. The arithmetic by hand, and a look at the table itself. No test here looks at how well the rule did."""
import pytest

from engine import lab_fair as F
from engine.lab_dumped import later

DAYS = ["2003-12-31", "2004-12-31", "2005-12-31"]
INDEX = {"2003-12-31": 100., "2004-12-31": 110., "2005-12-31": 99.}
YEAR = F.span(DAYS[0], DAYS[1])


def row(i, year, weight=.01, price=50., next=1., **kw):
    return dict(id=i, name=f"Company {i}", weight=weight, price=price, year=year, next=next, how="", known=True, second=False) | kw


def test_it_picks_the_biggest_of_the_strongest_tenth():
    rows = [row(i, 1 + i / 100, weight=.001 * (i % 7 + 1)) for i in range(100)]          # the strongest tenth are 90 to 99
    assert [r["id"] for r in F.pick(rows, 3)] == [90, 97, 96]                           # 90 % 7 = 6, 97 % 7 = 6, 96 % 7 = 5
    assert {r["id"] for r in F.pick(rows, 999)} == set(range(90, 100))


def test_cheap_new_and_second_shares_are_never_picked():
    rows = [row(i, 1 + i / 100) for i in range(100)]
    rows += [row(200, 9., price=5.49), row(201, None), row(202, 9., second=True)]
    assert {r["id"] for r in F.pick(rows, 999)} == set(range(90, 100))
    assert {200, 201, 202} & {r["id"] for r in F.everyone(rows, 0)} == {201}


def test_the_account_by_hand():
    a, b, c = row(1, 2., next=1.5), row(2, 2., next=.5), row(3, 2., next=2.)
    line = F.account({DAYS[0]: [a, b], DAYS[1]: [c | dict(id=1), c]}, DAYS, INDEX, less=.01)
    kept = (1 - .01) ** YEAR
    first = .999 * (.5 * 1.5 + .5 * .5) * kept                                 # $1 is put to work, that costs 0.10%
    assert line[DAYS[1]][0] == pytest.approx(first)
    own = {1: .999 * .75 * kept, 2: .999 * .25 * kept}
    moved = abs(first / 2 - own[1]) + own[2] + first / 2                        # company 1 is trimmed, company 2 sold, company 3 bought
    assert line[DAYS[2]][0] == pytest.approx((first - .001 * moved) * 2 * (1 - .01) ** F.span(DAYS[1], DAYS[2]))
    assert [v[1] for v in line.values()] == [pytest.approx(x) for x in (1, 1.1, .99)]


def test_with_the_brake_on_the_money_waits_in_the_fund():
    table = {d: [row(i, 1 + i / 100, next=3.) for i in range(100)] for d in DAYS[:2]}
    chosen = F.choices(table, DAYS, {DAYS[0]: False, DAYS[1]: True}, 5)
    assert [len(x) for x in chosen.values()] == [5, 0]
    line = F.account(chosen, DAYS, INDEX, less=0.)
    assert line[DAYS[2]][0] == pytest.approx(.999 * 3 * (1 - .002) * .9)       # everything is sold, and the fund is bought


def test_an_ending_nobody_looked_up_counts_like_the_fund_and_so_do_the_best_picks_when_they_are_taken_out():
    line = F.account({DAYS[0]: [row(1, 2., next=None)], DAYS[1]: []}, DAYS, INDEX, less=.01)
    assert line[DAYS[1]][0] == pytest.approx(.999 * 1.1)
    chosen = {DAYS[0]: [row(i, 2., next=1 + i / 100) for i in range(100)], DAYS[1]: []}
    assert F.best(chosen, DAYS, INDEX) == {(DAYS[0], 99), (DAYS[0], 98)}
    out = F.account(chosen, DAYS, INDEX, 0., F.best(chosen, DAYS, INDEX))
    assert out[DAYS[1]][0] == pytest.approx(.999 * (sum(1 + i / 100 for i in range(98)) + 2 * 1.1) / 100)


def test_the_pass_rule_needs_all_three_parts():
    days = [f"{y}-12-31" for y in range(1994, 2027)]
    index = {d: 1.05 ** i for i, d in enumerate(days)}
    good = {d: [row(j, 2., next=1.05 + .04 + .01 * (i % 3) + .001 * j) for j in range(50)] for i, d in enumerate(days[:-1])}
    v = F.verdict(good, days, index, 0.)
    assert v["passed"] and v["years"] == 32 and v["ahead"] == 1 and v["t"] > 3
    lucky = {d: [row(j, 2., next=1.045 if j else 1.6 + .01 * i) for j in range(50)] for i, d in enumerate(days[:-1])}          # one great pick a year makes all of the lead
    v = F.verdict(lucky, days, index, 0.)
    assert v["parts"]["always"] and v["parts"]["account"] and not v["parts"]["not_a_few"] and not v["passed"]
    early = {d: x if d < "2015" else [r | dict(next=1.0) for r in x] for d, x in good.items()}
    assert not F.verdict(early, days, index, 0.)["parts"]["always"]


def test_the_table_is_complete_and_fits_together():
    table, (days, index, stop) = F.load(), F.levels()
    assert days == sorted(days) and len(days) == 109 and list(table) == days[:-1]
    first, wrong, lines = {}, 0, 0
    for i, d in enumerate(days[:-1]):
        rows = table[d]
        assert 498 <= len(rows) <= 515 and len({r["id"] for r in rows}) == len(rows)
        assert .95 < sum(r["weight"] for r in rows) < 1.005
        assert all(r["price"] > 0 and (r["next"] is None or 0 <= r["next"] < 10) for r in rows)          # the most was Celera, from $16 to $149 in half a year
        assert all(r["next"] is not None for r in F.pick(rows, 999))            # what happened to every pick is known
        assert 40 <= len(F.pick(rows, 999)) <= 52 and len(F.pick(rows, 5)) == 5
        grew = sum(r["weight"] * (r["next"] or index[days[i + 1]] / index[d]) for r in rows) / sum(r["weight"] for r in rows)
        assert abs(grew - index[days[i + 1]] / index[d]) < .015                 # all together they are the S&P 500
        for r in rows:                                                          # the growth of the year before is the same as the steps in between, put together
            path = [first.get((e, r["id"])) for e in days[:i] if e >= later(d, -1)]
            if r["year"] and later(d, -1) in days and None not in path:
                lines, x = lines + 1, 1.
                for g in path:
                    x *= g
                wrong += abs(x / r["year"] - 1) > .01
        first.update({(d, r["id"]): r["next"] for r in rows})
    assert lines > 45_000 and wrong <= 10                                     # they differ a little for MeadWestvaco (cash) and for Alphabet and Under Armour (two kinds of shares)
