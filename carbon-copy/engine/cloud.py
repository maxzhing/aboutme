"""Lets StockPrediction live on GitHub's free computers. Each morning starts on an empty machine, so its memory is kept in the private repository:
the database as a file on a release called "state", and every ledger file on a branch called "record", where files are only ever added."""
import base64
import gzip
import json
import os
import shutil
import sqlite3
import subprocess
import tarfile
import tempfile
import time
import zlib
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

from . import config, history, ledger, model, publish, tour

TAG, RECORD, WORKS = "state", "record", "works"
KEEP = dict(newest=7, weeks=5, months=12)                            # which saved memories stay
SKIP = ("cache", "demo", "app_check", "logs", "models/finbert", "ledger", "run.lock", "carbon.db", "carbon.db-wal", "carbon.db-shm")      # can be loaded again, or packed another way
VERCEL = "https://api.vercel.com"


class CloudError(RuntimeError):
    pass


class Damaged(CloudError):
    pass


def repo():
    r = os.environ.get("GITHUB_REPOSITORY")
    if not r:
        raise CloudError("This command is for GitHub's computers. On your own computer, use carbon run.")
    return r


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True)
    return r.returncode, r.stdout, (r.stderr or r.stdout).strip()


def must(*args):
    code, out, err = gh(*args)
    if code:
        raise CloudError(f"GitHub said no: {err.splitlines()[-1] if err else 'no answer'}")
    return out


