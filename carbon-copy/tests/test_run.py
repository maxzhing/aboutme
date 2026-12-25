"""Whole mornings, run through the real engine on the made-up world."""
import json

import pytest

from engine import appdata, cal, demo, ledger, letter, load, page, tour
from engine.odds import TooGoodToBeTrue
from engine.run import Engine
from engine.store import Store
from tests.world import at


@pytest.fixture(scope="module")
def world():
    return demo.World(n=90, years=3.4)


def fresh(home, world, name="a.db"):
    s = Store(home / name)
    world.fill(s)
    return s


def dump(s, skip=("status",)):
    """Everything that matters in the database, as text."""
    out = {t: s.rows(f"SELECT * FROM {t} ORDER BY 1, 2") for t in ("orders", "marks", "grades")}
    out["predictions"] = s.rows("SELECT day, model, trust, blob FROM predictions ORDER BY day")
    out["state"] = [(k, v) for k, v in s.rows("SELECT key, value FROM state ORDER BY key") if k not in skip]
    return out


def go(s, cfg, m, moments):
    for now in moments:
        Engine(s, cfg, now, demo.DemoGather(s), say=lambda *a: None, market=m).run()


def test_running_twice_changes_nothing(cfg, home, world):
    s = fresh(home, world)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    runs = demo.mornings("2026-10-01", "2026-10-13")
    go(s, cfg, m, runs)
    before, files = dump(s, skip=()), [f.read_bytes() for f in ledger.files()]
    assert len(files) == len(runs)
    go(s, cfg, m, [runs[-1], runs[-1].replace(hour=8)])
    assert dump(s, skip=()) == before and [f.read_bytes() for f in ledger.files()] == files


def test_an_extra_try_leaves_without_loading_anything(cfg, home, world, monkeypatch, tmp_path):
    """GitHub's own clock starts up to four tries a morning. After the first good one, the others must cost next to nothing."""
    s = fresh(home, world)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    a, b = demo.mornings("2026-10-08", "2026-10-09")
    loaded = []

    class Watched(demo.DemoGather):
        def prices(self, until):
            loaded.append(str(until))
            return super().prices(until)
    run = lambda now: Engine(s, cfg, now, Watched(s), say=lambda *x: None, market=m).run()
    assert run(a) == "ok" and len(loaded) == 1
    before = dump(s, skip=())
    assert run(a.replace(hour=11)) == "done" and len(loaded) == 1 and dump(s, skip=()) == before
    assert run(b) == "ok" and len(loaded) == 2                       # the next morning works as always
    s.set("last_week", "2026-09-26")                                 # a decision that's still missing is never skipped
    assert run(b.replace(hour=11)) != "done" and len(loaded) == 3


def test_five_missed_days_match_five_daily_runs(cfg, home, world, monkeypatch):
    runs = demo.mornings("2026-10-06", "2026-10-24")            # ends on a Saturday with a decision
    a = fresh(home / "", world, "a.db")
    m = load.market(a, cfg, world.days[-1], keep=world.syms, rows=5000)
    monkeypatch.setenv("CARBON_HOME", str(home / "one"))
    go(a, cfg, m, runs)
    b = fresh(home, world, "b.db")
    monkeypatch.setenv("CARBON_HOME", str(home / "two"))
    go(b, cfg, m, runs[:-5] + runs[-1:])                         # the computer slept from Tuesday to Friday
    x, y = dump(a), dump(b)
    assert [r[:3] for r in x["marks"]] == [r[:3] for r in y["marks"]]            # the same value on every single day
    assert x["orders"] == y["orders"]
    assert [r[0] for r in x["predictions"]] == [r[0] for r in y["predictions"]]
    assert [r[3] for r in x["predictions"]] == [r[3] for r in y["predictions"]]
    late = dict(b.rows("SELECT day, late FROM predictions"))
    assert [d for d, z in late.items() if z] == ["2026-10-19", "2026-10-20", "2026-10-21", "2026-10-22"]   # written after the fact, and marked so
    assert not any(z for _, z in a.rows("SELECT day, late FROM predictions"))


