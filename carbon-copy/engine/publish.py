"""`carbon publish`: puts the locked page on GitHub Pages, in a repository of its own. Only the locked files go up, and only when asked."""
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config

FILES = ("index.html", "version.json", "sw.js", "manifest.json", "icon.png", "robots.txt")
BRANCH = "gh-pages"
LEAST = 16                               # characters in the passphrase


def settings():
    f = config.data_dir("publish.json")
    return json.loads(f.read_text()) if f.exists() else {}


def remember(**kw):
    config.data_dir("publish.json").write_text(json.dumps({**settings(), **kw}))


def phrase():
    p = config.secret("CARBON_PASSPHRASE")
    return p if p and len(p) >= LEAST else None


def problems(repo):
    out = []
    p = config.secret("CARBON_PASSPHRASE")
    if not p:
        out.append("There is no passphrase yet. Write one after CARBON_PASSPHRASE= in .env. A sentence that only you know works best.")
    elif len(p) < LEAST:
        out.append(f"The passphrase is too short. Use at least {LEAST} characters, because anyone can download the locked page and try to guess it.")
    if not repo or not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        out.append("Say which repository to use, like this: carbon publish --repo your-name/carbon-page. Make it at https://github.com/new first, with nothing else in it.")
    if not shutil.which("git"):
        out.append("git isn't installed. Get it from https://git-scm.com")
    return out


def is_locked(page):
    """Never send a page whose data can be read."""
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', page, re.S)
    d = json.loads(m[1])
    return set(d) == {"lock"} and set(d["lock"]) == {"salt", "iv", "rounds", "data"} and d["lock"]["rounds"] >= 600_000


def push(repo, url=None):
    """Replaces the whole branch with one commit, so old copies don't pile up. Returns None, or what went wrong."""
    out = config.out_dir()
    if not (out / "index.html").exists() or not is_locked((out / "index.html").read_text()):
        return "The locked page isn't there. Run carbon run first."
    url = url or f"https://github.com/{repo}.git"

    def git(*a, cwd):
        r = subprocess.run(["git", "-c", "user.name=carbon-copy", "-c", "user.email=carbon-copy@localhost", "-c", "commit.gpgsign=false", *a], cwd=cwd, capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr).strip()
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        git("init", "-q", "-b", BRANCH, cwd=d)
        git("remote", "add", "origin", url, cwd=d)
        code, text = git("fetch", "-q", "--depth", "1", "origin", BRANCH, cwd=d)
        if code == 0:
            there = set(git("ls-tree", "-r", "--name-only", "FETCH_HEAD", cwd=d)[1].splitlines())
            if there - set(FILES) - {".nojekyll"}:
                return f"The {BRANCH} branch of {repo} holds other files, so nothing was changed. Use a repository of its own."
        elif "couldn't find remote ref" not in text.lower():
            return f"GitHub said no: {text.splitlines()[-1] if text else 'no answer'}"
        for f in FILES:
            shutil.copy(out / f, d / f)
        (d / ".nojekyll").write_text("")
        git("add", "-A", cwd=d)
        git("commit", "-q", "-m", "New page", cwd=d)
        code, text = git("push", "-q", "--force", "origin", BRANCH, cwd=d)
        return None if code == 0 else f"GitHub said no: {text.splitlines()[-1] if text else 'no answer'}"


def address(repo):
    who, name = repo.split("/")
    return f"https://{who.lower()}.github.io/" + ("" if name.lower() == f"{who.lower()}.github.io" else f"{name}/")
