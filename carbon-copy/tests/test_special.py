"""Special offers: papers written by hand, no real company and no network."""
import json
import re
import tomllib
from datetime import date, datetime, timedelta

import numpy as np
import pytest

from engine import appdata, cal, cli, config, lab_guess, lab_offers, lab_swaps, special
from engine.sources import Down, SourceError
from engine.sources.sec import SECOffers
from engine.store import Store
from tests.test_sources import make

NOW = datetime(2026, 9, 15, 6, 20, tzinfo=cal.ET)
COVER = """<html><style>p{}</style><p>Schedule TO</p><p>Big Tools Inc. (Name of Subject Company)</p><p>Common Stock, par value $0.01 (Title of Class of Securities)</p>
<p>""" + "The exchange offer is described in the prospectus, and the registration statement on Form S-4 of Little Tools Holdings, Inc. The banks are Example Bank. " * 12 + """Big Tools trades under the symbol "BIG".</p></html>"""
BOOK = """<p>Big Tools is offering to exchange its shares of Little Tools common stock. For each $1.00 of Big Tools common stock accepted, you will receive approximately $1.08 of Little Tools common stock,
subject to an upper limit of 4.5000 shares of Little Tools common stock for each share of Big Tools common stock. The exchange offer will expire at 12:00 midnight, New York City time, at the end of the day on October 9, 2026,
unless it is extended. Shares delivered by a notice of guaranteed delivery must arrive before 5:00 p.m., New York City time, on October 13, 2026. If you own fewer than 100 shares and tender all of them, they will not be subject to proration.
Big Tools trades under the symbol "BIG", and Little Tools under the symbol "LTL".</p>"""
MONEY = """<p>Snack Co. (Name of Subject Company) Common Stock (Title of Class of Securities)</p>
<p>Snack Co. offers to purchase for cash up to $15 million of shares of its common stock at a price not greater than $11.50 nor less than $10.00 per share. THE OFFER, PRORATION PERIOD AND WITHDRAWAL RIGHTS WILL EXPIRE AT 5:00 P.M.,
NEW YORK CITY TIME, ON OCTOBER 14, 2026, UNLESS THE OFFER IS EXTENDED. We suggest that you exercise your options before the expiration, no later than 5:00 p.m., New York City time, on October 7, 2026.
After the expiration of the offer as extended you may withdraw shares at any time after 12:00 midnight, New York City time, on November 10, 2026. First, we will purchase all odd lots of fewer than 100 shares. The stock trades under the symbol "SNCK".</p>"""


class SEC:
    """Stands in for the SEC: the papers of each day, what is in them, and what a company hands in later."""
    def __init__(self, down_from=None, odd=(), slow=0):
        self.lists = {"2026-09-14": [("S-4", "Little Tools Holdings, Inc.", 2, "book"), ("424B3", "Example Bank Corp", 3, "bank"), ("SC TO-I", "BIG TOOLS INC", 1, "swap"), ("SC TO-I", "Nobody Trades This Fund", 8, "fund")],
                      "2026-09-16": [("SC TO-I", "SNACK CO /DE/", 4, "money")]}
        self.docs = dict(swap=[("SC TO-I", COVER)], money=[("SC TO-I", MONEY)], fund=[("SC TO-I", MONEY)])
        self.pages = dict(book=BOOK, bank="<p>Notes of a bank</p>")
        self.after = {1: [], 4: []}
        self.down_from, self.odd, self.asked, self.time, self.slow = down_from, odd, [], 0.0, slow

    def clock(self):
        self.time += self.slow
        return self.time

    def ready(self):
        return None

    def days(self, after, until):
        return sorted(d for d in self.lists if str(after) < d <= str(until))

    def papers(self, day, forms):
        if self.down_from and day >= self.down_from:
            raise Down("SEC EDGAR didn't answer")
        return [r for r in self.lists[day] if r[0] in forms]

    def documents(self, cik, paper):
        self.asked.append(paper)
        if paper in self.odd:
            raise SourceError("HTTP 404")
        return self.docs[paper]

    def later(self, cik, after, until, forms):
        if "425" in forms:
            return sorted((d, "425", n, n) for d, n, page in self.after[cik] if str(after) <= d <= str(until))
        return [(d, f, n, n) for d, rows in self.lists.items() for f, _, c, n in rows if c == cik and str(after) <= d <= str(until)]

    def get(self, page, raw=False):
        if not self.pages[page]:
            raise SourceError("HTTP 503")
        return self.pages[page].encode()

    def say(self, cik, day, text):
        n = f"{day}-{len(self.after[cik])}"
        self.after[cik].append((day, n, text))
        self.docs[n] = [("425", f"<p>{text}</p>")]


PRICES = (("BIG", 80.0), ("LTL", 20.0), ("SNCK", 9.9))


@pytest.fixture
def store(home):
    s = Store()
    s.put("companies", [dict(sym="BIG", cik=1, name="Big Tools Inc. Common Stock"), dict(sym="LTL", cik=2, name="Little Tools Holdings, Inc. Class A Common Stock"), dict(sym="SNCK", cik=4, name="Snack Co."), dict(sym="GONE", cik=8, name="Gone")])
    s.put("prices", [dict(sym=k, day=str(d), c=v, src="massive") for k, v in PRICES for d in cal.range_days(date(2026, 9, 1), date(2026, 9, 14))] + [dict(sym="GONE", day="2026-01-05", c=9.0, src="massive")])
    return s


