"""The news reader: hand-labeled headlines, copies, word-like tickers, filings, and the quantum case from section 8."""
import pytest

from engine import text
from tests.headlines import ROWS


def test_there_are_enough_headlines():
    assert len(ROWS) >= 40


@pytest.mark.parametrize("name,sym,title,event,about,tone", ROWS)
def test_headline(name, sym, title, event, about, tone):
    got = text.event(title)
    assert got == event
    assert text.about(title, "", sym, name, got) == about
    if tone:
        assert text.word_tone(title) * tone > 0


def test_the_quantum_case():
    """New encryption rules are mostly software. They must barely move the companies that build quantum computers."""
    r = text.Reader(folder=__import__("pathlib").Path("/nowhere"))
    r.tone = lambda ts: [1.0] * len(ts)                                    # the most excited tone there is
    n = 0
    for name, sym, title, event, _, _ in ROWS:
        if event == "industry rule or standard":
            for source in ("Reuters", "sec", "Seeking Alpha"):
                x = text.read([dict(id="1", sym=sym, public_at="2026-12-03T09:00:00", source=source, title=title)], sym, name, r, sales=4e7)[0]
                assert x["event"] == event and x["about"] <= .3 and abs(x["impulse"]) < .2
                n += 1
    assert n >= 12


def test_copies_count_once_and_keep_the_first_time():
    s = lambda i, t, src, title="Acme beats profit estimates as orders jump": dict(id=str(i), sym="ACME", public_at=t, source=src, title=title)
    g = text.merge_copies([s(2, "2026-12-03T10:00:00", "CNBC"), s(1, "2026-12-03T09:00:00", "Reuters"), s(3, "2026-12-03T11:00:00", "Blog", "Acme beats profit estimates as orders jump, shares up"),
                           s(4, "2026-12-03T12:00:00", "Reuters", "Acme names a new finance chief")])
    assert len(g) == 2 and g[0]["id"] == "1" and g[0]["outlets"] == 3


def test_already_priced_in_and_repeats_shrink_the_effect():
    assert text.impulse(1, 1, 1, 1, 1, 0) == 1 and text.impulse(1, 1, 1, 1, 1, 1.5) == .5 and text.impulse(1, 1, 1, 1, 1, 9) == 0
    assert text.freshness("Acme wins big order", ["Acme wins big order"]) == pytest.approx(0) and text.freshness("Acme wins big order", []) == 1


@pytest.mark.parametrize("title,sales,want", [("Acme wins $5 million order", 1e9, .2), ("Acme wins $50 million order", 1e9, .6), ("Acme wins $2.5 billion order", 1e9, 1.0), ("Acme wins order", 1e9, .4)])
def test_size(title, sales, want):
    assert text.size_of(title, "contract", sales) == want


@pytest.mark.parametrize("source,want", [("sec", 1.0), ("Reuters", .8), ("Business Wire", .8), ("Seeking Alpha", .3), ("Semiconductor Weekly", .6), ("crowd", .1)])
def test_source_trust(source, want):
    assert text.source_trust(source) == want


def test_filings():
    assert text.guidance_from("The Company is raising its full-year 2026 revenue guidance to $4.1 billion") == 1
    assert text.guidance_from("We are lowering our fiscal year outlook") == -1 and text.guidance_from("Results call at 5 PM") == 0
    assert text.tag_filing("8-K", "4.01", "On May 1 the firm resigned as auditor") == "resigned" and text.tag_filing("8-K", "4.01", "The audit committee dismissed the firm") == "dismissed"
    assert text.tag_filing("424B5", "", "$500,000,000 4.25% Senior Notes due 2031") == "debt" and text.tag_filing("424B5", "", "12,000,000 shares of our common stock") == "offering"
    names = {"walmart": "WMT", "apple": "AAPL"}
    t = "Sales to Walmart Inc. accounted for approximately 14% of our net sales. Apple accounted for 21.5% of total revenue in 2025."
    assert text.customers_in(t, names) == {"WMT": .14, "AAPL": .215}


def test_codes_for_computers_are_no_phrases():
    got = text.phrases_of("us-gaap researchanddevelopmentexpense us-gaap makes liquid cooling loops")
    assert "liquid cooling loops" in got and not [p for p in got if "gaap" in p or "researchand" in p]


def test_new_phrases_need_growth_and_five_companies():
    old = {i: {"supply chain"} for i in range(30)}
    now = {i: {"supply chain"} | ({"liquid cooling"} if i < 6 else set()) | ({"tiny niche"} if i < 3 else set()) for i in range(30)}
    assert [p for p, *_ in text.new_phrases(old, now)] == ["liquid cooling"]
