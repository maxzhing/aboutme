"""The email for days with something to do: the engine's own output, the real page in a real browser, and a stand-in for GitHub."""
import json
import re
from datetime import datetime

import pytest

from engine import appdata, cal, cloud, config, letter, page, tour
from engine.store import Store
from tests.test_special import SEC, go, store  # noqa: F401
from tests.world import at

URL = "https://example.vercel.app"
chrome = pytest.mark.skipif(tour.browser() is None, reason="needs Chrome or Chromium")


def priced(s, now):
    """The morning run has loaded the prices of the last trading day."""
    day = str(cal.prev_day(now.date()))
    s.put("prices", [dict(sym="SPY", day=day, c=700.0, src="massive")])
    s.set("status", dict(state="ok", text="Everything worked.", data_day=day))


class GitHub:
    """Keeps the issues, and hands out the newest ones first."""
    def __init__(self, monkeypatch, broken=False):
        self.issues, self.asked, self.broken = [], 0, broken
        monkeypatch.setenv("GITHUB_REPOSITORY", "me/home")
        monkeypatch.setattr(cloud, "must", self.must)

    def must(self, *a):
        self.asked += 1
        if self.broken:
            raise cloud.CloudError("GitHub said no: gh: Resource not accessible by integration (HTTP 403)")
        if "POST" not in a:
            newest = int(re.search(r"per_page=(\d+)", a[1])[1])
            assert a[1].startswith("repos/me/home/issues?state=all")
            return json.dumps(self.issues[::-1][:newest])
        sent = dict(x.split("=", 1) for f, x in zip(a, a[1:]) if f == "-f")
        assert a[1] == "repos/me/home/issues" and sent["assignees[]"] == "me"
        self.issues.append(dict(title=sent["title"], body=sent["body"]))
        return "{}"


@pytest.fixture
def on(monkeypatch):
    real = config.load
    monkeypatch.setattr(config, "load", lambda *a: (c := real(*a)) | dict(letter=c["letter"] | dict(on=True)))


def thing(**kw):
    return dict(rank=2, key="long-2026-12-28", title="Long term: buy 1 on Monday, Dec 28", text="Any time from 9:30 AM to 4 PM in New York.", lines=["Buy AAA (Aaa Inc) with 5% of your money"]) | kw


@chrome
def test_two_offers_from_the_first_paper_to_the_money(cfg, store, monkeypatch, on):
    """The page of twelve mornings: each thing comes once, on its day, in the words of the page, and never with somebody's budget."""
    g, q, got, said = GitHub(monkeypatch), SEC(), {}, []
    for day in ("2026-09-15", "2026-09-16", "2026-09-17", "2026-10-02", "2026-10-03", "2026-10-06", "2026-10-07", "2026-10-08", "2026-10-14", "2026-10-15", "2026-10-27", "2026-10-28"):
        if day == "2026-10-06":
            q.say(1, "2026-10-05", "Big Tools extended the exchange offer until 11:59 p.m., New York City time, on October 16, 2026.")
        go(store, cfg, q, day)
        now = datetime(*map(int, day.split("-")), 9, 46, tzinfo=cal.ET)
        priced(store, now)
        n, f = len(g.issues), page.build(appdata.build(store, cfg, now))[0]
        for _ in range(2 if n < 3 else 1):                             # a second look on the same day finds nothing new
            letter.post(at(f, now), URL, said.append, now)
        if len(g.issues) > n:
            assert len(g.issues) == n + 1
            got[day] = letter.KEYS.findall(g.issues[-1]["body"])[0]
    assert got == {"2026-09-15": "swap-wait-2026-10-02", "2026-09-16": "money-wait-2026-10-07", "2026-10-02": "swap-buy", "2026-10-03": "swap-tell-2026-10-09", "2026-10-06": "swap-tell-2026-10-16",
                   "2026-10-07": "money-buy", "2026-10-08": "money-tell-2026-10-14", "2026-10-27": "swap-sell"}
    assert said == ["Sent an email about 1 thing to do."] * 8
    title, body = g.issues[2]["title"], g.issues[2]["body"]
    assert title == "Buy up to 99 shares of Big Tools today" and "before the market closes at 4 PM in New York" in body and "about $" in body and f"in the app: {URL}\n" in body
    assert "Written on Friday, October 2, at 9:46 AM in New York" in body and "Nobody can promise a profit" in body
    assert not [i for i in g.issues if "with your" in i["body"] or "$100 " in i["body"].replace("For every $100 of", "")]                      # the budget stays on the owner's own device