def git(*args, cwd):
    r = subprocess.run(["git", "-c", "user.name=carbon-copy", "-c", "user.email=carbon-copy@localhost", "-c", "commit.gpgsign=false", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential", *args],
                       cwd=cwd, capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip()


def address():
    return os.environ.get("CARBON_RECORD_URL") or f"https://github.com/{repo()}.git"


# ---- the record: ledger files that are never changed ----------------------------------------------------------
def get_record(d):
    """The record branch in folder d. Returns its ledger files, or None if there is no record yet. Any other failure stops the run."""
    git("init", "-q", "-b", RECORD, cwd=d)
    git("remote", "add", "origin", address(), cwd=d)
    code, text = git("fetch", "-q", "--depth", "1", "origin", RECORD, cwd=d)
    if code:
        if "couldn't find remote ref" in text.lower():
            return None
        raise CloudError(f"The permanent record couldn't be read: {text.splitlines()[-1] if text else 'no answer'}")
    code, text = git("checkout", "-q", "-B", RECORD, "FETCH_HEAD", cwd=d)
    if code:
        raise CloudError("The permanent record couldn't be read")
    return {f.name: f for f in sorted(Path(d).glob("*.json.gz"))}


def compare(kept):
    """Every file in the record must be here too, byte for byte."""
    mine = {f.name: f for f in ledger.files()}
    for name, f in (kept or {}).items():
        if name not in mine:
            raise CloudError(f"The saved memory is older than the permanent record ({name} is missing), so nothing was run")
        if mine[name].read_bytes() != f.read_bytes():
            raise CloudError(f"{name} doesn't match the permanent record, so nothing was run")
    return [f for n, f in mine.items() if n not in (kept or {})]


# ---- the memory -----------------------------------------------------------------------------------------------
def pack(path):
    data = config.data_dir()
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "carbon.db"
        a, b = sqlite3.connect(data / "carbon.db"), sqlite3.connect(copy)
        with b:
            a.backup(b)                                              # a clean copy, even if the last run was cut off
        a.close(), b.close()

        def keep(t):
            n = t.name.removeprefix("data/")
            return None if any(n == s or n.startswith(s + "/") for s in SKIP) or t.issym() or t.islnk() else t
        with tarfile.open(path, "w:gz", compresslevel=4) as z:
            z.add(copy, "data/carbon.db")
            z.add(ledger.folder(), "data/ledger")
            for f in sorted(data.iterdir()):
                z.add(f, f"data/{f.name}", filter=keep)


def unpack(path):
    """Into an empty folder first, and moved only when it's whole and healthy."""
    data = config.data_dir()
    with tempfile.TemporaryDirectory(dir=config.home()) as tmp:
        new = Path(tmp) / "data"
        try:
            with tarfile.open(path) as z:
                z.extractall(tmp, filter="data")
            db = sqlite3.connect(new / "carbon.db")
            good = db.execute("PRAGMA quick_check").fetchone()[0]
            db.close()
        except (tarfile.TarError, gzip.BadGzipFile, EOFError, zlib.error, sqlite3.DatabaseError) as e:
            good = type(e).__name__
        if good != "ok":
            raise Damaged("The saved memory is damaged")
        shutil.copytree(new, data, dirs_exist_ok=True)


def saved():
    """Saved memories, newest first. None means that nothing was ever saved."""
    code, out, err = gh("api", f"repos/{repo()}/releases/tags/{TAG}")
    if code:
        if "HTTP 404" in err:
            return None
        raise CloudError(f"The saved memory couldn't be looked up: {err.splitlines()[-1] if err else 'no answer'}")
    out = json.loads(out)
    return sorted((x["name"] for x in out["assets"] if x["state"] == "uploaded" and x["name"].startswith("state-")), reverse=True)


def rotation(names):
    """Which saved memories stay: the newest 7, the last one of each of the newest 5 weeks, and the last one of each of the newest 12 months."""
    names = sorted(names, reverse=True)
    stay = set(names[:KEEP["newest"]])
    for n, part in ((KEEP["weeks"], lambda d: d.isocalendar()[:2]), (KEEP["months"], lambda d: (d.year, d.month))):
        last = {}
        for x in names:
            last.setdefault(part(date.fromisoformat(x[6:16])), x)
        stay |= set(list(last.values())[:n])
    return stay


def start(say=print):
    """Bring back yesterday's memory. It only starts from nothing if there has never been anything."""
    if json.loads(must("api", f"repos/{repo()}")).get("private") is not True:
        raise CloudError("This repository is public. The prices may only be seen by you, so make the repository private first.")
    if (config.data_dir() / "carbon.db").exists():
        raise CloudError("There is already a memory on this computer, so nothing was replaced")
    names = saved()
    with tempfile.TemporaryDirectory() as tmp:
        kept = get_record(tmp)
        if not names:
            if kept:
                raise CloudError("There is a permanent record but no saved memory. Nothing was run, because starting over would break the record.")
            say("Nothing saved yet, so this is the first run. It can take a few hours.")
        else:
            for n in names:
                with tempfile.TemporaryDirectory() as t:
                    must("release", "download", TAG, "--repo", repo(), "--pattern", n, "--dir", t)
                    try:
                        unpack(Path(t) / n)
                        break
                    except Damaged:
                        say(f"The memory from {n[6:16]} is damaged, so the copy before it is used.")
            else:
                raise CloudError("Every saved memory is damaged, so nothing was run")
            compare(kept)
            bad = ledger.verify(_store())
            if bad:
                raise CloudError("The permanent record doesn't add up, so nothing was run: " + "; ".join(bad[:3]))
            hours()
            say(f"Memory from {n[6:16]} is back, with {len(ledger.files())} ledger files.")
    why = model.download(say)
    if why:
        say(f"{why}. A simple word list judges the tone today.")
    if not (history.ready() and all(os.path.exists(os.path.join(history.folder(), f)) for f in ("eq.bz2", "vix.csv"))):
        say("Loading old prices and the list of industries, once")
        history.prepare()


def hours(up=False):
    """The points of the hourly graph. They're part of the memory, but a visit that trades nothing doesn't save that, so the newest points travel on their own."""
    from . import daytime
    f = daytime.hours_file()
    if up:
        must("release", "upload", TAG, str(f), "--repo", repo(), "--clobber")
        return
    with tempfile.TemporaryDirectory() as t:
        gh("release", "download", TAG, "--repo", repo(), "--pattern", f.name, "--pattern", "today.json", "--dir", t)            # nothing there yet is fine: the memory has its own copy
        days = daytime.merge(daytime.merge(daytime.first_day(Path(t) / "today.json", config.load()["account"]["practice_start"]), daytime.hours()), daytime.hours(Path(t) / f.name))
    if days:
        f.write_text(json.dumps(dict(days=days)))


def _store():
    from .store import Store
    return Store()


def save(say=print, now=None):
    """The new memory goes up first, and the ledger files after it. If something breaks in between, nothing is lost."""
    s = _store()
    ledger.recover(s)
    bad = ledger.verify(s)
    s.db.close()
    if bad:
        raise CloudError("The permanent record doesn't add up, so nothing was saved: " + "; ".join(bad[:3]))
    now = now or datetime.now(timezone.utc)
    names = saved()
    if names is None:
        must("release", "create", TAG, "--repo", repo(), "--title", "The AI's memory", "--notes", "Saved after every run. Don't delete it: the AI can't go on without it.", "--latest=false")
    with tempfile.TemporaryDirectory() as tmp:
        kept = get_record(tmp)
        new = compare(kept)
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / f"state-{now:%Y-%m-%d-%H%M%S}.tar.gz"
            pack(f)
            if f.stat().st_size > 1.9e9:
                raise CloudError("The memory has grown past GitHub's limit of 2 GB for one file")
            must("release", "upload", TAG, str(f), "--repo", repo())
            size, mine = f.stat().st_size, f.name
        if new:
            for x in new:
                shutil.copy(x, Path(tmp) / x.name)
            git("add", "-A", cwd=tmp)
            code, text = git("commit", "-q", "-m", f"Ledger up to {new[-1].name[:17]}", cwd=tmp)
            if code == 0:
                code, text = git("push", "-q", "origin", RECORD, cwd=tmp)
            if code:
                raise CloudError(f"The memory is saved, but the permanent record wasn't updated: {text.splitlines()[-1] if text else 'no answer'}")
    stay = rotation([*(names or []), mine])
    for old in set(names or []) - stay:
        gh("release", "delete-asset", TAG, old, "--repo", repo(), "--yes")
    say(f"Saved: {size / 1e6:.0f} MB, and {len(new)} new ledger file(s). {len(stay)} copies are kept.")


def good_copy(say=print):
    """A permanent copy of every version of the program whose page went online without a mistake: a tag on GitHub. They are only ever added.
    A copy that can't be made is said out loud, but never stops the run."""
    sha = os.environ.get("GITHUB_SHA")
    if not sha:
        return None
    day = subprocess.run(["git", "log", "-1", "--format=%cs", sha], capture_output=True, text=True).stdout.strip()
    name = f"{WORKS}-{day or 'version'}-{sha[:7]}"
    code, _, err = gh("api", f"repos/{repo()}/git/refs", "-X", "POST", "-f", f"ref=refs/tags/{name}", "-f", f"sha={sha}")
    if code and "already exists" not in err:
        say(f"This version works, but no backup copy of it could be made: {err.splitlines()[-1] if err else 'no answer'}")
        return None
    if not code:
        say(f"This version works, so it got its own backup copy: {name}")
    return name


# ---- the page ----------------------------------------------------------------------------------------------------
def page(say=print, client=None, wait=time.sleep):
    """Put the locked page on Vercel. Only the locked files are ever sent."""
    token = config.secret("VERCEL_TOKEN")
    if not token:
        say("The page isn't online, because VERCEL_TOKEN isn't set.")
        return None
    if not publish.phrase():
        raise CloudError(f"The page needs a CARBON_PASSPHRASE of at least {publish.LEAST} characters")
    out = config.out_dir()
    if not (out / "index.html").exists():
        say("There is no page yet.")
        return None
    if not publish.is_locked((out / "index.html").read_text()):
        raise CloudError("The page isn't locked, so it wasn't sent")
    look = tour.walk(out / "carbon-copy.html") if (out / "carbon-copy.html").exists() else None
    if look is None:
        say("No browser here to try the page with, so it goes online untried.")
    elif look[0]:
        raise CloudError("The new page has a mistake, so the page from before stays online. What broke: " + "; ".join(look[0][:6]))
    else:
        say(f"Tried the page in a real browser first: {look[1]} steps, nothing broke.")
    if not token.isascii() or not token.isprintable() or " " in token:
        raise CloudError("VERCEL_TOKEN has spaces or odd characters in it. Copy only the token itself, and save it again.")
    c = client or httpx.Client(timeout=120)

    def ask(method, path, **kw):
        try:
            r = c.request(method, VERCEL + path, headers={"Authorization": f"Bearer {token}"}, **kw)
        except httpx.HTTPError as e:
            raise CloudError(f"Vercel didn't answer ({type(e).__name__})") from None
        if r.status_code >= 400:
            try:
                why = r.json()["error"]["message"]
            except (ValueError, KeyError, TypeError):
                why = f"HTTP {r.status_code}"
            raise CloudError(f"Vercel said no: {why}")
        return r.json()
    files = [dict(file=f, data=base64.b64encode((out / f).read_bytes()).decode(), encoding="base64") for f in publish.FILES]
    project = os.environ.get("VERCEL_PROJECT") or "stockprediction"
    x = ask("POST", "/v13/deployments", params=dict(skipAutoDetectionConfirmation="1"),
            json=dict(name=project, target="production", files=files, projectSettings=dict(framework=None, buildCommand=None, installCommand=None, outputDirectory=None)))
    for _ in range(60):
        if x.get("readyState") in ("READY", "ERROR", "CANCELED"):
            break
        wait(3)
        x = ask("GET", f"/v13/deployments/{x['id']}")
    if x.get("readyState") != "READY":
        raise CloudError("Vercel couldn't put the page online")
    for _ in range(10):                                               # the public address is attached a moment after the page is ready
        if x.get("aliasAssigned"):
            break
        wait(3)
        x = ask("GET", f"/v13/deployments/{x['id']}")
    try:
        mine = [d["name"] for d in ask("GET", f"/v9/projects/{project}/domains").get("domains") or [] if d.get("verified", True) and not d.get("redirect")]
    except CloudError:                                                # the list only helps to pick the right address
        mine = []
    names = sorted(set(mine or x.get("alias") or [x["url"]]), key=lambda n: (len(n), n))
    want, state = (out / "index.html").read_bytes(), {}

    def visit(n):                                                     # the way a phone would open it, without the token
        try:
            r = c.get("https://" + n, follow_redirects=True)
        except httpx.HTTPError:
            return "shut"
        return "shut" if r.status_code != 200 or '{"lock"' not in r.text.replace(" ", "") else "new" if r.content == want else "old"
    for k in range(6):
        state = {n: visit(n) for n in names}
        if "new" in state.values():
            break
        wait(5)
    best = next((n for how in ("new", "old") for n in names if state[n] == how), names[0])
    url = "https://" + best
    say(f"The locked page is at {url}")
    if state[best] == "old":
        say("It opens, but it still shows the page from before. That usually passes within a few minutes.")
    elif state[best] == "shut":
        say("It doesn't open for a visitor yet. If that stays so, open the project on vercel.com, then Settings, Deployment Protection, and switch off Vercel Authentication.")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"The locked page is at {url}\n")
    if look and state[best] != "shut":
        good_copy(say)
    if (out / "carbon-copy.html").exists():
        from . import letter
        letter.post(out / "carbon-copy.html", url, say)               # last of all, so that a mistake in it can't keep the page or the backup copy away
    return url