def go(store, cfg, q, day, said=None):
    """The morning of one day: the look, and what the app then shows."""
    now = datetime(*map(int, day.split("-")), 6, 20, tzinfo=cal.ET)
    store.put("prices", [dict(sym=k, day=str(cal.prev_day(now.date())), c=v, src="massive") for k, v in PRICES])
    special.look(store, cfg, now, (said if said is not None else []).append, q)
    return special.build(store, cfg, now)


def test_what_a_prospectus_says():
    x = special.swap(special.plain(BOOK))
    assert (x["dollar"], x["limit"], x["ratio"], x["end"], x["morning"], x["first"]) == (1.08, 4.5, None, "2026-10-09", False, True)
    assert special.tickers(special.plain(BOOK)) == ["BIG", "LTL"] and special.partner(special.plain(BOOK)) is None
    assert special.swap("Tenders get a 7% discount to the average price. The offer expires at 8:00 a.m. on July 1, 2025.") | dict(first=0) == dict(dollar=1.0753, limit=None, ratio=None, end="2025-07-01", morning=True, first=0)
    assert special.swap("You get 0.8460 shares of Little for each of your shares.")["ratio"] == .846                                # without a discount it's a fixed number
    assert special.partner("each share of Newco will be converted into the right to receive 1.2970 shares of Partner") == 1.297
    late = "The merger period expired at 11:59 p.m. on March 4, 2026. It expired at 11:59 p.m. on March 4, 2026. The offer will expire at one minute after 11:59 p.m., New York City time, on October 9, 2026."
    assert special.swap(late, "2026-09-14")["end"] == "2026-10-09"                                                                # what was over before belongs to something else
    assert special.partner("In the Merger, each issued and outstanding NEWCO common share will be converted into the right to receive one share of Partner") == 1.0


def test_what_an_offer_of_money_says():
    read = lambda text, name="Snack Co.": special.money([("SC TO-I", special.plain(text))], name, "2026-09-16")
    x = read(MONEY)
    assert (x["kind"], x["low"], x["high"], x["end"], x["first"], x["held"]) == ("range", 10.0, 11.5, "2026-10-14", True, None)
    one = read(MONEY.replace("a price not greater than $11.50 nor less than $10.00 per share", "a purchase price of $6.6609 per share"))
    assert (one["kind"], one["low"], one["high"]) == ("price", 6.6609, 6.6609)                                                     # and not the $15 million
    fund = read(MONEY.replace("Snack Co. offers", "The fund offers").replace("at a price not greater than $11.50 nor less than $10.00 per share", "at 98% of the net asset value per share"), "Example Fund, Inc.")
    assert (fund["kind"], fund["part"], fund["low"]) == ("fund", 98.0, None)
    same = MONEY.replace("First, we will purchase all odd lots of fewer than 100 shares.", "Odd lots are subject to the same proration, and first come other tenders.")
    assert not read(same)["first"] and not read(MONEY.replace("First, we will purchase all odd lots of fewer than 100 shares.", ""))["first"]
    assert read(MONEY.replace("all odd lots of fewer than 100 shares", "all odd lots of holders who as of September 1, 2026 owned fewer than 100 shares"))["held"]          # too late for new owners
    assert not read(MONEY + "<p>Odd lots. As of September 1, 2026, the directors as a group beneficially owned 7% of the shares.</p>")["held"]                     # that's about somebody else
    assert not read(MONEY + "<p>An odd lot is an owner who on October 14, 2026 holds an aggregate of fewer than 100 shares.</p>")["held"]                          # on the last day, so new owners count too
    two = read(MONEY.replace("per share. THE OFFER", "per Class A share, and at a price not greater than $11.00 nor less than $9.50 per Class C share. THE OFFER"))
    assert two["many"] and not x["many"]                                                                                          # nobody can say which of them is meant
    year = read(MONEY.replace("at a price not greater than $11.50 nor less than $10.00 per share", "at a price of $10.80 per share. The 52-week range of the price was between $8.00 and $12.00"))
    assert (year["kind"], year["low"], year["high"]) == ("price", 10.8, 10.8)
    either = read(MONEY.replace("a price not greater than $11.50 nor less than $10.00 per share", "a price of either $10.00 per share or $11.50 per share"))
    assert (either["kind"], either["low"], either["high"]) == ("range", 10.0, 11.5)
    worth = MONEY.replace("Snack Co. offers", "The fund offers").replace("at a price not greater than $11.50 nor less than $10.00 per share", "at a price equal to its net asset value per share. On September 11, 2026, "
                          "the net asset value per share was $12.40. On September 4, 2026, the net asset value per share was $12.10. On September 30, 2026, the net asset value per share was $99.00")
    whole = read(worth, "Example Fund, Inc.")
    assert (whole["kind"], whole["part"], whole["value"], whole["value_day"]) == ("fund", 100.0, 12.4, "2026-09-11")                # the last one that was known when the paper came out
    assert not read("The fund repurchases shares at 98% of net asset value in exchange for portfolio securities of the fund. " + worth, "Example Fund, Inc.")["first"]                 # no money at all


FEW = "First, we will purchase all odd lots of fewer than 100 shares."