def test_a_missed_saturday_is_decided_now_and_never_back_dated(cfg, home, world):
    s = fresh(home, world)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    go(s, cfg, m, demo.mornings("2026-10-06", "2026-10-16"))
    n = s.rows("SELECT COUNT(*) FROM orders")[0][0]
    go(s, cfg, m, [demo.morning("2026-10-21").replace(hour=14)])        # Wednesday, 2 PM: the market is already open
    new = s.dicts("SELECT * FROM orders ORDER BY decided_at DESC")[: s.rows("SELECT COUNT(*) FROM orders")[0][0] - n]
    assert s.get("last_week") == "2026-10-17"
    assert all(o["decided_at"].startswith("2026-10-21T14") and o["fill_day"] == "2026-10-22" for o in new)
    values = [d for d, in s.rows("SELECT day FROM marks WHERE mode='long' ORDER BY day")]
    assert values == [str(d) for d in cal.range_days(values[0], "2026-10-20")]


def test_stored_prices_give_the_same_market_as_the_made_up_one(cfg, home, world):
    """Splits and dividends are undone correctly, and only up to the day asked for."""
    s = fresh(home, world)
    end = world.days[world.split[5][0] + 30]
    m = load.market(s, cfg, end, keep=world.syms)
    i, k = m.at[world.syms[5]], len(m.days)
    move = m.f[1:, i] / m.f[:-1, i] - 1
    assert abs(move).max() < .4 and str(m.days[-1]) == end and k <= load.ROWS
    before = load.market(s, cfg, world.days[world.split[5][0] - 5], keep=world.syms)
    assert before.raw[-1, before.at[world.syms[5]]] == pytest.approx(before.c[-1, before.at[world.syms[5]]])


def test_changing_one_old_byte_is_detected(cfg, home, world):
    s = fresh(home, world)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    go(s, cfg, m, demo.mornings("2026-11-03", "2026-11-10"))
    assert ledger.verify(s) == []
    f = ledger.files()[2]
    good = f.read_bytes()
    bad = bytearray(good)
    bad[len(bad) // 2] ^= 1
    f.write_bytes(bytes(bad))
    assert ledger.verify(s)
    f.write_bytes(good)
    assert ledger.verify(s) == []
    last = ledger.files()[-1]
    keep = last.read_bytes()
    last.unlink()
    assert ledger.verify(s)
    last.write_bytes(keep)
    e = ledger.read(ledger.files()[0])
    assert e["predictions"] and e["made_at"].startswith("2026-11-03")


def test_a_crash_between_ledger_and_database_heals(cfg, home, world):
    s = fresh(home, world)
    ledger.append(s, "2026-01-02", {"x": 1})
    (ledger.folder() / "000002-2026-01-03.json.gz.tmp").write_bytes(b"half written")
    ledger.recover(s)
    assert ledger.verify(s) == [] and not list(ledger.folder().glob("*.tmp"))


def test_pause_stops_everything(cfg, home, world):
    s = fresh(home, world)
    s.set("paused", True)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    assert Engine(s, cfg, demo.morning("2026-11-03"), demo.DemoGather(s), say=lambda *a: None, market=m).run() == "paused"
    assert s.rows("SELECT COUNT(*) FROM predictions")[0][0] == 0


def test_the_page_still_opens_when_it_stopped_itself(cfg, home, world, monkeypatch):
    """The one morning on which the owner has to see the page. It once broke, and the page from before would have stayed online."""
    s = fresh(home, world)
    m = load.market(s, cfg, world.days[-1], keep=world.syms, rows=5000)
    *good, last = demo.mornings("2026-10-08", "2026-10-13")
    go(s, cfg, m, good)

    def bug(self, sc):
        raise TooGoodToBeTrue("A stock shows a 99% buy chance. That is a bug, so the run stopped.")
    monkeypatch.setattr(Engine, "chances", bug)
    with pytest.raises(TooGoodToBeTrue):
        go(s, cfg, m, [last])
    d = appdata.build(s, cfg, last)
    assert d["status"]["state"] == "alarm" and d["status"]["data_day"] == s.get("last_day") == "2026-10-09" and d["modes"]["long"]["tickets"]
    f = at(page.build(d)[0], last)
    if tour.browser():
        assert tour.walk(f)[0] == [] and [x["title"] for x in letter.read(f)] == ["Don't buy anything right now"]


def test_no_fund_price_means_no_decision(cfg, home):
    s = Store(home / "e.db")
    assert Engine(s, cfg, demo.morning("2026-11-03"), demo.DemoGather(s), say=lambda *a: None).run() == "no_data"
    assert s.get("status")["state"] == "no_data" and not json.loads(json.dumps(s.rows("SELECT * FROM orders")))
