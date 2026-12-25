"""The memory between two mornings on GitHub's computers, with a stand-in for GitHub and Vercel."""
import base64
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone

import httpx
import pytest

from engine import appdata, cal, cloud, config, ledger, letter, page
from engine.store import Store

PHRASE = "seven quiet foxes read the ledger"
GH = f'''#!{sys.executable}
import json, os, shutil, sys
from pathlib import Path
a, d = sys.argv[1:], Path(os.environ["FAKE_GH"])
if (d / "down").exists(): sys.exit("error connecting to api.github.com")
rel = d / "release"
if a[0] == "api":
    if a[1].endswith("/tags/state"):
        if not rel.exists(): sys.exit("gh: Not Found (HTTP 404)")
        print(json.dumps(dict(assets=[dict(name=f.name, state="uploaded") for f in rel.iterdir()])))
    else: print(json.dumps(dict(private=not (d / "public").exists())))
elif a[1] == "create": rel.mkdir()
elif a[1] == "upload":
    if (d / "full").exists(): sys.exit("upload failed")
    shutil.copy(a[3], rel)
elif a[1] == "download":                                             # every pattern that exists, and an error only if none does
    got = [rel / a[i + 1] for i, x in enumerate(a) if x == "--pattern" and (rel / a[i + 1]).exists()]
    if not got: sys.exit("no assets match the file pattern")
    for f in got: shutil.copy(f, a[a.index("--dir") + 1])
elif a[1] == "delete-asset": (rel / a[3]).unlink()
'''


@pytest.fixture
def github(tmp_path, home, monkeypatch):
    d = tmp_path / "gh"
    d.mkdir()
    (d / "gh").write_text(GH)
    (d / "gh").chmod(0o755)
    subprocess.run(["git", "init", "-q", "--bare", str(d / "repo.git")], check=True)
    for k, v in dict(PATH=f"{d}:{os.environ['PATH']}", FAKE_GH=str(d), GITHUB_REPOSITORY="me/home", CARBON_RECORD_URL=str(d / "repo.git")).items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(cloud.model, "download", lambda say: None)
    monkeypatch.setattr(cloud.history, "ready", lambda: True)
    monkeypatch.setattr(cloud.history, "prepare", lambda: None)
    return d


def morning(monkeypatch, tmp_path, n, work=True):
    """A new empty computer: get the memory, work, save it."""
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / f"day{n}"))
    cloud.start(lambda *a: None)
    s = Store()
    if work:
        s.set("days", s.get("days", []) + [n])
        ledger.append(s, f"2026-12-{n:02}", dict(n=n))
    s.db.close()
    cloud.save(lambda *a: None, datetime(2026, 12, n, 11, tzinfo=timezone.utc))


def record(d):
    return subprocess.run(["git", "ls-tree", "--name-only", "record"], cwd=d / "repo.git", capture_output=True, text=True).stdout.split()


def test_the_memory_survives_from_morning_to_morning(github, tmp_path, monkeypatch):
    for n in range(1, 11):
        morning(monkeypatch, tmp_path, n)
    s = Store()
    assert s.get("days") == list(range(1, 11)) and not ledger.verify(s) and len(ledger.files()) == 10
    assert record(github) == [f.name for f in ledger.files()]
    left = sorted(f.name[6:16] for f in (github / "release").iterdir())
    assert left == ["2026-12-04", "2026-12-05", "2026-12-06", "2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10"]
    morning(monkeypatch, tmp_path, 11, work=False)
    assert len(record(github)) == 10


def test_the_hourly_graph_travels_on_its_own_and_is_never_lost(github, tmp_path, monkeypatch):
    from engine import daytime
    day = lambda d, *at: dict(day=d, length=390, points=[dict(at=x) for x in at])
    write = lambda *days: daytime.hours_file().write_text(json.dumps(dict(days=list(days))))
    morning(monkeypatch, tmp_path, 1)
    write(day("2026-12-01", "a", "b"))
    cloud.save(lambda *a: None, datetime(2026, 12, 1, 12, tzinfo=timezone.utc))
    write(day("2026-12-01", "a", "b"), day("2026-12-02", "c"))
    cloud.hours(up=True)
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "later"))
    cloud.start(lambda *a: None)
    assert daytime.hours() == [day("2026-12-01", "a", "b"), day("2026-12-02", "c")] and all(n.startswith("state-") for n in cloud.saved())
    (github / "release" / "hours.json").unlink()                                                    # even without it, the memory still knows every day before the last save
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "again"))
    cloud.start(lambda *a: None)
    assert daytime.hours() == [day("2026-12-01", "a", "b")]
    (github / "release" / "today.json").write_text(json.dumps(dict(day="2026-12-23", points=[dict(m=383, closed=False, long=[53.99, 80.04]), dict(m=390, closed=True, long=[56.33, 87.23])])))
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "old file"))
    cloud.start(lambda *a: None)
    x = daytime.hours()[-1]
    assert x["rough"] and [p["at"][11:] for p in x["points"]] == ["15:53", "16:47"] and x["points"][1]["long"] == dict(v=20056.33, b=20087.23, c=56.33, f=87.23, miss=0, did=[])