@pytest.mark.parametrize("words,want", [
    ("We will purchase first from all holders of \u201csmall lots\u201d of less than 500 shares who tender all of their shares.", True),
    ("However, the Fund will accept all Shares tendered by any Stockholder who owns, beneficially or of record, an aggregate of not more than 99 Shares.", True),
    ("Preference in the proration calculation will be given to holders of less than 100 shares.", True),
    ("If I own fewer than 100 shares and I tender all of my shares, will I be subject to proration? Yes. They are taken in part like all others.", False),
    ("Proration will apply even if you hold fewer than 100 shares. First come, first served does not count.", False),
    ("However, we may accept all shares tendered by persons who own less than 100 shares before prorating shares tendered by others.", False),
    ("This shall not prohibit the company from accepting all shares tendered by persons who own not more than 99 shares, before prorating the others.", False),
    ("The option may be exercised for no fewer than 100 shares at first.", False),
    ("", False)])
def test_small_owners_in_other_words(words, want):
    """Some papers never say "odd lot", and many only quote what the law would allow (engine/lab_missed.py)."""
    x = special.money([("SC TO-I", special.plain(MONEY.replace(FEW, words)))], "Snack Co.", "2026-09-16")
    assert x["first"] is want and (not want or (x["low"], x["high"], x["end"], x["held"]) == (10.0, 11.5, "2026-10-14", None))


def test_the_other_words_change_nothing_where_a_paper_says_odd_lot():
    """The letter to the bank still asks for a day, a leftover from another offer. The offer itself doesn't. That happened at Charter Financial in 2006."""
    form = "<p>Small lots: to be completed by an owner of fewer than 100 shares as of the close of business on September 15, 2026, who continues to own them.</p>"
    assert special.money([("SC TO-I", special.plain(MONEY + form))], "Snack Co.", "2026-09-16")["held"] is None


def test_which_parts_of_a_paper_are_read():
    read = lambda kind: special.money([("SC TO-I", "Schedule TO"), (kind, special.plain(MONEY))], "Snack Co.", "2026-09-16")["first"]
    assert read("EX-99.(A)(1)(A)") and read("EX-9.(A)(1)(A)") and read("EX-1") and not read("EX-99.(D)(1)") and not read("EX-99.B") and not read("EX-9.G")         # "EX-9" was a slip (CA, 2006), and D and G are contracts


def test_only_offers_for_normal_shares_count():
    top = lambda name: f"Schedule TO (Name of Subject Company) {name} (Title of Class of Securities)"
    assert special.shares(top("Common Stock, $0.01 par value")) and special.shares(top("American Depositary Shares")) and special.shares("no first page at all")
    assert not special.shares(top("Warrants to purchase common stock")) and not special.shares(top("6% Convertible Notes")) and not special.shares(top("Series A Preferred Stock"))
    assert special.pays_shares(special.plain(COVER)) and not special.pays_shares(special.plain(MONEY))
    assert special.named("OLIN CORP", "Olin Corporation and Olin") == 2 and special.named("RALCORP HOLDINGS INC /MO", "Ralcorp Holdings, Inc.") == 1 and not special.named("Apple Inc.", "a pineapple") and not special.named("3 Co", "3 shares")


def offer(**kw):
    return dict(kind="swap", filed="2026-09-14", planned="2026-10-09", end="2026-10-09", morning=False, moved=[], limit=4.5, raised=[], ratio=None, ratio_day=None, off=None, dollar=1.08, per=1.0) | kw


def test_later_papers():
    o = offer()
    limit_day = "The final exchange ratio cannot be more than the upper limit of 4.5000 shares."
    special.follow(o, limit_day, "2026-09-14")
    assert o["ratio"] is None                                                                                                      # it's the limit, and not the final number yet
    special.follow(o, "If the limit counts, the offer will automatically be extended to 11:59 p.m. on October 14, 2026.", "2026-09-20")
    special.follow(o, "The notice of guaranteed delivery expires at 5:00 p.m. on October 13, 2026.", "2026-09-21")
    assert o["end"] == "2026-10-09" and not o["moved"]                                                                             # neither moves the end
    special.follow(o, "Big Tools increases the upper limit to 4.9000 shares.", "2026-09-22")
    assert o["limit"] == 4.9 and o["raised"] == [["2026-09-22", 4.9]]
    special.follow(o, "The final exchange ratio is 4.7123 shares of Little Tools.", "2026-10-07")
    assert (o["ratio"], o["ratio_day"]) == (4.7123, "2026-10-07")
    special.follow(o, "Big Tools extended the exchange offer until 11:59 p.m., New York City time, on October 23, 2026.", "2026-10-08")
    assert o["end"] == "2026-10-23" and o["moved"] == [["2026-10-08", "2026-10-23"]] and o["ratio"] is None                        # the number is worked out anew
    special.follow(o, "Big Tools has terminated the exchange offer.", "2026-10-12")
    assert o["off"] == "2026-10-12"
    fixed = offer(ratio=.846, limit=None, dollar=None)
    special.follow(fixed, "The offer was extended to 5:00 p.m. on October 16, 2026.", "2026-10-01")
    assert fixed["ratio"] == .846 and fixed["end"] == "2026-10-16"


def cash_offer(**kw):
    return dict(kind="range", filed="2026-09-16", planned="2026-10-14", end="2026-10-14", morning=False, moved=[], raised=[], repriced=[], ratio=None, ratio_day=None, off=None, paid=None, low=10.0, high=11.5, part=None, value=None) | kw


