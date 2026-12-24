"""SQLite storage. Every row that a decision can use carries the time it became public."""
import json
import sqlite3

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS prices(sym TEXT, day TEXT, o REAL, h REAL, l REAL, c REAL, v REAL, vw REAL, src TEXT, PRIMARY KEY(sym, src, day)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS prices_day ON prices(day);
CREATE TABLE IF NOT EXISTS actions(sym TEXT, day TEXT, kind TEXT, value REAL, src TEXT, PRIMARY KEY(sym, day, kind)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS companies(sym TEXT PRIMARY KEY, cik INTEGER, name TEXT, type TEXT, sic INTEGER, sector TEXT, industry TEXT, joined TEXT, gone TEXT);
CREATE TABLE IF NOT EXISTS facts(cik INTEGER, concept TEXT, start TEXT, end TEXT, value REAL, filed TEXT, form TEXT, PRIMARY KEY(cik, concept, start, end, filed)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS filings(id TEXT PRIMARY KEY, cik INTEGER, form TEXT, items TEXT, public_at TEXT, url TEXT, text TEXT, read INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS filings_cik ON filings(cik, public_at);
CREATE TABLE IF NOT EXISTS insiders(id TEXT, cik INTEGER, person TEXT, officer INTEGER, code TEXT, plan INTEGER, usd REAL, public_at TEXT, PRIMARY KEY(id, person, code)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS people(kind TEXT, sym TEXT, person TEXT, public_at TEXT, place INTEGER, PRIMARY KEY(kind, sym, person, public_at)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS stories(id TEXT PRIMARY KEY, sym TEXT, public_at TEXT, source TEXT, kind TEXT, title TEXT, body TEXT, outlets INTEGER, event TEXT, about REAL, tone REAL, size REAL, fresh REAL, trust REAL, priced REAL, impulse REAL);
CREATE INDEX IF NOT EXISTS stories_sym ON stories(sym, public_at);
CREATE TABLE IF NOT EXISTS crowd(sym TEXT, day TEXT, posts INTEGER, authors INTEGER, mood REAL, copies REAL, src TEXT, PRIMARY KEY(sym, day, src)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS series(name TEXT, day TEXT, value REAL, public_at TEXT, PRIMARY KEY(name, day)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS links(sym TEXT, customer TEXT, share REAL, public_at TEXT, PRIMARY KEY(sym, customer, public_at)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS earnings(sym TEXT, day TEXT, eps REAL, estimate REAL, public_at TEXT, PRIMARY KEY(sym, day)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS shorts(sym TEXT, day TEXT, shares REAL, public_at TEXT, PRIMARY KEY(sym, day)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS themes(name TEXT, month TEXT, stage TEXT, evidence TEXT, PRIMARY KEY(name, month)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS predictions(day TEXT PRIMARY KEY, made_at TEXT, cutoff TEXT, late INTEGER, model TEXT, trust TEXT, blob BLOB);
CREATE TABLE IF NOT EXISTS grades(day TEXT, horizon INTEGER, graded_on TEXT, n INTEGER, late INTEGER, ic REAL, by_analyst TEXT, challenger REAL, calibration TEXT, PRIMARY KEY(day, horizon)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY, mode TEXT, sleeve TEXT, sym TEXT, side TEXT, decided_at TEXT, data_day TEXT, fill_day TEXT, status TEXT, price REAL, body TEXT);
CREATE TABLE IF NOT EXISTS marks(mode TEXT, day TEXT, body TEXT, PRIMARY KEY(mode, day)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS health(source TEXT PRIMARY KEY, status TEXT, last_ok TEXT, last_try TEXT, note TEXT, rows INTEGER);
CREATE TABLE IF NOT EXISTS spending(id INTEGER PRIMARY KEY, month TEXT, at TEXT, what TEXT, posts INTEGER, usd REAL);
CREATE TABLE IF NOT EXISTS research(id INTEGER PRIMARY KEY, at TEXT, idea TEXT, reason TEXT, t REAL, bar REAL, status TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS mistakes(order_id TEXT PRIMARY KEY, sym TEXT, tag TEXT, detail TEXT, at TEXT);
CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY, value TEXT);
"""


class Store:
    def __init__(self, path=None):
        self.path = path or config.data_dir("carbon.db")
        self.db = sqlite3.connect(self.path, timeout=60)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)

    def get(self, key, default=None):
        r = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(r[0]) if r else default

    def set(self, key, value):
        self.db.execute("INSERT INTO state VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                        (key, json.dumps(value, sort_keys=True)))

    def rows(self, sql, args=()):
        return self.db.execute(sql, args).fetchall()

    def dicts(self, sql, args=()):
        cur = self.db.execute(sql, args)
        names = [d[0] for d in cur.description]
        return [dict(zip(names, r)) for r in cur]

    def put(self, table, rows, replace=False):
        """Insert rows given as dicts. Existing history is kept unless replace is asked for."""
        rows = list(rows)
        if not rows:
            return 0
        cols = list(rows[0])
        sql = f"INSERT OR {'REPLACE' if replace else 'IGNORE'} INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})"
        before = self.db.total_changes
        self.db.executemany(sql, [[r.get(c) for c in cols] for r in rows])
        return self.db.total_changes - before

    def health(self, source, ok, note="", rows=0, at=""):
        old = self.db.execute("SELECT last_ok FROM health WHERE source=?", (source,)).fetchone()
        status = ok if isinstance(ok, str) else "ok" if ok else "down"
        self.db.execute("INSERT OR REPLACE INTO health VALUES(?,?,?,?,?,?)",
                        (source, status, at if status == "ok" else (old[0] if old else None), at, note[:300], rows))

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def close(self):
        self.db.close()