def test_what_is_saved(github, tmp_path, monkeypatch):
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "x"))
    Store().set("a", 1)
    (config.data_dir("cache", "massive") / "big").write_text("x")
    config.data_dir("page_salt.bin").write_bytes(b"salt")
    config.data_dir("models", "brain.json").write_text("{}")
    config.data_dir("models", "finbert", "m.onnx").write_text("x")
    cloud.save(lambda *a: None)
    import tarfile
    f = next((github / "release").iterdir())
    files = {t.name for t in tarfile.open(f) if t.isfile()}
    assert files == {"data/carbon.db", "data/page_salt.bin", "data/models/brain.json"}


def test_it_never_starts_over_by_accident(github, tmp_path, monkeypatch):
    morning(monkeypatch, tmp_path, 1), morning(monkeypatch, tmp_path, 2)
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "new"))
    (github / "down").touch()
    with pytest.raises(cloud.CloudError):
        cloud.start()
    (github / "down").unlink()
    newest = max((github / "release").iterdir())
    shutil.move(newest, github / "kept")
    with pytest.raises(cloud.CloudError, match="older than the permanent record"):
        cloud.start()
    shutil.rmtree(github / "release")
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "new2"))
    with pytest.raises(cloud.CloudError, match="starting over would break the record"):
        cloud.start()
    monkeypatch.setenv("CARBON_RECORD_URL", str(github / "nowhere.git"))
    with pytest.raises(cloud.CloudError, match="couldn't be read"):
        cloud.start()


def test_memories_are_kept_by_day_week_and_month():
    from datetime import date, timedelta
    names = []
    for i in range(500):                                            # a save every day for 500 days
        names = sorted(cloud.rotation([*names, f"state-{date(2026, 12, 23) + timedelta(i)}-120000.tar.gz"]))
    days = [date.fromisoformat(n[6:16]) for n in names]
    last = date(2026, 12, 23) + timedelta(499)
    assert days[-7:] == [last - timedelta(i) for i in range(6, -1, -1)]                             # the newest 7
    assert [str(d) for d in days[:-7]] == ["2027-06-30", "2027-07-31", "2027-08-31", "2027-09-30", "2027-10-31", "2027-11-30", "2027-12-31", "2028-01-31", "2028-02-29", "2028-03-31",
                                           "2028-04-09", "2028-04-16", "2028-04-23"]                # the last one of each month and of each of the newest weeks


def test_a_damaged_memory_is_replaced_by_the_copy_before_it(github, tmp_path, monkeypatch):
    morning(monkeypatch, tmp_path, 1)
    morning(monkeypatch, tmp_path, 2, work=False)                   # saved again, with the same ledger
    newest = max((github / "release").iterdir())
    whole = newest.read_bytes()
    newest.write_bytes(whole[:len(whole) // 2])
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "new"))
    said = []
    cloud.start(said.append)
    assert Store().get("days") == [1] and any("2026-12-02 is damaged" in x for x in said) and any("Memory from 2026-12-01 is back" in x for x in said)
    (github / "down").touch()                                       # but no answer from GitHub is never a reason to go back in time
    monkeypatch.setenv("CARBON_HOME", str(tmp_path / "new2"))
    with pytest.raises(cloud.CloudError, match="error connecting"):
        cloud.start()
    (github / "down").unlink()
    for f in (github / "release").iterdir():
        f.write_bytes(b"x")
    with pytest.raises(cloud.CloudError, match="Every saved memory is damaged"):
        cloud.start(lambda *a: None)


def test_every_version_that_works_gets_its_own_copy(monkeypatch):
    calls, said = [], []
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/home")
    monkeypatch.delenv("GITHUB_SHA", raising=False)
    monkeypatch.setattr(cloud, "gh", lambda *a: calls.append(a) or (0, "{}", ""))
    assert cloud.good_copy(said.append) is None and not calls
    monkeypatch.setenv("GITHUB_SHA", "0123456789abcdef")
    assert cloud.good_copy(said.append) == "works-version-0123456" and "backup copy" in said[-1]
    assert calls[0][1] == "repos/me/home/git/refs" and "ref=refs/tags/works-version-0123456" in calls[0] and "sha=0123456789abcdef" in calls[0]
    monkeypatch.setattr(cloud, "gh", lambda *a: (1, "", "gh: Reference already exists (HTTP 422)"))
    assert cloud.good_copy(said.append) == "works-version-0123456" and len(said) == 1          # it has one already
    monkeypatch.setattr(cloud, "gh", lambda *a: (1, "", "gh: Resource not accessible (HTTP 403)"))
    assert cloud.good_copy(said.append) is None and "no backup copy" in said[-1]


