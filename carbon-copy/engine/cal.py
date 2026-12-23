"""The New York Stock Exchange calendar: holidays, half days, and which mornings the machine decides on."""
from datetime import date, datetime, time, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
# Days the exchange closed for reasons no rule can predict.
SPECIAL = {date(2001, 9, 11), date(2001, 9, 12), date(2001, 9, 13), date(2001, 9, 14), date(2004, 6, 11), date(2007, 1, 2),
           date(2012, 10, 29), date(2012, 10, 30), date(2018, 12, 5), date(2025, 1, 9)}


def _nth(y, m, weekday, n):
    d = date(y, m, 1)
    d += timedelta((weekday - d.weekday()) % 7)
    return d + timedelta(7 * (n - 1))


def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    j = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * j) // 451
    x = h + j - 7 * m + 114
    return date(y, x // 31, x % 31 + 1)


@lru_cache
def holidays(y):
    def observed(d):
        return d - timedelta(1) if d.weekday() == 5 else d + timedelta(1) if d.weekday() == 6 else d
    memorial = date(y, 5, 31) - timedelta(date(y, 5, 31).weekday())
    out = {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - timedelta(2), memorial, observed(date(y, 7, 4)),
           _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), observed(date(y, 12, 25))}
    if date(y, 1, 1).weekday() != 5:            # when New Year's Day is a Saturday the exchange takes no day off
        out.add(observed(date(y, 1, 1)))
    if y >= 2022:
        out.add(observed(date(y, 6, 19)))
    return frozenset(out)


def as_date(d):
    return d if isinstance(d, date) and not isinstance(d, datetime) else date.fromisoformat(str(d)[:10])


def is_open(d):
    d = as_date(d)
    return d.weekday() < 5 and d not in holidays(d.year) and d not in SPECIAL


def next_day(d):
    d = as_date(d) + timedelta(1)
    while not is_open(d):
        d += timedelta(1)
    return d


def prev_day(d):
    d = as_date(d) - timedelta(1)
    while not is_open(d):
        d -= timedelta(1)
    return d


def add_days(d, n):
    for _ in range(abs(n)):
        d = next_day(d) if n > 0 else prev_day(d)
    return as_date(d)


def days_between(a, b):
    """Trading days after a, up to and including b."""
    a, b, n = as_date(a), as_date(b), 0
    while a < b:
        a += timedelta(1)
        n += is_open(a)
    return n


def range_days(a, b):
    a, b, out = as_date(a), as_date(b), []
    while a <= b:
        if is_open(a):
            out.append(a)
        a += timedelta(1)
    return out


def half_day(d):
    """1 PM closes: the day after Thanksgiving, Christmas Eve, and the day before Independence Day."""
    d = as_date(d)
    if not is_open(d):
        return False
    return (d == _nth(d.year, 11, 3, 4) + timedelta(1) or (d.month, d.day) == (12, 24)
            or (d.month, d.day) == (7, 3) and d.weekday() < 4)


def close_time(d):
    return time(13) if half_day(d) else time(16)


def now():
    return datetime.now(ET)


def last_unlocked(moment):
    """The newest trading day whose prices the free plan gives out. A day unlocks after midnight Eastern."""
    return prev_day(moment.astimezone(ET).date())


def fill_day(moment):
    """The first trading day that hasn't opened yet, so an order can never use a price from before it was written."""
    m = moment.astimezone(ET)
    return m.date() if is_open(m.date()) and m.time() < time(9, 30) else next_day(m.date())


def last_saturday(d):
    d = as_date(d)
    return d - timedelta((d.weekday() - 5) % 7)


def last_first_saturday(d):
    """The latest first-Saturday-of-the-month that is not after d."""
    s = last_saturday(d)
    while s.day > 7:
        s -= timedelta(7)
    return s