def test_later_papers_of_an_offer_of_money(cfg):
    o = cash_offer()
    special.follow(o, "If we increase the price to be paid for the shares to $12.00 per share, we will extend the offer.", "2026-09-20")
    special.follow(o, "The company has decided to pay a dividend. We may increase the price range to a price not greater than $13.00 nor less than $12.00 per share.", "2026-09-21")
    assert (o["low"], o["high"]) == (10.0, 11.5) and not o["repriced"]                                                             # it's only said what could happen
    special.follow(o, "Snack Co. increased the price range of its offer to a price not greater than $12.50 nor less than $11.00 per share, and extended the offer until 5:00 p.m., New York City time, on October 21, 2026.", "2026-10-08")
    assert (o["low"], o["high"], o["end"]) == (11.0, 12.5, "2026-10-21") and o["repriced"] == [["2026-10-08", 10.0, 11.5, 11.0, 12.5]]
    assert special.buying(o, cfg["special"]) == "2026-10-07" and special.fair(o, "2026-10-07") == (10.0, 11.5) and special.fair(o, "2026-10-09") == special.fair(o) == (11.0, 12.5)
    special.follow(o, "Calculation of Filing Fee: $5,000 at the maximum tender offer price of $12.50 per share. Check the box if any part of the fee is offset. 900 shares were tendered at or below $12.50 per share. "
                      "Snack Co. expects to buy 800 shares at a purchase price of $11.40 per share.", "2026-10-22")
    assert o["paid"] == 11.4
    special.follow(o, "Snack Co. has accepted 805 shares for purchase at a price of $11.45 per share.", "2026-10-26")
    assert o["paid"] == 11.45 and o["off"] is None                                                                                 # the last count is the one that holds
    one = cash_offer(kind="price", low=17.0, high=17.0)
    special.follow(one, "Snack Co. amended the offer to increase the purchase price from $17.00 to $17.25 per share.", "2026-10-01")
    assert (one["low"], one["high"], one["repriced"]) == (17.25, 17.25, [["2026-10-01", 17.0, 17.0, 17.25, 17.25]])
    fund = cash_offer(kind="fund", low=None, high=None, part=98.0, value=10.0)
    special.follow(fund, "First Fund: purchase price (98% of NAV): $11.31. Second Fund: purchase price (98% of NAV): $9.75.", "2026-10-15")
    assert special.fair(fund) == (9.8, 9.8) and fund["paid"] == 9.75                                                                # two funds of one family share a paper


def test_what_calls_an_offer_off_and_what_does_not():
    for t in ("Snack Co. has terminated the offer.", "Snack Co. announced today the termination of its tender offer.", "The Board of Directors terminated its previously announced self-tender offer.", "The tender offer has been withdrawn.",
              "This amendment is being filed to terminate and withdraw Snack Co.'s tender offer."):
        assert special.called_off(t), t
    for t in ("We may terminate the offer if a lawsuit starts.", "Shares come back promptly after the expiration or termination of the offer.", "Unless the offer has been terminated, you get your money soon.",
              "The final results of the offer are here. (a)(5) Press release announcing the termination of the offer.", "The Robin Offer was terminated on April 26, 2026."):
        assert not special.called_off(t), t


def test_the_offers_of_money_follow_the_tested_rule(cfg):
    """Every line of the old table: the day to buy, the day to look at the price again and the day of the money are the ones of engine/lab_offers.py, the highest price is the one of engine/lab_guess.py."""
    c, L, days = cfg["special"], lab_offers, np.array([str(d) for d in cal.range_days(date(2000, 12, 1), date(2027, 3, 1))], "datetime64[D]")
    assert (c["buy_days"], c["cheaper"], c["look_days"], c["back_days"], cfg["account"]["cost_per_side"], cfg["universe"]["min_price"]) == (L.LATE, L.EDGE, L.LOOK, L.BACK, L.COST, L.LEAST)
    n = changed = higher = 0
    for r in L.table():
        if r["count"] != "yes" or not r["ended"]:
            continue
        end = r["planned"] or r["ended"]
        o = cash_offer(kind={"nav": "fund", "range": "range", "fixed": "price"}[r["kind"]] if r["kind"] in ("nav", "range", "fixed") else "unread", filed=r["filed"], planned=end, end=end, low=r["low"], high=r["high"], part=r["pct"], value=r["nav"])
        if r["changed"]:
            o |= dict(low=r["new_low"], high=r["new_high"], repriced=[[r["changed"], r["low"], r["high"], r["new_low"], r["new_high"]]])
        last = int(np.searchsorted(days, np.datetime64(end), "right")) - 1
        buy = days[last - L.LATE]
        if o["kind"] == "unread" or str(buy) <= r["filed"]:
            continue
        assert special.buying(o, c) == str(buy), r["company"]
        if L.expected(r, buy):
            most = special.dearest(o, cfg, str(buy))
            assert lab_guess.who(r, buy, most) and not lab_guess.who(r, buy, most + .01), r["company"]
            higher += lab_guess.who(r, buy, most) == "new"
            then = o | dict(low=lab_offers.terms(r, buy)[0], high=lab_offers.terms(r, buy)[1], repriced=[]) if o["kind"] != "fund" else o
            for price in (most, round(most * .97, 2), most * 1.1):                                                                  # dearer than the rule allows: it counts from the highest price
                guess, p = lab_guess.guess(r, buy, min(price, most)), min(price, most)
                assert special.brings(then, price, cfg) == (pytest.approx(guess - p * (1 + L.COST), abs=1e-4), pytest.approx(guess, abs=1e-4)), r["company"]
        x = special.cash(Store(), cfg, dict(o, sym="NONE"), None, special.last_day(o, end), str(buy))
        assert (x["look"], x["back"]) == (str(days[last - L.LOOK + 1]), str(days[last + L.BACK])), r["company"]
        n += 1
        changed += bool(r["changed"])
    assert n > 400 and changed > 10 and higher > 100


