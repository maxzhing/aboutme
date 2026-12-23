"""The permanent record. One file for each run that decided or filled something, each carrying the SHA-256 of the one before.
A file is written next to the database commit in a way that survives a crash between the two."""
import gzip
import hashlib
import json
from pathlib import Path

from . import config

FIRST = "0" * 64


def folder() -> Path:
    return config.data_dir("ledger")


def files():
    return sorted(folder().glob("*.json.gz"))


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _pack(entry) -> bytes:
    return gzip.compress(json.dumps(entry, sort_keys=True, separators=(",", ":")).encode(), mtime=0)


def recover(store):
    """Finish or drop a half-written file from a run that was cut off."""
    head = store.get("ledger_head", {"seq": 0, "sha": FIRST})
    for tmp in folder().glob("*.tmp"):
        if digest(tmp.read_bytes()) == head["sha"]:
            tmp.rename(tmp.with_suffix(""))
        else:
            tmp.unlink()


def append(store, day, entry):
    """Write the entry, tie it into the chain, and commit it together with the database."""
    head = store.get("ledger_head", {"seq": 0, "sha": FIRST})
    seq = head["seq"] + 1
    raw = _pack({"seq": seq, "day": str(day), "before": head["sha"], **entry})
    path = folder() / f"{seq:06d}-{day}.json.gz"
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(raw)
    store.set("ledger_head", {"seq": seq, "sha": digest(raw)})
    store.commit()
    tmp.rename(path)
    return path


def read(path):
    return json.loads(gzip.decompress(Path(path).read_bytes()))


def verify(store=None):
    """Returns a list of problems. Empty means that no old byte was changed, removed or added."""
    before, problems, n = FIRST, [], 0
    for n, path in enumerate(files(), 1):
        raw = path.read_bytes()
        try:
            e = json.loads(gzip.decompress(raw))
        except Exception:
            problems.append(f"{path.name} can't be read")
            before = digest(raw)
            continue
        if e["seq"] != n:
            problems.append(f"{path.name} is out of order, so a file is missing or was added")
        if e["before"] != before:
            problems.append(f"the file before {path.name} was changed")
        before = digest(raw)
    if store is not None:
        head = store.get("ledger_head", {"seq": 0, "sha": FIRST})
        if head["sha"] != before or head["seq"] != n:
            problems.append("the newest file was changed or removed")
    return problems