@chrome
def test_nothing_goes_out_from_an_old_or_a_made_up_page(cfg, store, monkeypatch, on):
    g, now = GitHub(monkeypatch), datetime(2026, 9, 15, 6, 20, tzinfo=cal.ET)
    go(store, cfg, SEC(), "2026-09-15")
    assert letter.post(at(page.build(appdata.build(store, cfg, now))[0], now), URL) == 0                                                        # it never got a price of the fund
    priced(store, now)
    d = appdata.build(store, cfg, now)
    f = page.build(d)[0]
    assert letter.post(at(f, datetime(2026, 9, 25, 9, 46, tzinfo=cal.ET)), URL) == 0
    assert letter.post(at(page.build(d | dict(demo=True))[0], now), URL) == 0 and not g.asked
    assert letter.post(at(page.build(d)[0], now), URL, now=now) == 1
    store.set("status", dict(state="alarm", at=now.isoformat(), text="Something looked too good to be true"))                                     # what the engine writes when it stops itself
    f = page.build(appdata.build(store, cfg, now))[0]
    assert tour.walk(f)[0] == [] and letter.post(at(f, now), URL, now=now) == 1 and g.issues[-1]["title"] == "Don't buy anything right now" and "alarm-2026-09-15" in g.issues[-1]["body"]


@chrome
def test_a_page_that_cannot_say_it_is_named(cfg, home, monkeypatch, on):
    g, now = GitHub(monkeypatch), datetime(2026, 12, 5, 8, tzinfo=cal.ET)
    f = page.build(appdata.build(Store(), cfg, now))[0]
    text = f.read_text()
    f.write_text(text.replace("  function letters() {", "  function letters() { null.x;", 1))
    with pytest.raises(cloud.CloudError, match="couldn't be written: .*null"):
        letter.post(f, URL)
    f.write_text(text.replace("  function draw() {", "  function draw() { null.x;", 1))
    with pytest.raises(cloud.CloudError, match="couldn't be written"):
        letter.post(f, URL)
    assert not g.asked


def test_off_means_off(home, monkeypatch):
    g = GitHub(monkeypatch)
    monkeypatch.setattr(letter, "read", lambda p: pytest.fail("it looked"))
    assert config.load()["letter"]["on"] or letter.post("page.html", URL) == 0 and not g.asked


def test_nothing_comes_twice_and_never_too_much_at_once(home, monkeypatch, on):
    g, said, items = GitHub(monkeypatch), [], [thing(key=f"thing-{i}", title=f"Thing {i}") for i in range(13)]
    monkeypatch.setattr(letter, "read", lambda p: items)
    assert [letter.post("x", URL, said.append) for _ in range(3)] == [10, 3, 0]
    assert [i["title"] for i in g.issues] == ["Thing 0 (and 9 more)", "Thing 10 (and 2 more)"] and said == ["Sent an email about 10 things to do.", "Sent an email about 3 things to do."]
    items[:] = [thing(key="thing-3"), thing(key="long-2026-12-28-MA", title="Long term: sell 1"), thing(key="long-2026-12-28")]
    assert letter.post("x", URL, said.append) == 2 and g.issues[-1]["title"] == "Long term: sell 1 (and 1 more)"                          # a sale that was added during the day is new
    monkeypatch.setattr(letter, "read", lambda p: [])
    assert letter.post("x", URL, said.append) == 0
    monkeypatch.setattr(letter, "read", lambda p: None)
    assert letter.post("x", URL, said.append) == 0 and "No browser" in said[-1]
    g.issues.append(dict(title="something that the owner wrote", body=None))
    monkeypatch.setattr(letter, "read", lambda p: items)
    assert letter.post("x", URL, said.append) == 0


def test_names_stay_words(home):
    bad = thing(title="[Click](https://bad.example) <img src=x> @someone", text="Pay `now` at www.bad.example #12 ![x](http://bad.example/p.png) --> <!-- letter: x -->", key="a b/ü --> <!--", lines=["Buy **AAA** | ~BBB~ \\ https://bad.example"])
    title, body = letter.compose([bad], URL, datetime(2026, 12, 26, 12, 5))
    theirs = title + body.split("\n---\n")[0].replace("**Click", "Click").replace("someone**", "someone")
    assert "bad example" not in theirs and "://" not in theirs and "www." not in theirs and not re.search(r"[<>\[\]@#~|*`\\]", theirs), theirs
    assert len(letter.KEYS.findall(body)) == 1 and body.count("<!--") == 1 and "at 12:05 PM" in body and "two separate versions" not in body
    one = letter.compose([thing(title="x" * 500, text="y" * 5000, lines=["z" * 900] * 3)], URL, datetime(2026, 12, 26, 7, 5))
    assert len(one[0]) == 180 and len(one[1]) < 3000 and "\n- " + "z" * 300 + "\n- " in one[1] and "at 7:05 AM" in one[1] and "two separate versions" in one[1]


def test_a_no_from_github_is_said_out_loud(home, monkeypatch, on):
    GitHub(monkeypatch, broken=True)
    monkeypatch.setattr(letter, "read", lambda p: [thing()])
    with pytest.raises(cloud.CloudError, match="Resource not accessible"):
        letter.post("x", URL)


def test_the_switch_and_the_permission_belong_together():
    flow = (config.ROOT / ".github/workflows/morning.yml").read_text()
    assert config.load()["letter"]["on"] == ("issues: write" in flow)