@pytest.mark.parametrize("low, high, most", [(52.0, 60.0, 58.69), (9.95, 10.95, 10.71), (9.9, 10.0, 9.84), (20.0, 20.0, 19.78)])
def test_the_highest_price(cfg, low, high, most):
    """A range counts up to 2.2% below its top. A narrow one and one fixed price stay 1% below their middle, with the costs."""
    assert special.dearest(cash_offer(low=low, high=high), cfg) == most and special.dearest(cash_offer(low=None, high=None), cfg) is None


def test_the_days_and_the_worth_follow_the_tested_rule(cfg):
    c, days = cfg["special"], np.array([str(d) for d in cal.range_days(date(2000, 12, 1), date(2026, 12, 24))], "datetime64[D]")
    assert (c["buy_days"], c["sell_days"], c["least"]) == (lab_swaps.EARLY, lab_swaps.SELL, lab_swaps.EDGE)
    n = 0
    for r in lab_swaps.table():
        o = offer(filed=str(r["filed"]), planned=str(r["ends"]), end=str(r["moves"][-1][1] if r["moves"] else r["ends"]), morning=bool(r["morning"]), moved=[[str(a), str(b)] for a, b in r["moves"]])
        i, last = lab_swaps.buying_day(r, days), lab_swaps.last_day(days, o["end"], r["morning"])
        assert special.buying(o, c) == (None if i is None else str(days[i])), r["company"]
        assert str(special.last_day(o, o["end"])) == str(days[last]) and str(cal.add_days(special.last_day(o, o["end"]), c["sell_days"])) == str(days[last + lab_swaps.SELL]), r["company"]
        n += bool(o["moved"])
    assert n > 3                                                                                                                   # some of them really had moved
    assert special.buying(offer(planned="2026-09-18"), c) is None                                                                  # it ends too soon
    assert special.value(offer(), 80.0, 20.0) == [1.08, 1.08] and special.value(offer(), 80.0, 18.0) == [1.0125, 1.0125]           # the promise, and the limit
    assert special.value(offer(ratio=4.2), 80.0, 20.0) == [1.05, 1.05] and special.value(offer(limit=2.9, per=1.5), 80.0, 20.0) == [1.08, 1.08]                    # a partner's shares: 2.9 x 1.5 of them at most
    assert special.value(offer(limit=45.0, dollar=None, ratio=45.0), 80.0, 20.0) is None                                           # that can't be right
    assert special.value(dict(kind="range", low=10.0, high=11.5), 9.9, None) == [1.0101, 1.1616]


def test_a_swap_from_its_first_paper_to_its_last_day(cfg, store):
    q, said = SEC(), []
    b = go(store, cfg, q, "2026-09-15", said)
    o = b["swaps"][0]
    assert (o["sym"], o["new"], o["name"], o["partner"], o["end"], o["first"], o["worth"]) == ("BIG", "LTL", "Big Tools", "Little Tools", "2026-10-09", True, [1.08, 1.08])
    assert (o["buy"], o["last"], o["sell"], o["price"], o["day"]) == ("2026-10-02", "2026-10-09", "2026-10-20", 80.0, "2026-09-14")
    assert o["brings"] == (pytest.approx(80 * (1.08 * .999 - 1.001)), pytest.approx(86.4))                                          # $80 become $86.40, less the costs of two trades
    assert said == ["Looked for special offers. Open: 1 that swap shares, 0 that pay money."] and "fund" not in q.asked             # nobody can buy that fund on the stock market
    n = len(q.asked)
    assert go(store, cfg, q, "2026-09-15") == b and len(q.asked) == n                                                               # once a morning
    q.say(1, "2026-10-05", "Big Tools extended the exchange offer until 11:59 p.m., New York City time, on October 16, 2026.")
    o = go(store, cfg, q, "2026-10-06")["swaps"][0]
    assert o["moved"] and (o["buy"], o["last"], o["sell"]) == ("2026-10-02", "2026-10-16", "2026-10-27")                            # who bought on October 2 keeps going
    q.say(1, "2026-10-14", "The final exchange ratio is 4.3210 shares.")
    b = go(store, cfg, q, "2026-10-15")
    assert b["swaps"][0]["ratio"] == 4.321 and [x["last"] for x in b["cash"]] == ["2026-10-14"] and store.get("special")["seen"] == 2           # the other one has just ended, and its money is on the way
    assert go(store, cfg, q, "2026-10-28")["swaps"] and not go(store, cfg, q, "2026-11-03")["swaps"] and "swap" in store.get("special")["offers"]


def test_the_offer_of_money(cfg, store):
    b = go(store, cfg, SEC(), "2026-09-17")
    x = b["cash"][0]
    assert (x["name"], x["sym"], x["low"], x["high"], x["last"], x["worth"]) == ("Snack", "SNCK", 10.0, 11.5, "2026-10-14", [1.0101, 1.1616]) and b["cheap"] == 0
    assert x["brings"] == (pytest.approx((x["low"] + x["high"]) / 2 - x["price"] * 1.001), 10.75)                                   # it costs less than the lowest price
    assert (x["buy"], x["look"], x["back"], x["most"], x["fit"], x["paid"], x["odd"]) == ("2026-10-07", "2026-10-12", "2026-10-21", 11.25, None, None, False)
    store.put("prices", [dict(sym="SNCK", day="2026-09-17", c=3.0, src="massive")])
    b = special.build(store, cfg, NOW + timedelta(3))
    assert not b["cash"] and b["cheap"] == 1                                                                                       # the stock costs too little for the owner's broker
    assert not special.build(store, cfg, NOW + timedelta(50))["cash"]


