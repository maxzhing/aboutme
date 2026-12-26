"""Company numbers, on a made-up company whose answers can be checked by hand."""
import numpy as np
import pytest

from engine import fundamentals
from engine.fundamentals import Company, quarters, real_split, ttm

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


@pytest.mark.parametrize("cover, average, want", [
    ((100, 90), (100, 92), -.10),                # an ordinary year: the count on the cover is used
    ((100_000, 90), (100, 92), -.08),            # last year's count was typed 1,000 times too big
    ((200, 90), (92, 90), -2 / 92),              # two old shares became one, and only the new average counts say so
    (None, (200, 75), None),                     # it only counts one of its two kinds of shares now. Nobody buys back 60%
    ((100, 75), None, -.25),                     # a very big buyback, but possible
    ((100, 160), (100, 130), .60),               # it paid for another company with new shares
    ((100, 210), None, None)])                   # more than twice as many: a merger, or it has just gone public
def test_a_company_cannot_buy_back_most_of_itself(cover, average, want):
    day, old, x = ENDS[3], "2024-12-31", []
    if cover:
        x += [(COVER, "", old, cover[0], "2025-02-15"), (COVER, "", day, cover[1], "2026-02-15")]
    if average:
        x += [(AVERAGE, "2024-10-01", old, average[0], "2026-02-15"), (AVERAGE, "2025-10-01", day, average[1], "2026-02-15")]
    f = Company(rows(x)).features("2026-03-01")
    now, grown = f["shares"], f["shares"] / f["shares_year_ago"] - 1
    assert now == (cover or average)[1] and (np.isnan(grown) if want is None else grown == pytest.approx(want))


def test_a_spin_off_is_not_a_split():
    """Real ones of 2025 and 2026, as the price service lists them."""
    assert [x for x in (1.323, 1.327, 1.061, 2.39, 1.276, 1.155, 1.361, 1.226, 1.26, 1.437) if real_split(x)] == []
    assert all(real_split(x) for x in (2, 3, 4, 10, 1.5, 1.25, 1.2, 1.1, 1.05, 8 / 7, 4 / 3, 1.0073, 1.03, .5, 1 / 3, .1, 1 / 15, 1 / 7.5, .001))


def test_a_spin_off_moves_the_price_but_not_the_share_count(cfg, home):
    from engine import load
    from engine.store import Store
    s = Store()
    s.put("companies", [dict(sym="SPUN", cik=1), dict(sym="REAL", cik=2)])
    s.put("facts", [dict(cik=c, concept=COVER, start="", end=e, value=v, filed=f, form="10-K") for c in (1, 2) for e, v, f in (("2024-12-31", 100, "2025-02-15"), (ENDS[3], 97 * c, "2026-02-15"))])
    s.put("facts", [dict(cik=c, concept="Assets", start="", end=ENDS[3], value=9, filed="2026-02-15", form="10-K") for c in (1, 2)])
    s.put("actions", [dict(sym="SPUN", day=d, kind="split", value=1.276, src="x") for d in ("2025-06-02", "2026-03-02")] + [dict(sym="REAL", day=d, kind="split", value=2.0, src="x") for d in ("2025-06-02", "2026-03-02")])
    m = type("M", (), dict(cik={"SPUN": 1, "REAL": 2}, syms=["SPUN", "REAL"]))()
    b = load.book(s, m, cfg).as_of("2026-03-05")
    assert b.share_growth(m.syms).tolist() == pytest.approx([-.03, -.03]) and b.shares_now(m.syms).tolist() == [97, 388]


def years(profits, equity=1000):
    """A company that files one quarter after the other: the profit, the profit per share on 100 shares, and what its owners have in it"""
    from datetime import date, timedelta
    out = []
    for i, x in enumerate(profits):
        y, q = 2022 + i // 4, i % 4
        start, end = date(y, 3 * q + 1, 1), (date(y + (q == 3), (3 * q + 4 - 1) % 12 + 1, 1) - timedelta(1))
        filed = str(end + timedelta(40))
        out += [dict(concept=t, start=s, end=str(end), value=v, filed=filed, form="10-Q") for t, s, v in (("NetIncomeLoss", str(start), x), ("EarningsPerShareDiluted", str(start), x / 100), ("StockholdersEquity", "", equity), ("Assets", "", 2 * equity))]
    return Company(out)


def test_a_profit_that_came_from_one_sale_is_no_profit_of_a_year():
    """CoreCivic, September 2026: $1,344 million in one quarter, about $37 million in a usual one. The analysts wanted it for a return of 63%"""
    usual, last = [30, 33, 31, 35, 34, 36, 33, 37, 38, 37], lambda c, n=0: c.features(c.filed[-1 - n])
    f = last(years([*usual, 1344]))
    assert np.isnan(f["earnings_ttm"]) and np.isnan(f["return_on_equity"]) and np.isnan(f["eps_surprise"])
    c = years([*usual, 1344, 36, 39, 38, 40])                                             # a year later the gain is gone from the last 4 quarters
    assert np.isnan(last(c, 1)["earnings_ttm"]) and last(c)["earnings_ttm"] == 36 + 39 + 38 + 40 and last(c)["return_on_equity"] == .153
    assert np.isfinite(last(c, 2)["eps_surprise"]) and np.isnan(last(c)["eps_surprise"])        # the quarter with the gain is what the newest one is compared with
    for fine in ([10, 12, 14, 17, 20, 24, 29, 35, 42, 50, 60], [5, 5, 5, 90, 6, 6, 6, 99, 7, 7, 8, 110], [30, 33, 31, -500, 34, 36, 33, 37, 38, 37, 700], [30, 33, 90]):       # it grows fast, earns its money at Christmas, had a bad year, or is too young to know
        c = years(fine)
        assert not any(fundamentals.one_time(k, e) for k in [c.known(c.filed[-1])["income"]] for e in k), fine
    assert last(years([*usual, 100]))["earnings_ttm"] == 37 + 38 + 37 + 100
    assert last(years([*usual, -1344]))["earnings_ttm"] == 37 + 38 + 37 - 1344                 # a loss always counts
