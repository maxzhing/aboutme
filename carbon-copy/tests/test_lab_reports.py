"""Round 14: the reader of the fund reports. Made-up tables in the shapes that the real reports had over 30 years."""
from engine import lab_reports as R

OLD = """
                       FINANCIAL STATEMENTS
                       December 31, 1995
<TABLE>
500 PORTFOLIO                                  Shares            (000)+
- -----------------------------------------------------------------------
COMMON STOCKS
- -----------------------------------------------------------------------
<S>                                         <C>              <C>
 First Example Co.                          2,000,000        $  100,000
*Second Example Corp.                       1,000,000            25,000
 The Third Example Co. Class A                500,000             5,000
- -----------------------------------------------------------------------
TOTAL COMMON STOCKS
   (Cost $90,000)                                               130,000
- -----------------------------------------------------------------------
"""
TABS = ("COMMON STOCKS (99.5%)\n Health Care (60.0%)\t\n First Example, Inc.\t\n 619,320\t\n 30,966\t\n * Second Example Inc.\t\n 1,000,000\t\n 9,034\t\n 40,000\t\n"
        " Technology (39.5%)\t\n Third Example Corp.\t\n 2,000,000\t\n 20,000\t\n 20,000\t\n Total Common Stocks\t\n (Cost $50,000)\t\n 60,000\t\n")
LOOSE = """
C OM M ON   S T OC K S   ( 9 9 . 8 % )
  Basic M aterials (1.0%)
    F irst Example Co.                         1,000,000          4 5 , 0 0 0
    Second Example Inc. 2,000,000    20,000
  Total C om m on Stoc k s
    (C ost  $ 1 0 , 0 0 0 )                               6 5 , 0 0 0
"""


def one(text):
    t = R.tables(text)
    assert len(t) == 1
    assert t[0]["sum"] == t[0]["printed"]          # the values add up to the total that the report prints
    return {name: value * 1000 / shares for name, shares, value in t[0]["rows"]}


def test_a_table_of_the_nineties():
    assert one(OLD) == {"First Example Co.": 50, "Second Example Corp.": 25, "The Third Example Co. Class A": 10}


def test_a_table_with_tabs_headings_and_sums_in_between():
    got = one(TABS)
    assert list(got) == ["First Example, Inc.", "Second Example Inc.", "Third Example Corp."]
    assert got["First Example, Inc."] == 50 and got["Third Example Corp."] == 10


def test_a_table_with_spaces_inside_the_words():
    assert list(one(LOOSE).values()) == [45, 10]


def test_a_missing_stock_shows_up_in_the_sum():
    t = R.tables(OLD.replace(" First Example Co.                          2,000,000        $  100,000\n", ""))[0]
    assert t["sum"] == 30000 != t["printed"]


def test_a_stock_that_is_worth_nothing_is_read_too():
    assert one(OLD.replace("            25,000\n", "                --\n").replace("130,000", "105,000"))["Second Example Corp."] == 0


def test_the_heading_of_the_cost_can_stand_on_the_next_line_with_marks():
    assert len(one(OLD.replace("TOTAL COMMON STOCKS\n   (Cost", "TOTAL COMMON STOCKS\n<S>  <C>\n   (Cost"))) == 3


def test_one_way_to_write_a_name():
    assert R.key("The Coca-Cola Co.") == R.key("Coca-Cola Co.") == R.key("COCA-COLA COMPANY")
    assert R.key("Viacom Inc. Class A") != R.key("Viacom Inc. Class B")
    assert R.key("Royal Dutch Petroleum Co. ADR") != R.key("Royal Dutch Petroleum Co.")
    assert R.key("Moody’s Corp.") == R.key("Moody's Corporation")


def test_the_day_of_a_report():
    assert [R.quarter(d) for d in ("1996-02-26", "2005-05-26", "2005-08-29", "2005-11-28", "2006-03-31")] == ["1995-12-31", "2005-03-31", "2005-06-30", "2005-09-30", "2005-12-31"]


def test_no_heading_stays_in_a_name():
    assert R.clean("Technology (15.1%) * Example Corp. (1)") == "Example Corp."
    assert R.clean("500 INDEX FUND STATEMENT OF NET ASSETS December 31, 2001 Example & Co.") == "Example & Co."