def test_an_offer_of_money_from_its_first_paper_to_its_money(cfg, store):
    q = SEC()
    assert go(store, cfg, q, "2026-10-07")["cash"][0]["fit"] is None                                                                # the day to buy, before the market opens
    x = go(store, cfg, q, "2026-10-08")["cash"][0]
    assert (x["was"], x["fit"]) == (9.9, True)
    q.say(4, "2026-10-15", "Snack Co. expects to buy 800 shares at a purchase price of $11.25 per share.")
    x = go(store, cfg, q, "2026-10-16")["cash"][0]
    assert (x["paid"], x["last"], x["back"]) == (11.25, "2026-10-14", "2026-10-21")
    store.put("prices", [dict(sym="SNCK", day="2026-10-07", c=11.4, vw=11.3, src="massive")], replace=True)
    x = special.build(store, cfg, datetime(2026, 10, 16, 7, tzinfo=cal.ET))["cash"][0]
    assert (x["was"], x["fit"], x["got"]) == (11.3, False, False)                                                                  # the day's average was too high
    store.put("prices", [dict(sym="SNCK", day="2026-10-07", c=11.4, vw=11.3, l=11.2, src="massive")], replace=True)
    x = special.build(store, cfg, datetime(2026, 10, 16, 7, tzinfo=cal.ET))["cash"][0]
    assert (x["was"], x["fit"], x["got"]) == (11.3, False, True)                                                                   # but a limit order at $11.25 was filled at some moment
    assert special.build(store, cfg, datetime(2026, 10, 7, 7, tzinfo=cal.ET))["cash"][0]["was"] is None                             # and on that morning nobody could know it
    store.put("prices", [dict(sym="SNCK", day="2026-10-15", c=6.0, src="massive")], replace=True)
    assert special.build(store, cfg, datetime(2026, 10, 16, 7, tzinfo=cal.ET))["cash"][0]["odd"]                                    # it can't pay nearly twice the price: read wrong
    assert special.build(store, cfg, datetime(2026, 10, 28, 7, tzinfo=cal.ET))["cash"] and not special.build(store, cfg, datetime(2026, 10, 30, 7, tzinfo=cal.ET))["cash"]


CANADA = "A Non-Resident Shareholder will be deemed to receive a dividend. Any such dividend will be subject to Canadian withholding tax at a rate of 25% or such lower rate as a treaty names."


@pytest.mark.parametrize("words, want", [
    (CANADA, True), ("It is subject to Canadian withholding tax under the Tax Act at a rate of 25%.", True), ("They are subject to Canadian non-resident withholding tax at a rate of 25%.", True),
    ("Such a payment is subject to Swiss federal withholding tax at a rate of 35%.", True),
    ("A United States Holder will not be subject to any Canadian withholding or income tax. If a Holder is subject to Canadian withholding tax at a rate of 25%, ask an advisor.", False),
    ("Shareholders generally will be subject to Israeli withholding tax at the rate of 25% of the stockholder's gain on such sale.", False),                       # it takes a part of the gain, not of all the money
    ("If you are a Non-U.S. Holder, you will be subject to United States federal withholding tax at a rate of 30%.", False), ("The payments may be subject to Backup withholding at a rate of 24%.", False),
    ("Holders should not be subject to Irish withholding tax as a consequence of participating in the Offer.", False)])
def test_the_part_that_another_country_keeps(words, want):
    """The sentences are like the ones in the old papers of XBiotech, MDS, Celestica, Playtika and Johnson Controls."""
    assert bool(special.kept(words)) == want


def test_an_offer_with_such_a_part_is_left_out(cfg, store):
    q = SEC()
    q.docs["money"] = [("SC TO-I", MONEY + f"<p>{CANADA}</p>")]
    b = go(store, cfg, q, "2026-09-17")
    assert (b["cash"], b["cheap"], b["taxed"]) == ([], 0, ["Snack"])
    b = special.build(store, cfg, datetime(2026, 10, 15, 7, tzinfo=cal.ET))
    assert not b["cash"] and not b["taxed"]                                                                                        # over, so there's nothing to say about it


def test_an_offer_without_this_question_is_read_again(cfg, store):
    q = SEC()
    go(store, cfg, q, "2026-09-17")
    x = store.get("special")
    o = next(o for o in x["offers"].values() if o["sym"] == "SNCK")
    assert o.pop("tax") is None
    store.set("special", x)
    q.docs["money"] = [("SC TO-I", MONEY + f"<p>{CANADA}</p>")]
    assert go(store, cfg, q, "2026-09-18")["taxed"] == ["Snack"] and q.asked.count("money") == 2


def test_an_offer_that_an_older_reader_had_read(cfg, store):
    q = SEC()
    go(store, cfg, q, "2026-09-17")
    x = store.get("special")
    x["offers"]["money"] = {k: v for k, v in x["offers"]["money"].items() if k not in ("repriced", "paid", "value", "value_day", "many")} | dict(high=99.0)
    store.set("special", x)
    b = go(store, cfg, q, "2026-09-18")["cash"][0]
    assert (b["low"], b["high"], b["many"]) == (10.0, 11.5, False) and store.get("special")["offers"]["money"]["repriced"] == []     # it's read again from the start


