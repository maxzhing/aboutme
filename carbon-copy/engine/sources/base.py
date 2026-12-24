"""What every source shares: waiting between calls, retries, a cache, and one shape for rows.

A row is Row(kind, key, value, about_date, public_at). `value` is a dictionary with the numbers or text."""
import gzip
import hashlib
import json
import time
from collections import namedtuple

import httpx

from .. import config

Row = namedtuple("Row", "kind key value about_date public_at")


class SourceError(RuntimeError):
    pass


class NotYet(SourceError):
    """The data isn't out yet. That is normal and not a fault."""


class Down(SourceError):
    """No answer at all, which is different from "there is no such file"."""


class Source:
    name = ""
    label = ""                    # shown in the app
    used_for = ""
    key = None                    # name of the key in .env, if it needs one
    agent = "carbon-copy/1.0 (personal research)"

    def __init__(self, cfg, client=None, sleep=time.sleep, clock=time.monotonic):
        self.cfg = cfg
        self.client = client or httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": self.agent})
        self.gap = cfg["sources"].get(self.name, 1.0)
        self.sleep, self.clock, self.last = sleep, clock, -1e9
        self.calls, self.dead = 0, 0

    def ready(self):
        """None if it can run, or the reason why it can't."""
        if self.key and not config.secret(self.key):
            return f"No key yet. Put {self.key} in .env"
        return None

    def headers(self):
        return {}

    def get(self, url, params=None, cache=None, raw=False, method="GET", body=None, tries=4):
        """One polite call. `cache` is a file name to keep the answer under for good."""
        path = config.data_dir("cache", self.name) / (cache + ".gz") if cache else None
        if path and path.exists():
            data = gzip.decompress(path.read_bytes())
            return data if raw else json.loads(data)
        if self.dead >= 2:                                 # it failed twice in a row, so don't wait for it again this run
            raise Down(f"{self.label} didn't answer")
        err = None
        for k in range(tries):
            wait = self.gap - (self.clock() - self.last)
            if wait > 0:
                self.sleep(wait)
            self.last = self.clock()
            self.calls += 1
            try:
                r = self.client.request(method, url, params=params, json=body, headers=self.headers())
            except httpx.HTTPError as e:
                err = f"{type(e).__name__}"
            else:
                if r.status_code < 500 and r.status_code != 429:
                    self.dead = 0
                if r.status_code == 200:
                    if path:
                        path.write_bytes(gzip.compress(r.content, mtime=0))
                    if raw:
                        return r.content
                    try:
                        return r.json()
                    except ValueError:
                        raise SourceError(f"{self.label} answered with something that isn't JSON")
                err = f"HTTP {r.status_code}"
                if r.status_code in (401, 403, 404) or r.status_code == 400:
                    raise self.refused(r)
            if k + 1 < tries:
                self.sleep(min(60, 2 ** k * max(1.0, self.gap)))
        self.dead += 1
        raise Down(f"{self.label} didn't answer: {err}")

    def refused(self, r):
        # The address may hold a key, so it never goes into the message.
        return SourceError(f"{self.label} said no: HTTP {r.status_code}")

    def fetch(self, since):
        raise NotImplementedError


def cache_name(*parts):
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:24]


def save(store, rows):
    """Put rows into the right table. Prices and facts that exist are never overwritten. Returns how many were new."""
    by = {}
    for r in rows:
        by.setdefault(r.kind, []).append(r)
    n = 0
    for kind, rs in by.items():
        if kind == "price":
            n += store.put("prices", [dict(sym=r.key, day=r.about_date, **r.value) for r in rs])
        elif kind == "action":
            n += store.put("actions", [dict(sym=r.key, day=r.about_date, **r.value) for r in rs])
        elif kind == "company":
            for r in rs:
                old = store.dicts("SELECT * FROM companies WHERE sym=?", (r.key,))
                new = {**(old[0] if old else dict(sym=r.key, cik=None, name=None, type=None, sic=None, sector=None, industry=None, joined=None, gone=None)),
                       **{k: v for k, v in r.value.items() if v is not None}}
                n += store.put("companies", [new], replace=True)
        elif kind == "fact":
            n += store.put("facts", [dict(cik=r.key, **r.value, filed=r.public_at) for r in rs])
        elif kind == "filing":
            n += store.put("filings", [dict(id=r.value["id"], cik=r.key, form=r.value["form"], items=r.value.get("items", ""), public_at=r.public_at,
                                            url=r.value.get("url"), text=r.value.get("text"), read=r.value.get("read", 0)) for r in rs])
        elif kind == "insider":
            n += store.put("insiders", [dict(cik=r.key, **r.value, public_at=r.public_at) for r in rs])
        elif kind == "person":
            n += store.put("people", [dict(sym=r.key, **r.value, public_at=r.public_at) for r in rs])
        elif kind == "series":
            n += store.put("series", [dict(name=r.key, day=r.about_date, value=r.value["value"], public_at=r.public_at) for r in rs], replace=True)
        elif kind == "short":
            n += store.put("shorts", [dict(sym=r.key, day=r.about_date, shares=r.value["shares"], public_at=r.public_at) for r in rs])
        elif kind == "earnings":
            n += store.put("earnings", [dict(sym=r.key, day=r.about_date, eps=r.value.get("eps"), estimate=r.value.get("estimate"), public_at=r.public_at) for r in rs])
        elif kind == "crowd":
            n += store.put("crowd", [dict(sym=r.key, day=r.about_date, **r.value) for r in rs], replace=True)
        else:
            raise ValueError(f"no table for {kind}")
    return n
