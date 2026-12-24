"""A ticker can go from one company to another. The old company's prices must never count for the new one."""
import numpy as np
import pytest

from engine import demo, load
from engine.store import Store


def table(*lines):
    return np.array(lines, float).T


def test_when_a_history_starts_over():
    nan, day = np.nan, np.arange(30.) / 10
    calm = 20 + day
    back = np.r_[calm[:10], [nan] * 5, 150 + day[15:]]                    # silent for 5 days, then somebody else's price
    short = np.r_[calm[:10], [nan] * 4, calm[14:]]                        # 4 days is a trading halt
    jump = np.r_[calm[:12], calm[12:] * 9]                                # 9 times the price from one day to the next, and no split explains it
    good = np.r_[calm[:12], calm[12:] * 5]                                # a wild day of a real company
    crash = np.r_[calm[:12], calm[12:] / 20]                              # falling 95% happens, and it can't make a stock look strong
    twice = np.r_[calm[:5], [nan] * 6, calm[11:20], [nan] * 6, calm[26:]]
    late = np.r_[[nan] * 20, calm[20:]]                                   # a new company without anything before it
    got = load.new_owner(table(calm, back, short, jump, good, crash, twice, late, calm, calm), 5, 8)
    assert list(got) == [0, 15, 0, 12, 0, 0, 26, 0, 0, 0]


def test_a_source_that_was_down_is_no_new_company():
    calm = 20 + np.arange(30.) / 10
    x = table(*[calm] * 10)
    x[10:18, 2:] = np.nan                                                 # for 8 days only two stocks had prices, from the backup
    assert not load.new_owner(x, 5, 8).any()
    x[18:24, 5] = np.nan                                                  # the 6 days after that count, because everyone else is back
    assert list(np.where(load.new_owner(x, 5, 8))[0]) == [5]


@pytest.fixture
def filled(cfg, home):
    """The made-up world, where NEW gets the ticker of a stock that stopped trading 150 days before the end."""
    w, s = demo.World(n=90, years=3.4), Store()
    w.fill(s)
    return w, s


def test_the_new_company_waits_for_its_own_year(cfg, filled):
    w, s = filled
    a, days = w.syms[7], w.days
    s.db.execute("DELETE FROM prices WHERE sym=? AND day>? AND day<?", (a, days[-160], days[-150]))
    s.db.execute("UPDATE prices SET o=o*7, h=h*7, l=l*7, c=c*7, vw=vw*7 WHERE sym=? AND day>=?", (a, days[-150]))
    m = load.market(s, cfg, days[-1], keep=w.syms)
    i, v = m.at[a], m.as_of(len(m.days) - 1)
    assert m.days[np.where(np.isfinite(m.c[:, i]))[0][0]] == days[-150]
    assert not v.eligible(cfg)[i] and v.eligible(cfg).sum() > 50 and np.isnan(v.move(252)[i])
    k = m.px_syms.index(a)
    old = s.rows("SELECT c FROM prices WHERE sym=? AND day=?", (a, days[-200]))[0][0]
    assert m.px_close[list(m.days).index(days[-200]), k] == old                      # the money code still sees every price that was really paid


def test_the_backup_knows_the_older_prices(cfg, filled):
    """A company that only changed its ticker keeps its history, when the backup file has it."""
    w, s = filled
    a, b, days = w.syms[7], w.syms[8], w.days
    mine = s.rows("SELECT day, c, vw, v FROM prices WHERE sym=? ORDER BY day", (b,))
    s.db.execute("DELETE FROM prices WHERE sym=? AND day>?", (a, days[-160]))
    s.put("prices", [dict(sym=a, day=d, o=c, h=c, l=c, c=c, v=v, vw=vw, src="massive") for d, c, vw, v in mine if d >= days[-150]])
    s.put("prices", [dict(sym=a, day=d, o=c / 2, h=c / 2, l=c / 2, c=c / 2, v=v * 2, vw=vw / 2, src="backup") for d, c, vw, v in mine])
    m = load.market(s, cfg, days[-1], keep=w.syms)
    i, j, v = m.at[a], m.at[b], m.as_of(len(m.days) - 1)
    raw = dict((d, c) for d, c, *_ in mine)
    t = np.array([list(m.days).index(d) for d in (days[-300], days[-151], days[-150], days[-1])])
    assert np.allclose(m.c[t, i] / m.c[t[-1], i], [raw[m.days[q]] / raw[days[-1]] for q in t]) and v.eligible(cfg)[i] == v.eligible(cfg)[j]
    old = s.rows("SELECT c FROM prices WHERE sym=? AND day=? AND src!='backup'", (a, days[-300]))[0][0]
    assert m.px_close[t[0], m.px_syms.index(a)] == old != raw[days[-300]] / 2          # and the prices really paid stay the ones of that day
