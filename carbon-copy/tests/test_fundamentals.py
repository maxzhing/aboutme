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


def test_share_counts_follow_a_split():
    c = Company(rows([("CommonStockSharesOutstanding", "", ENDS[3], 50, "2026-02-15")]), splits=[("2026-03-10", 2.0)])
    assert c.features("2026-03-09")["shares"] == pytest.approx(50) and c.features("2026-03-10")["shares"] == pytest.approx(100)
