"""Old filings: splits found from the filings themselves, and symbols that changed hands."""
from engine import pastfacts as p


def shares(day, n):
    return ["EntityCommonStockSharesOutstanding", "", day, n, day]


def used(end, n, filed):
    return ["WeightedAverageNumberOfDilutedSharesOutstanding", end[:4] + "-01-01", end, n, filed]


ROWS = [shares("2019-05-01", 100), shares("2019-08-01", 100), shares("2020-05-01", 401), shares("2020-08-01", 400), used("2019-03-31", 102, "2019-05-01"), used("2019-06-30", 102, "2019-08-01"),
        used("2019-03-31", 408, "2020-05-01"), used("2019-06-30", 408, "2020-08-01")]


def test_a_split_is_found_and_dated():
    assert p.splits(ROWS, "2021-01-01") == [("2020-05-01", 4.0)]
    assert p.splits(ROWS, "2020-04-01") == []                                                        # not known yet
    assert p.splits([r for r in ROWS if r[4] != "2020-08-01" or r[0].startswith("Ent")], "2021-01-01") == []       # one odd number isn't a split


def test_two_splits_are_not_counted_twice():
    x = [shares(d, n) for d, n in (("2022-08-01", 100), ("2022-11-18", 200), ("2023-09-28", 400))] + [used("2021-06-30", 100, "2021-08-01"), used("2021-09-30", 100, "2021-11-01"), used("2022-06-30", 100, "2022-08-01"), used("2022-03-31", 100, "2022-05-01"),
         used("2021-06-30", 200, "2022-11-18"), used("2021-09-30", 200, "2022-11-18"), used("2021-06-30", 400, "2023-09-28"), used("2021-09-30", 400, "2023-09-28"), used("2022-06-30", 400, "2023-09-28"), used("2022-03-31", 400, "2023-09-28")]
    assert p.splits(x, "2024-01-01") == [("2022-11-18", 2.0), ("2023-09-28", 2.0)]


def test_an_old_number_only_counts_before_the_new_one():
    new, old = dict(facts=[["a", "", "", 1, "2020-05-01"]], filings=[["10-Q", "", "2020-05-01"]]), dict(facts=[["a", "", "", 2, "2020-02-01"], ["a", "", "", 3, "2020-08-01"]], filings=[["10-K", "", "2020-02-01"], ["10-Q", "", "2020-08-01"]])
    x = p.chain([new, old])
    assert [r[3] for r in x["facts"]] == [1, 2] and [r[2] for r in x["filings"]] == ["2020-02-01", "2020-05-01"]


def test_units_follow_the_prices():
    x = p.in_todays_units(ROWS + [["EarningsPerShareDiluted", "2019-01-01", "2019-03-31", 8.0, "2019-05-01"], ["Revenues", "2019-01-01", "2019-03-31", 9.0, "2019-05-01"]], [("2020-05-01", 4.0)])
    assert [r["value"] for r in x] == [400, 400, 401, 400, 408, 408, 408, 408, 2.0, 9.0]


def test_a_symbol_that_changed_hands_is_left_out():
    line = [["10-Q", "", f"{y}-{m}-05"] for y in range(2018, 2021) for m in ("02", "05", "08", "11")]
    assert p.covers(line, "2018-03-01", "2020-11-01") and not p.covers(line, "2012-01-01", "2016-01-01") and not p.covers([], "2018-01-01", "2020-01-01")