def test_a_failed_save_loses_only_that_day(github, tmp_path, monkeypatch):
    morning(monkeypatch, tmp_path, 1)
    (github / "full").touch()
    with pytest.raises(cloud.CloudError):
        morning(monkeypatch, tmp_path, 2)
    assert len(record(github)) == 1
    (github / "full").unlink()
    morning(monkeypatch, tmp_path, 3)
    assert Store().get("days") == [1, 3] and len(record(github)) == 2


def test_a_changed_ledger_is_never_saved(github, tmp_path, monkeypatch):
    morning(monkeypatch, tmp_path, 1)
    f = ledger.files()[0]
    f.write_bytes(f.read_bytes() + b"x")
    with pytest.raises(cloud.CloudError, match="doesn't add up"):
        cloud.save()


def test_a_public_repository_is_refused(github, tmp_path, monkeypatch):
    (github / "public").touch()
    with pytest.raises(cloud.CloudError, match="public"):
        cloud.start()
    monkeypatch.delenv("GITHUB_REPOSITORY")
    with pytest.raises(cloud.CloudError, match="your own computer"):
        cloud.start()


def test_only_the_locked_page_goes_to_vercel(cfg, home, monkeypatch):
    sent, opens = [], True

    def answer(r):
        sent.append(r)
        if r.url.host != "api.vercel.com":
            assert "authorization" not in r.headers
            return httpx.Response(200, text=(home / "out/index.html").read_text()) if opens else httpx.Response(401)
        if r.method == "POST":
            return httpx.Response(200, json=dict(id="d1", readyState="QUEUED", url="stockprediction-abc123.vercel.app"))
        return httpx.Response(200, json=dict(id="d1", readyState="READY", url="stockprediction-abc123.vercel.app", alias=["stockprediction-me-projects.vercel.app", "stockprediction.vercel.app"]))
    web = httpx.Client(transport=httpx.MockTransport(answer))
    go = lambda: cloud.page(lambda *a: None, web, lambda s: None)
    assert go() is None
    monkeypatch.setenv("VERCEL_TOKEN", "secret-token")
    monkeypatch.setenv("CARBON_PASSPHRASE", "short")
    with pytest.raises(cloud.CloudError, match="at least 16"):
        go()
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    page.build(appdata.build(Store(), cfg, datetime(2026, 12, 5, 8, tzinfo=cal.ET)), PHRASE)
    said = []
    assert cloud.page(said.append, web, lambda s: None) == "https://stockprediction.vercel.app" and len(said) == 2 and ("nothing broke" in said[0] or "No browser" in said[0])
    opens = False
    assert cloud.page(said.append, web, lambda s: None) and "Deployment Protection" in said[-1]
    body = json.loads(sent[0].content)
    assert {f["file"] for f in body["files"]} == set(cloud.publish.FILES) and body["target"] == "production"
    assert cloud.publish.is_locked(next(base64.b64decode(f["data"]).decode() for f in body["files"] if f["file"] == "index.html"))
    assert PHRASE.encode() not in sent[0].content and b"secret-token" not in sent[0].content
    (home / "out/index.html").write_text((home / "out/carbon-copy.html").read_text())
    n = len(sent)
    with pytest.raises(cloud.CloudError, match="isn't locked"):
        go()
    assert len(sent) == n


