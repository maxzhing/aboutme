"""Company numbers, on a made-up company whose answers can be checked by hand."""
import numpy as np
import pytest

from engine.fundamentals import Company, quarters, ttm

ENDS = ["2025-03-31", "2025-06-30", "2025-09-30", "2025-12-31"]


def rows(extra=()):
    """Sales of 100, 110, 120 and a year of 460, so the fourth quarter is 130. Assets are 1,000."""
    r = lambda tag, start, end, v, filed: dict(concept=tag, start=start, end=end, value=v, filed=filed, form="10-Q")
    out = [r("Revenues", "2025-01-01", ENDS[0], 100, "2025-05-01"), r("Revenues", "2025-04-01", ENDS[1], 110, "2025-08-01"), r("Revenues", "2025-07-01", ENDS[2], 120, "2025-11-01"), r("Revenues", "2025-01-01", ENDS[3], 460, "2026-02-15"),
           r("NetCashProvidedByUsedInOperatingActivities", "2025-01-01", ENDS[0], 10, "2025-05-01"), r("NetCashProvidedByUsedInOperatingActivities", "2025-01-01", ENDS[1], 25, "2025-08-01"),
           r("NetCashProvidedByUsedInOperatingActivities", "2025-01-01", ENDS[2], 45, "2025-11-01"), r("NetCashProvidedByUsedInOperatingActivities", "2025-01-01", ENDS[3], 70, "2026-02-15"),
           r("Assets", "", ENDS[3], 1000, "2026-02-15")]
    return out + [r(*x) for x in extra]


def test_the_fourth_quarter_is_the_year_less_three_quarters():
    from datetime import date
    o = lambda s: date.fromisoformat(s).toordinal()
    k = Company(rows()).known("2026-03-01")
    assert k["revenue"][o(ENDS[3])] == 130 and ttm(k["revenue"])[0] == 460
    assert [k["cfo"][o(e)] for e in ENDS] == [10, 15, 20, 25]                      # cash flow is filed as a running total
    assert quarters({}) == {}


def test_nothing_counts_before_it_was_filed():
    c = Company(rows())
    assert np.isnan(c.features("2026-02-14")["sales_ttm"]) and c.features("2026-02-15")["sales_ttm"] == 460


def test_a_correction_counts_only_from_its_own_day():
    c = Company(rows([("Revenues", "2025-07-01", ENDS[2], 90, "2026-03-20")]))
    assert ttm(c.known("2026-03-19")["revenue"])[0] == 460
    from datetime import date
    assert c.known("2026-03-20")["revenue"][date.fromisoformat(ENDS[2]).toordinal()] == 90


def test_a_share_count_of_zero_is_a_mistake():
    w = lambda end, v: ("WeightedAverageNumberOfDilutedSharesOutstanding", end[:4] + "-10-01", end, v, "2026-02-15")
    f = Company(rows([w("2024-12-31", 40), w(ENDS[3], 0), ("CommonStockSharesOutstanding", "", ENDS[3], 0, "2026-02-15")])).features("2026-03-01")
    assert np.isnan(f["shares"]) and np.isnan(f["shares_year_ago"])               # and the count from a year ago is too old to use


COVER, AVERAGE = "EntityCommonStockSharesOutstanding", "WeightedAverageNumberOfDilutedSharesOutstanding"


@pytest.mark.parametrize("cover, average, profit, eps, want", [
    (50, 51, 100, 2.0, 50),                      # all three agree, so the cover count is used
    (50_000, 51, 100, 2.0, 51),                  # typed 1,000 times too big
    (5, None, 100, 2.0, None),                   # only one kind of share is listed, and the other number disagrees
    (50, 5_000, 100, 2.0, 50),                   # the average is the wrong one
    (50, None, None, None, 50)])                 # nothing to compare with
def test_a_share_count_needs_a_second_opinion(cover, average, profit, eps, want):
    q = ("2025-10-01", ENDS[3])
    x = [(COVER, "", ENDS[3], cover, "2026-02-15")]
    x += [(AVERAGE, *q, average, "2026-02-15")] if average else []
    x += [("NetIncomeLoss", *q, profit, "2026-02-15"), ("EarningsPerShareDiluted", *q, eps, "2026-02-15")] if profit else []
    got = Company(rows(x)).features("2026-03-01")["shares"]
    assert np.isnan(got) if want is None else got == want


def test_sales_under_different_names_and_with_a_typing_mistake():
    other = [("SalesRevenueNet", "2024-01-01", "2024-12-31", 400, "2025-02-15"), ("SalesRevenueNet", "2024-01-01", "2024-09-30", 290, "2025-02-15"), ("SalesRevenueNet", "2025-01-01", ENDS[3], 46, "2026-02-20")]
    k = Company(rows(other)).known("2026-03-01")["revenue"]
    from datetime import date
    assert k[date(2024, 12, 31).toordinal()] == 110 and ttm(k)[0] == 460
    assert ttm(Company(rows([("Revenues", "2025-01-01", ENDS[3], 100, "2026-03-20")])).known("2026-04-01")["revenue"])[0] == 460


def test_a_bank_sells_interest_and_fees():
    q = ("2025-10-01", ENDS[3])
    k = Company(rows([("InterestIncomeExpenseNet", *q, 300, "2026-02-15"), ("NoninterestIncome", *q, 100, "2026-02-15")])).known("2026-03-01")
    assert k["revenue"][max(k["revenue"])] == 400


def test_average_share_counts_are_never_subtracted():
    w = lambda start, end, v, filed: ("WeightedAverageNumberOfDilutedSharesOutstanding", start, end, v, filed)
    c = Company(rows([w("2025-01-01", ENDS[0], 40, "2025-05-01"), w("2025-04-01", ENDS[1], 42, "2025-08-01"), w("2025-01-01", ENDS[1], 41, "2025-08-01"), w("2025-07-01", ENDS[2], 43, "2025-11-01"), w("2025-01-01", ENDS[3], 42, "2026-02-15")]))
    assert sorted(c.known("2026-03-01")["shares_used"].values()) == [40, 42, 42, 43]


def test_share_counts_follow_a_split():
    c = Company(rows([("CommonStockSharesOutstanding", "", ENDS[3], 50, "2026-02-15")]), splits=[("2026-03-10", 2.0)])
    assert c.features("2026-03-09")["shares"] == pytest.approx(50) and c.features("2026-03-10")["shares"] == pytest.approx(100)
