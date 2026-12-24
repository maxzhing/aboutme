"""What goes into the two pages, what never does, and publishing."""
import base64
import gzip
import json
import re
import subprocess
from datetime import datetime

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from engine import appdata, cal, checks, config, page, publish, schedule
from engine.store import Store

NOW = datetime(2026, 12, 5, 8, 0, tzinfo=cal.ET)
PHRASE = "seven quiet foxes read the ledger"


def unlock(lock, phrase):
    b = base64.b64decode
    key = PBKDF2HMAC(hashes.SHA256(), 32, b(lock["salt"]), lock["rounds"]).derive(phrase.encode())
    return json.loads(gzip.decompress(AESGCM(key).decrypt(b(lock["iv"]), b(lock["data"]), None)))


def test_the_online_page_is_locked_and_the_local_one_works(cfg, home):
    d = appdata.build(Store(), cfg, NOW)
    files = page.build(d, PHRASE)
    local, online = (f.read_text() for f in files)
    data = json.loads(re.search(r'type="application/json">(.*?)</script>', online, re.S)[1])
    assert publish.is_locked(online) and not publish.is_locked(local) and data["lock"]["rounds"] >= 600_000
    assert PHRASE not in online and "practice_days\"" not in online and 'content="noindex' in online
    assert unlock(data["lock"], PHRASE)["status"]["state"] == "no_data"
    with pytest.raises(InvalidTag):
        unlock(data["lock"], PHRASE + "!")
    assert not re.search(r'(src|href|url\()\s*=?\s*["\']?https?://', online + local)
    again = json.loads(re.search(r'type="application/json">(.*?)</script>', page.build(d, PHRASE)[1].read_text(), re.S)[1])
    assert again["lock"]["iv"] != data["lock"]["iv"] and again["lock"]["salt"] == data["lock"]["salt"]


def test_the_page_knows_which_lists_are_out(cfg, home):
    s = Store()
    assert appdata.build(s, cfg, NOW)["decided"] == dict(week=None, month=None)
    s.set("last_week", "2026-12-05"), s.set("last_month", "2026-12-05")
    assert appdata.build(s, cfg, NOW)["decided"] == dict(week="2026-12-05", month="2026-12-05")


def test_without_a_passphrase_there_is_no_online_page(cfg, home):
    d = appdata.build(Store(), cfg, NOW)
    page.build(d, PHRASE)
    assert len(page.build(d)) == 1 and not (home / "out/index.html").exists()


def test_a_short_passphrase_is_refused(home, monkeypatch):
    monkeypatch.setenv("CARBON_PASSPHRASE", "short")
    assert publish.phrase() is None and "too short" in " ".join(publish.problems("a/b"))
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    assert publish.phrase() == PHRASE and not publish.problems("a/b") and publish.problems("nonsense")


def test_publishing_only_touches_a_repository_of_its_own(cfg, home, monkeypatch):
    bare, other = home / "page.git", home / "other"
    git = lambda *a, cwd=home: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
    git("init", "-q", "--bare", str(bare))
    assert "isn't there" in publish.push("a/b", str(bare))
    d = appdata.build(Store(), cfg, NOW)
    page.build(d, PHRASE)
    assert publish.push("a/b", str(bare)) is None and publish.push("a/b", str(bare)) is None
    assert set(git("ls-tree", "--name-only", "gh-pages", cwd=bare).split()) == set(publish.FILES) | {".nojekyll"}
    assert git("rev-list", "--count", "gh-pages", cwd=bare).strip() == "1"
    git("init", "-q", "--bare", str(home / "taken.git"))
    git("clone", "-q", str(home / "taken.git"), str(other))
    (other / "homework.txt").write_text("mine")
    git("checkout", "-q", "-b", "gh-pages", cwd=other), git("add", "-A", cwd=other), git("commit", "-q", "-m", "x", cwd=other), git("push", "-q", "origin", "gh-pages", cwd=other)
    assert "nothing was changed" in publish.push("a/b", str(home / "taken.git"))
    (home / "out/index.html").write_text((home / "out/carbon-copy.html").read_text())
    assert "locked page isn't there" in publish.push("a/b", str(bare))


def holds_a_real_key(text):
    """Looks for this computer's own keys. It answers yes or no, so a failing test can't print one."""
    f = config.ROOT / ".env"
    lines = f.read_text().splitlines() if f.exists() else []
    return any(len(v) >= 8 and v in text for v in (x.partition("=")[2].strip() for x in lines if not x.startswith("#")))


