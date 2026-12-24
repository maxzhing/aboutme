"""No page goes online before a real browser has been through all of it."""
import json
import re
from datetime import datetime

import httpx
import pytest

from engine import appdata, cal, cloud, page, tour
from engine.store import Store

NOW = datetime(2026, 12, 5, 8, tzinfo=cal.ET)
PHRASE = "seven quiet foxes read the ledger"
chrome = pytest.mark.skipif(tour.browser() is None, reason="needs Chrome or Chromium")


def spoil(f, old, new):
    text = f.read_text()
    assert old in text
    f.write_text(text.replace(old, new, 1))


@chrome
def test_a_good_page_passes_and_a_broken_one_is_named(cfg, home):
    f = page.build(appdata.build(Store(), cfg, NOW))[0]
    assert tour.walk(f)[0] == []
    good = f.read_text()
    spoil(f, "  function draw() {", "  function draw() { null.x;")
    assert "never started" in " ".join(tour.walk(f)[0])
    f.write_text(good.replace('"use strict";', '"use strict"; const = 1;', 1))
    assert tour.walk(f)[0]


@chrome
def test_a_broken_page_stays_off_the_internet(cfg, home, monkeypatch):
    monkeypatch.setenv("VERCEL_TOKEN", "secret-token")
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    f = page.build(appdata.build(Store(), cfg, NOW), PHRASE)[0]
    spoil(f, "  function draw() {", "  function draw() { null.x;")
    asked = []
    web = httpx.Client(transport=httpx.MockTransport(lambda r: asked.append(r) or httpx.Response(500)))
    with pytest.raises(cloud.CloudError, match="from before stays online"):
        cloud.page(lambda *a: None, web, lambda x: None)
    assert not asked


def test_without_a_browser_it_says_so(cfg, home, monkeypatch):
    monkeypatch.setattr(tour, "browser", lambda: None)
    assert tour.walk(page.build(appdata.build(Store(), cfg, NOW))[0]) is None


def test_every_point_of_the_graph_has_its_hour(cfg, home):
    """The page needs the clock time of every point. It was missing once, and the page didn't open for a day."""
    from engine import daytime
    side = dict(v=20001., b=20002., c=1., f=2., miss=0, did=[])
    daytime.hours_file().write_text(json.dumps(dict(days=[dict(day="2026-12-04", length=390, points=[dict(m=16, at="2026-12-04T09:46", closed=False, long=side, short=side)])])))
    got = appdata.hours(dict(long=[], short=[]))
    code = (page.APP / "view.js").read_text()
    wants = set(re.findall(r"\bp\.([a-z]+)\b", code[code.index("function hourly()"):code.index("/* before the first closing prices")]))
    assert {"at", "end", "did"} <= wants <= set(got["long"][0]["pts"][0]), wants