def test_a_swap_that_is_only_announced(cfg, store):
    """The list by hand is in order, and an entry goes away as soon as the real papers are there."""
    with open(config.ROOT / "offers.toml", "rb") as f:
        rows = tomllib.load(f)["swap"]
    for w in rows:
        assert set(w) == {"name", "sym", "cik", "what", "when", "late", "day", "source", "url"} and isinstance(w["cik"], int), w
        assert w["day"] <= str(date.today() + timedelta(1)) and w["day"] < w["late"] and date.fromisoformat(w["late"]) and w["url"].startswith("https://"), w
    assert special.announced(store) == rows
    mine = dict(name="Big Tools", sym="BIG", cik=1, what="It plans a swap.", when="in the fall", late="2026-10-01", day="2026-09-01", source="Its own words", url="https://example.com/plan")
    other = mine | dict(name="Later Tools", sym="LATE", cik=77)
    store.set("swaps_watch", [mine, other])
    assert [(w["name"], w["late"]) for w in special.build(store, cfg, NOW)["soon"]] == [("Big Tools", False), ("Later Tools", False)]
    assert [w["name"] for w in go(store, cfg, SEC(), "2026-09-15")["soon"]] == ["Later Tools"]                                     # the first one has started
    assert [w["late"] for w in special.build(store, cfg, datetime(2026, 10, 1, 6, 20, tzinfo=cal.ET))["soon"]] == [True]
    store.set("swaps_watch", [mine | dict(day="2026-09-20")])
    assert len(special.build(store, cfg, NOW)["soon"]) == 1                                                                        # a second swap of the same company, announced after the first one


def test_the_partner_goes_into_the_new_company(cfg, store):
    """Like Eaton and Dana: the new company has a bracket in its name, and the partner's shares turn into its own, one for one."""
    q = SEC()
    q.lists["2026-09-14"][0] = ("424B3", "Little (USA) Corp", 2, "book")
    q.docs["swap"] = [("SC TO-I", COVER.replace("Little Tools Holdings, Inc.", "Little (USA) Corporation"))]
    q.pages["book"] = (BOOK.replace("Little Tools common stock", "SpinCo common stock").replace("Little Tools under", "Partner Parts under").replace("LTL", "PART") + "<p>Little (USA) Corporation is SpinCo. In the Merger, each outstanding share of "
                       "Partner Parts common stock will be converted into the right to receive a number of shares of SpinCo common stock equal to the Merger Exchange Ratio of one.</p>")
    store.put("companies", [dict(sym="PART", cik=5, name="Partner Parts Inc. Common Stock")])
    store.put("prices", [dict(sym="PART", day="2026-09-14", c=20.0, src="massive")])
    o = go(store, cfg, q, "2026-09-15")["swaps"][0]
    assert (o["sym"], o["new"], o["partner"], o["end"], o["first"], o["worth"]) == ("BIG", "PART", "Partner Parts", "2026-10-09", True, [1.08, 1.08])
    assert special.named("Little (USA) Corp", "Little (USA) Corporation, a daughter") == 1 and special.named("Little (USA) Corp", "Little (USA)Corpse") == 0


def test_a_prospectus_that_comes_later(cfg, store):
    q = SEC()
    late = q.lists["2026-09-14"].pop(0)
    b = go(store, cfg, q, "2026-09-15")
    assert b["swaps"][0]["end"] is None and b["swaps"][0]["worth"] is None and b["swaps"][0]["first"] is False
    q.lists["2026-09-17"] = [late]
    q.lists = dict(sorted(q.lists.items()))
    o = go(store, cfg, q, "2026-09-18")["swaps"][0]
    assert (o["new"], o["end"], o["buy"]) == ("LTL", "2026-10-09", "2026-10-02")


def test_a_prospectus_that_cannot_be_opened(cfg, store):
    q, text = SEC(), BOOK
    q.pages["book"] = None                                                                                                         # the page is there, but nothing comes back
    o = go(store, cfg, q, "2026-09-15")["swaps"][0]
    assert o["end"] is None and store.get("special")["odd"] == []
    q.pages["book"] = text
    assert go(store, cfg, q, "2026-09-16")["swaps"][0]["end"] == "2026-10-09"                                                       # so it's tried again the next morning


def test_trouble_at_the_sec(cfg, store):
    q, said = SEC(down_from="2026-09-16"), []
    b = go(store, cfg, q, "2026-09-17", said)
    assert "didn't answer" in b["missed"] and b["day"] is None and len(b["swaps"]) == 1 and "didn't fully answer" in said[0]        # what it read before that stays
    b = go(store, cfg, SEC(), "2026-09-17")
    assert b["missed"] is None and b["day"] == "2026-09-17" and len(b["swaps"]) == len(b["cash"]) == 1                              # and the next look goes on from there
    s2 = SEC(odd=("money",))
    store.set("special", None)
    b = go(store, cfg, s2, "2026-09-17")
    assert [y["company"] for y in b["odd"]] == ["SNACK CO /DE/"] and len(b["swaps"]) == 1 and b["missed"] is None                   # one odd paper doesn't stop the others
    store.set("special", None)
    b = go(store, cfg, SEC(slow=200), "2026-09-17")
    assert "too long" in b["missed"] and b["day"] is None                                                                          # it can't hold up the morning