def test_the_address_is_the_one_that_opens_with_the_new_page(cfg, home, monkeypatch):
    """Vercel attaches the public address a moment after the page is ready. Until then it only lists one that asks for a login."""
    monkeypatch.setenv("VERCEL_TOKEN", "secret-token")
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    page.build(appdata.build(Store(), cfg, datetime(2026, 12, 5, 8, tzinfo=cal.ET)), PHRASE)
    new = (home / "out/index.html").read_text()
    seen, visits, domains, stale = [], [], True, 2

    def answer(r):
        if r.url.host != "api.vercel.com":
            visits.append(r.url.host)
            if r.url.host != "app-gamma.vercel.app":
                return httpx.Response(401)
            return httpx.Response(200, text=new if len(visits) > stale else new.replace("<title>", "<title>Old "))
        if "/domains" in r.url.path:
            return httpx.Response(200, json=dict(domains=[dict(name="app-gamma.vercel.app", verified=True)])) if domains else httpx.Response(403, json=dict(error=dict(message="no")))
        seen.append(r)
        done = len(seen) > 3
        return httpx.Response(200, json=dict(id="d1", readyState="READY", url="app-x1.vercel.app", aliasAssigned=done, alias=["app-me.vercel.app"] + ["app-gamma.vercel.app"] * done))
    web, said = httpx.Client(transport=httpx.MockTransport(answer)), []
    go = lambda: (seen.clear(), visits.clear(), said.clear(), cloud.page(said.append, web, lambda s: None))[-1]
    assert go() == "https://app-gamma.vercel.app" and len(said) == 2 and len(visits) == 3            # it waits for the new page
    domains = False
    assert go() == "https://app-gamma.vercel.app" and len(said) == 2
    stale = 999
    assert go() == "https://app-gamma.vercel.app" and "page from before" in said[-1]


def test_the_email_goes_out_last(cfg, home, monkeypatch):
    """First the page is tried, then it goes online, then it gets its backup copy, and only then an email may go out. If anything goes wrong on the way, there's no email."""
    monkeypatch.setenv("VERCEL_TOKEN", "secret-token")
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    page.build(appdata.build(Store(), cfg, datetime(2026, 12, 5, 8, tzinfo=cal.ET)), PHRASE)
    did, broken, state = [], [], "READY"

    def answer(r):
        if r.url.host != "api.vercel.com":
            did.append("a visitor opens it")
            return httpx.Response(200, text=(home / "out/index.html").read_text())
        if r.method == "POST":
            did.append("upload")
        return httpx.Response(200, json=dict(id="d1", readyState=state, url="app.vercel.app", aliasAssigned=True, alias=["app.vercel.app"])) if state != "no" else httpx.Response(403, json=dict(error=dict(message="no")))
    monkeypatch.setattr(cloud.tour, "walk", lambda f: did.append("try") or (broken, 27))
    monkeypatch.setattr(cloud, "good_copy", lambda say: did.append("backup copy"))
    monkeypatch.setattr(letter, "post", lambda f, url, say: did.append(f"email about {f.name} with {url}"))
    go = lambda: did.clear() or cloud.page(lambda *a: None, httpx.Client(transport=httpx.MockTransport(answer)), lambda s: None)
    assert go() == "https://app.vercel.app"
    assert did == ["try", "upload", "a visitor opens it", "backup copy", "email about carbon-copy.html with https://app.vercel.app"]
    for state in ("ERROR", "no"):
        with pytest.raises(cloud.CloudError):
            go()
        assert did == ["try", "upload"]
    broken, state = ["short tickets: it is empty"], "READY"
    with pytest.raises(cloud.CloudError, match="it is empty"):
        go()
    assert did == ["try"]


def test_a_no_from_vercel_never_shows_the_token(cfg, home, monkeypatch):
    monkeypatch.setenv("VERCEL_TOKEN", "secret-token")
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE)
    page.build(appdata.build(Store(), cfg, datetime(2026, 12, 5, 8, tzinfo=cal.ET)), PHRASE)
    web = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403, json=dict(error=dict(message="Not authorized")))))
    with pytest.raises(cloud.CloudError) as e:
        cloud.page(client=web)
    assert "Not authorized" in str(e.value) and "secret-token" not in str(e.value)


def test_a_sloppy_paste_is_forgiven(cfg, home, monkeypatch):
    monkeypatch.setenv("CARBON_PASSPHRASE", PHRASE + "\n")
    monkeypatch.setenv("VERCEL_TOKEN", " secret-token\r\n")
    assert config.secret("CARBON_PASSPHRASE") == PHRASE and config.secret("VERCEL_TOKEN") == "secret-token"
    page.build(appdata.build(Store(), cfg, datetime(2026, 12, 5, 8, tzinfo=cal.ET)), PHRASE)
    monkeypatch.setenv("VERCEL_TOKEN", "my token")
    with pytest.raises(cloud.CloudError, match="spaces"):
        cloud.page()


def test_the_workflow_uses_real_commands():
    from engine import cli
    y = (config.ROOT / ".github/workflows/morning.yml").read_text()
    for x in re.findall(r"carbon (cloud \w+)", y) + re.search(r"options: \[(.*?)\]", y)[1].replace("midday, ", "").split(", "):
        cli.parser().parse_args(x.split())
    assert "inputs.do == 'midday') && 'day'" in y and "cancel-in-progress: false" in y and "private" in y
    assert "steps.work.outputs.same != 'yes'" in y and "same=yes" in (config.ROOT / "engine/cli.py").read_text()          # an extra try saves nothing
