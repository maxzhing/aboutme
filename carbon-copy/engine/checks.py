"""One small real call to each source, for `carbon setup` and `carbon status`."""
from datetime import timedelta

from . import cal, config
from .sources import EVERY, NotYet, SourceError, X
from .sources.sec import SECSearch

LIMITS = {"massive": "5 calls a minute, 2 years back", "usdata": "One file a day", "sec": "10 calls a second. We use 7", "finnhub": "60 calls a minute", "gdelt": "1 call every 5 seconds", "finra": "Free files", "congress": "New reports every night", "investors": "New reports every night",
          "fred": "120 calls a minute", "bluesky": "No paging without a login", "stocktwits": "Often blocks programs", "x": "Paid, $0.005 a post", "wikipedia": "Free", "hackernews": "Free", "arxiv": "1 call every 3 seconds", "usaspending": "Free"}
KEYS = [("MASSIVE_API_KEY", "Massive", "Prices for every US stock. The one key that really matters",
         ["Open https://massive.com and press Sign up. The free plan is called Stocks Basic", "Open https://massive.com/dashboard/keys", "Copy the key that is already there"]),
        ("FINNHUB_API_KEY", "Finnhub", "Company news and earnings dates", ["Open https://finnhub.io/register and make a free account", "The key is on the first page after you log in, at https://finnhub.io/dashboard"]),
        ("CONTACT_EMAIL", "The SEC", "Not a key. The SEC asks every program to say who runs it", ["Put any email address that you read. It is only sent to sec.gov"])]


def probes(now):
    d = cal.last_unlocked(now)
    week = d - timedelta(7)
    return {
        "massive": lambda s: f"{len(s.day(d)):,} stocks on {d}",
        "usdata": lambda s: f"{sum(1 for r in s.fetch(cal.add_days(d, -3), d)):,} prices, newest {max(r.about_date for r in s.fetch(cal.add_days(d, -6), d))}",
        "sec": lambda s: f"{sum(1 for _ in s.tickers()):,} companies. Full-text search: {SECSearch(s.cfg).count('quantum computing', week, d)['filings']} filings about quantum computing last week",
        "finnhub": lambda s: f"{len(list(s.news('AAPL', week, d)))} Apple stories in a week",
        "gdelt": lambda s: f"{len(list(s.news('AAPL', 'Apple', week)))} Apple stories",
        "fred": lambda s: f"{sum(1 for _ in s.fetch(d - timedelta(14)))} numbers in 2 weeks",
        "finra": lambda s: f"{sum(1 for _ in s.fetch(d - timedelta(45), d)):,} short counts",
        "congress": lambda s: f"{len({r.value['person'] for r in s.fetch(d - timedelta(90))})} members reported purchases in 90 days",
        "investors": lambda s: f"{len({r.value['person'] for r in s.fetch(d - timedelta(200))})} famous investors reported in 200 days",
        "bluesky": lambda s: f"{len(list(s.posts('NVDA')))} posts about NVDA",
        "stocktwits": lambda s: f"{len(list(s.posts('NVDA')))} posts about NVDA",
        "wikipedia": lambda s: f"{sum(n for _, n in s.views('Quantum_computing', (d - timedelta(70)).replace(day=1), d)):,} views of 'Quantum computing' in 2 months",
        "hackernews": lambda s: f"{s.count('quantum computing', d - timedelta(30), d)} posts in a month",
        "arxiv": lambda s: f"{s.count('quantum computing', d - timedelta(30), d)} papers in a month",
        "usaspending": lambda s: f"${s.dollars(['quantum computing'], d - timedelta(365), d):,.0f} in contracts in a year",
        "x": lambda s: "Ready. It isn't tested, because each post costs money"}


def check(cfg, store, now, say=print, only=None):
    """[(name, status, what it said, limit)] for every source. Slow answers don't stop the others."""
    out, ask = [], probes(now)
    for cls in EVERY:
        if only and cls.name not in only:
            continue
        s = cls(cfg, store=store) if cls is X else cls(cfg)
        why = s.ready()
        if why:
            status, text = "off", why
        else:
            get, s.get = s.get, None
            s.get = lambda *a, _g=get, **k: _g(*a, **{**k, "tries": 1})          # a check doesn't wait around
            try:
                status, text = "works", ask[cls.name](s)
            except NotYet as e:
                status, text = "waiting", str(e)
            except SourceError as e:
                status, text = "down", str(e)
            except Exception as e:                                  # an odd answer must not end the check
                status, text = "down", f"It sent something unexpected ({type(e).__name__})"
        out.append((s.label, status, text, LIMITS.get(cls.name, "")))
        say(f"  {s.label:<30} {status:<8} {text}")
    return out


def missing_keys():
    return [k for k in KEYS if not config.secret(k[0])]