def test_it_never_stops_a_run_and_never_decides(cfg, store, monkeypatch):
    monkeypatch.setattr(special, "look", lambda *a, **k: 1 / 0)
    said = []
    cli.watch(store, cfg, NOW, said.append)
    assert len(said) == 2 and "special offers" in said[1] and "ZeroDivisionError" in said[1]
    store.set("special", dict(day="2026-09-15", offers=dict(a=offer(id="a", sym=None, end=None), b=dict(kind="swap"))))
    assert len(appdata.special.build(store, cfg, NOW)["swaps"]) < 2                                                                 # a broken one can't take the page down
    for f in ("rider", "short", "analysts", "score", "picks", "skeptic", "core", "market", "run", "learn", "brakes", "daytime", "answers", "account", "gather"):
        p = config.ROOT / "engine" / f"{f}.py"
        assert not p.exists() or not re.search(r"import [^\n]*\bspecial\b|get\(.special.\)", p.read_text(encoding="utf-8")), f


def test_the_sec_lists_and_papers(cfg, home, monkeypatch):
    monkeypatch.setenv("CONTACT_EMAIL", "someone@example.com")
    idx = "Description: Master Index\n\nCIK|Company Name|Form Type|Date Filed|File Name\n-----\n1|BIG TOOLS INC|SC TO-I|20260914|edgar/data/1/0000000001-26-000001.txt\n1|BIG TOOLS INC|SC TO-I|20260914|edgar/data/1/0000000001-26-000001.txt\n9|X|10-K|20260914|edgar/data/9/x.txt\n"
    paper = "<SEC-DOCUMENT>\n<DOCUMENT>\n<TYPE>SC TO-I\n<SEQUENCE>1\n<TEXT>\n<p>Hello</p>\n</TEXT>\n</DOCUMENT>\n<DOCUMENT>\n<TYPE>GRAPHIC\n<TEXT>\nbegin 644 a.jpg\n</TEXT>\n</DOCUMENT>\n<DOCUMENT>\n<TYPE>EX-99\n<TEXT>\n<PDF>\nx\n</PDF>\n</TEXT>\n</DOCUMENT>\n"
    recent = dict(filingDate=["2026-10-05", "2026-10-01", "2026-09-14"], form=["425", "8-K", "SC TO-I"], accessionNumber=["0000000001-26-000009", "b", "c"], primaryDocument=["pr.htm", "x", "y"])
    import httpx
    s, web = make(SECOffers, cfg, {"QTR3/index.json": dict(directory=dict(item=[dict(name=n) for n in ("master.20260911.idx", "master.20260914.idx", "form.20260914.idx", "master.20260915.idx")])), "QTR4/index.json": dict(directory=dict(item=[])),
                                   "CIK0000000001.json": dict(filings=dict(recent=recent))})
    assert s.days("2026-09-11", "2026-10-02") == ["2026-09-14", "2026-09-15"]
    assert s.later(1, "2026-09-14", "2026-12-01", ("SC TO-I/A", "425")) == [("2026-10-05", "425", "0000000001-26-000009", "https://www.sec.gov/Archives/edgar/data/1/000000000126000009/pr.htm")]
    texts = {"master.20260914.idx": idx, "0000000001-26-000001.txt": paper}
    s.client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, text=texts[r.url.path.rsplit("/", 1)[-1]])))
    assert s.papers("2026-09-14", ("SC TO-I",)) == [("SC TO-I", "BIG TOOLS INC", 1, "0000000001-26-000001")]
    docs = s.documents(1, "0000000001-26-000001")
    assert [k for k, _ in docs] == ["SC TO-I"] and special.plain(docs[0][1]) == "Hello"
    texts["0000000001-26-000001.txt"] = paper.replace("<p>Hello</p>", '<XBRL>\n<html><ix:header><ix:hidden>0000000001</ix:hidden></ix:header><p>Hello <ix:nonNumeric name="dei:DocumentType">S-4</ix:nonNumeric></p></html>\n</XBRL>')
    docs = s.documents(1, "0000000001-26-000001")
    assert [k for k, _ in docs] == ["SC TO-I"] and special.plain(docs[0][1]) == "Hello S-4"                                      # the SEC's newer kind of page, with numbers for computers in it


def test_the_numbers_on_the_page_are_the_ones_of_the_test():
    e = json.loads((config.ROOT / "engine/exams.json").read_text(encoding="utf-8"))
    x = e["swaps"]
    leads, year = [r[3] for r in x["rows"]], lambda a, b: [r[3] for r in x["rows"] if a <= r[0] <= b]
    assert x["n"] == len(leads) and x["won"] == sum(v > 0 for v in leads) and abs(x["lead"] - np.mean(leads)) < 1e-3
    assert x["early"] == [len(year(0, 2016)), sum(v > 0 for v in year(0, 2016))] and x["late"][:2] == [len(year(2017, 9999)), sum(v > 0 for v in year(2017, 9999))] and abs(x["late"][2] - np.mean(year(2017, 9999))) < 1e-3
    assert {r[1] for r in x["rows"]} <= {r["company"] for r in lab_swaps.table()} and [s[0] for s in x["sizes"]] == [5000, 10000, 20000]
    row = next(r for r in e["rows"] if r["name"].startswith("Swap offers"))
    assert row["verdict"] == "good" and f"{x['n']} swaps" in row["result"] and f"{x['lead']:.1%}" in row["result"] and f"{x['late'][1]} of {x['late'][0]} since 2017" in row["say"]