def test_no_secret_is_ever_in_git_or_in_a_page(cfg, home, monkeypatch):
    keys = {"MASSIVE_API_KEY": "mk-abcdef123456", "FINNHUB_API_KEY": "fk-abcdef123456", "FRED_API_KEY": "rk-abcdef123456", "X_BEARER_TOKEN": "xk-abcdef123456", "CONTACT_EMAIL": "me@private.example", "CARBON_PASSPHRASE": PHRASE}
    for k, v in keys.items():
        monkeypatch.setenv(k, v)
    s = Store()
    pages = "".join(f.read_text() for f in page.build(appdata.build(s, cfg, NOW), publish.phrase()))
    assert not [k for k, v in keys.items() if v in pages]
    root = config.ROOT
    files = subprocess.run(["git", "ls-files", "."], cwd=root, capture_output=True, text=True).stdout.splitlines()
    if not files:
        pytest.skip("not in git")
    assert ".env" not in files and not [f for f in files if f.startswith(("data/", "out/"))]
    ignored = subprocess.run(["git", "check-ignore", ".env", "data/x", "out/x"], cwd=root, capture_output=True, text=True).stdout.split()
    assert ignored == [".env", "data/x", "out/x"]
    for f in files:
        if f.endswith((".png", ".woff2", ".gz", ".bz2")):
            continue
        text = (root / f).read_text(errors="ignore") if (root / f).exists() else ""
        assert not holds_a_real_key(text), f"{f} holds something from .env"
        if not f.startswith(("tests/", "starter/")) and f != "SPEC.md":
            assert not re.search(r"(?i)(api[_-]?key|token|passphrase)\s*[=:]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']", text), f
    deny = json.loads((root / ".claude/settings.json").read_text())["permissions"]["deny"]
    assert "Read(./.env)" in deny


def order(**k):
    return dict(dict(id="x", mode="long", half="analysts", sym="EXMP", name="Example", side="buy", weight=.1, part=0.0, usd=2000, account=20000, ref=10.0, decided_at="t", data_day="2026-12-04", fill_day="2026-12-07",
                     why=["a"], worry=[], status="open", total=0.0, odds=[.3, .4, .3], facts=[]), **k)


def test_two_halves_that_disagree_make_one_ticket(cfg):
    buy, sell = order(id="b", half="rider", weight=.05), order(id="s", side="sell", weight=.05, part=1.0, total=.05)
    assert appdata.tickets([buy, sell], cfg) == []                                                      # a swap between the halves is nothing to copy
    t = appdata.tickets([dict(buy, weight=.05), order(id="c", weight=.10)], cfg)
    assert len(t) == 1 and t[0]["side"] == "buy" and abs(t[0]["w"] - .15) < 1e-9
    t = appdata.tickets([buy, dict(sell, weight=.10, total=.10)], cfg)
    assert t[0]["side"] == "sell" and abs(t[0]["part"] - .5) < 1e-9                                         # sell half of what I hold


def test_the_schedule_files_are_valid(home):
    import plistlib
    import xml.dom.minidom
    p = plistlib.loads(schedule.plist().encode())
    assert p["RunAtLoad"] and {x["Weekday"] for x in p["StartCalendarInterval"]} >= {2, 3, 4, 5} and p["ProgramArguments"][-2:] == ["run", "--quiet"]
    assert "OnCalendar=Tue..Sat 06:15 America/New_York" in schedule.systemd()[1] and "Persistent=true" in schedule.systemd()[1]
    x = schedule.task_xml()
    assert "<StartWhenAvailable>true" in x and xml.dom.minidom.parseString(x.replace('encoding="UTF-16"', ""))


def test_every_source_has_a_real_check(cfg, home):
    from engine.sources import EVERY
    assert {c.name for c in EVERY} == set(checks.probes(NOW)) == set(checks.LIMITS)


def test_commands(cfg, home, capsys, monkeypatch):
    from engine import cli
    assert cli.main(["status"]) == 0 and "never" in capsys.readouterr().out
    assert cli.main(["pause"]) == 0 and Store().get("paused")
    assert cli.main(["resume"]) == 0 and not Store().get("paused")
    assert cli.main(["resume", "rider"]) == 1 and cli.main(["publish"]) == 1
    with cli.OneAtATime():
        assert cli.main(["run", "--quiet"]) == 1 and "still working" in capsys.readouterr().out
