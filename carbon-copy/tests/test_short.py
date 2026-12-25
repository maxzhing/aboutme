"""Short term only picks from the S&P 500, and only from a list that was public by then."""
import io
import json
import tarfile
from datetime import datetime

import httpx
import numpy as np
import pytest

from engine import cal, config, demo, load, rider, short
from engine.gather import Gather
from engine.run import Engine
from engine.sources import SourceError
from engine.sources.usdata import USData
from engine.store import Store

quiet = lambda *a: None


def test_only_index_members(cfg):
    m = demo.small_market()
    v = m.as_of(len(m.days) - 1)
    ok = np.ones(v.n, bool)
    r = short.decide(v, ok, cfg)
    assert len(r["picks"]) == 5 and all(v.sp500[p["i"]] and p["sp500"] for p in r["picks"])
    assert [p["i"] for p in r["picks"]] == [p["i"] for p in rider.picks(v, ok & v.sp500, 3, 2)] != [p["i"] for p in rider.picks(v, ok, 3, 2)]
    assert "sp500" not in rider.decide(v, ok, cfg)["picks"][0]                  # the Rider still looks at every stock
    m.sp500 = None
    assert short.decide(m.as_of(len(m.days) - 1), ok, cfg) == dict(wait=False, picks=[], missing=True)
    cfg["short"]["only_sp500"] = False
    assert [p["i"] for p in short.decide(m.as_of(len(m.days) - 1), ok, cfg)["picks"]] == [p["i"] for p in rider.picks(v, ok, 3, 2)]


def test_the_list_is_only_used_once_it_is_out(cfg, home):
    w, s = demo.World(n=90, years=3.4), Store()
    w.fill(s)
    s.set("sp500", dict(day=w.days[-3], syms=w.syms[:40]))
    m = load.market(s, cfg, w.days[-1], keep=w.syms)
    assert m.sp500.sum() == 40 and {x for x, q in zip(m.syms, m.sp500) if q} == set(w.syms[:40])
    assert load.market(s, cfg, w.days[-4], keep=w.syms).sp500 is None
    cfg["short"]["not_sp500"] = [w.syms[3]]                                        # the weekly file has two names that aren't in the index
    assert load.market(s, cfg, w.days[-1], keep=w.syms).sp500.sum() == 39 and config.load()["short"]["not_sp500"] == ["BIDU", "SHOP"]
    assert (m.until(w.days[-10]).sp500 == m.sp500).all()                          # one flag per stock, never cut like a row of days


def test_without_a_list_short_term_keeps_what_it_has(cfg, home):
    w, s = demo.World(n=90, years=3.4), Store()
    w.fill(s)
    m = load.market(s, cfg, w.days[-1], keep=w.syms, rows=5000)
    mornings = demo.mornings("2026-10-02", "2026-11-10")
    for now in mornings[:4]:
        Engine(s, cfg, now, demo.DemoGather(s), say=quiet, market=m).run()
    had = {r[0] for r in s.rows("SELECT sym FROM orders WHERE mode='short' AND side='buy'")}
    assert len(had) == 5 and had <= set(w.big())
    m.sp500 = None
    for now in mornings[4:]:
        Engine(s, cfg, now, demo.DemoGather(s), say=quiet, market=m).run()
    assert {r[0] for r in s.rows("SELECT sym FROM orders WHERE mode='short'")} == had
    assert any(e["kind"] == "list" and "S&P 500 companies" in e["text"] for e in s.get("events"))
    assert set(s.get("accounts")["short"]["halves"]["short"]["pos"]) == had


def packed(names, last="2026-12-04"):
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w:gz") as t:
        for name, text in (("us_stock/instruments/._all.txt", "junk"), ("us_stock/instruments/all.txt", "\n".join(f"{n}\t2018-01-02\t{last}" for n in names) + "\nGONE\t2018-01-02\t2026-05-01\n")):
            f = tarfile.TarInfo(name)
            f.size = len(text)
            t.addfile(f, io.BytesIO(text.encode()))
    return out.getvalue()


def test_the_list_comes_from_the_weekly_file(cfg, home):
    names, calls = [f"S{i}" for i in range(502)] + ["BRK.B"], []

    def web(q):
        calls.append(str(q.url))
        return httpx.Response(200, content=packed(names)) if "2026-12-04" in str(q.url) else httpx.Response(404)
    make = lambda: USData(cfg, client=httpx.Client(transport=httpx.MockTransport(web)), sleep=lambda x: None)
    day, got = make().members("2026-12-04")
    assert day == "2026-12-04" and len(got) == 503 and "BRK.B" in got and "GONE" not in got
    names[:] = names[:300]
    (home / "data/cache/usdata/us_stock-2026-12-04.tar").unlink()
    with pytest.raises(SourceError, match="300 names"):                              # half a list is no list
        make().members("2026-12-04")


def test_the_list_is_loaded_once_a_week(cfg, home):
    s, asked = Store(), []
    s.put("prices", [dict(sym="A", day="2026-12-11", o=1, h=1, l=1, c=1, v=1, vw=1, src="backup")])

    class Fake:
        label = "Backup"
        ready = lambda self: None

        def members(self, until):
            asked.append(str(until))
            return str(cal.add_days(until, -2)), ["A", "B"]                      # the file is often a few days old, and that is no reason to load it every day

    class Off(Fake):
        ready = lambda self: "off"
    for d in ("2026-12-04", "2026-12-07", "2026-12-10", "2026-12-11"):
        g = Gather(s, cfg, datetime.fromisoformat(d + "T06:15:00").replace(tzinfo=cal.ET), say=quiet)
        g.src = {"massive": Off(), "usdata": Fake()}
        g.labels = lambda: None
        g.prices(cal.as_date(d))
    assert asked == ["2026-12-04", "2026-12-11"] and s.get("sp500") == dict(day="2026-12-09", syms=["A", "B"], looked="2026-12-11")
    json.dumps(s.get("sp500"))
