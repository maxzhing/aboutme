"""All three versions next to each other: the numbers that the app shows are the ones that were measured."""
import json

import numpy as np
import pytest

from engine import config, lab_three as T

SHOWN = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["three"]
COL = {k: i + 1 for i, k in enumerate(T.NAMES)}


def test_a_line_cut_into_years():
    got = T.yearly([("2024-03-01", 1.1), ("2024-12-31", 1.2), ("2025-06-30", .9), ("2026-02-02", 1.8)])
    assert got == pytest.approx({2024: 1.2, 2025: .75, 2026: 2.0})                                              # it starts with $1, and every year starts where the last one ended
    assert T.length(2010) == pytest.approx(16.7, abs=.1) and T.length(2017) == pytest.approx(9.7, abs=.1) and T.length(2023) == pytest.approx(3.9, abs=.05)


def test_the_page_shows_every_year_and_the_sums_fit():
    rows, fund = SHOWN["rows"], COL["fund"]
    assert [r[0] for r in rows] == list(T.YEARS) and SHOWN["of"] == len(rows) and SHOWN["fee"] == T.FEE and SHOWN["start"] == T.START
    for k in T.NAMES:
        years = [(r[0], r[COL[k]]) for r in rows]
        low = min(years, key=lambda x: x[1])
        assert SHOWN["worst"][k] == [low[1], low[0]]
        assert k == "fund" or SHOWN["ahead"][k] == sum(r[COL[k]] > r[fund] for r in rows)
        for first, said in zip(T.PERIODS.values(), SHOWN["a_year"][k]):
            if k != "random":                                                                                   # the typical picker of the whole time isn't the same one every year
                assert said == pytest.approx(np.prod([1 + v for y, v in years if y >= first]) ** (1 / T.length(first)) - 1, abs=.0015)


def test_the_fairer_test_next_to_it_is_what_the_table_gives():
    """From the table in this repository, so the page can't say anything else"""
    got = T.fair()
    assert SHOWN["fair"] == {k: round(v, 3) if isinstance(v, float) else v for k, v in got["since 2010"].items() if k in ("short", "fund", "ahead", "of")}
    said = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["how_good"]["fair"]
    assert (said["short"], said["fund"], said["short_ahead"], said["of"]) == (round(got["all"]["short"], 3), round(got["all"]["fund"], 3), got["all"]["ahead"], got["all"]["of"])


@pytest.mark.skipif(not (config.data_dir("lab") / "guess.json").exists(), reason="needs the files of the lab")
def test_the_offers_come_out_the_same_again():
    fund = {r[0]: 1 + r[COL["fund"]] for r in SHOWN["rows"]}
    for name, fee in (("offers", 0), ("offers_fee", T.FEE)):
        got, took, of = T.offers(fund, T.START, fee)
        assert [round(got[r[0]] - 1, 3) for r in SHOWN["rows"]] == pytest.approx([r[COL[name]] for r in SHOWN["rows"]], abs=.0011) and [took, of] == SHOWN["fits"]


@pytest.mark.skipif(not (config.data_dir("lab") / "guess.json").exists(), reason="needs the files of the lab")
def test_the_page_says_how_many_old_offers_lost_money():
    offers = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))["offers"]
    good, of, worst = T.made()
    assert offers["made"] == [good, of] and offers["both"][0] == of and good < of and worst == pytest.approx(-.467, abs=.001)


def test_short_terms_number_never_stands_alone():
    """Its lead went away in a fairer test. So whoever reads the one number reads the other one too"""
    view = (config.ROOT / "app/view.js").read_text(encoding="utf-8")
    part = view[view.index("  function tests() {"):view.index("/* how often the two big ones were right for real")]
    assert "Past-data tests, not real results" in part and "tried_before" in part and part.index("Past-data tests") < part.index("y[k].map")
    for words in ("Short term isn't proven.", "x.fair.short", "x.fair.fund", "x.fair.ahead", "But they have limits.", "Nobody knows which one wins from now on."):
        assert words in part and words not in part[part.index("Every single year"):]                            # it stands there without opening anything
