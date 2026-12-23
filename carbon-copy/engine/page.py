"""Puts the newest data inside the app: a plain file for this computer, and a locked one for online."""
import base64
import gzip
import hashlib
import json
import os
import re

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

from . import config

ROUNDS = 800_000                     # PBKDF2-SHA-256. The spec asks for at least 600,000
LIMIT = 3_000_000                    # bytes
APP = config.ROOT / "app"
SW = """const N="carbon-copy";self.addEventListener("install",e=>{self.skipWaiting();e.waitUntil(caches.open(N).then(c=>c.addAll(["./"])))});
self.addEventListener("activate",e=>e.waitUntil(self.clients.claim()));
self.addEventListener("fetch",e=>{const u=new URL(e.request.url);if(u.origin!==location.origin||e.request.method!=="GET"||u.pathname.endsWith("version.json"))return;
e.respondWith(fetch(e.request).then(r=>{if(r.ok){const k=r.clone();caches.open(N).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
"""


def fill(data, links=""):
    read = lambda f: (APP / f).read_text()
    font = lambda f: base64.b64encode((APP / f).read_bytes()).decode()
    style = read("style.css").replace("/*FONT*/", font("archivo.woff2")).replace("/*PEN*/", font("pen.woff2"))
    parts = {"<!--LINKS-->": links, "/*STYLE*/": style, "/*SCRIPT*/": "\n".join(read(f) for f in ("core.js", "view.js", "lock.js")),
             "/*DATA*/": json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")}
    return re.sub("|".join(re.escape(k) for k in parts), lambda m: parts[m[0]], read("template.html"))


def write(path, text):
    """Swap the file in one step, so a page that is being opened is never half written."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
    return path


def salt():
    """Kept between runs, so a device that remembered its key doesn't have to ask again. A salt isn't a secret."""
    f = config.data_dir("page_salt.bin")
    if not f.exists():
        f.write_bytes(os.urandom(16))
    return f.read_bytes()


def lock(data, phrase):
    s, iv = salt(), os.urandom(12)
    key = PBKDF2HMAC(hashes.SHA256(), 32, s, ROUNDS).derive(phrase.encode())
    raw = gzip.compress(json.dumps(data, separators=(",", ":")).encode(), 9)
    b = lambda x: base64.b64encode(x).decode()
    return dict(lock=dict(salt=b(s), iv=b(iv), rounds=ROUNDS, data=b(AESGCM(key).encrypt(iv, raw, None))))


def slim(data):
    """Drop the smallest details first if the file would pass 3 MB."""
    size = lambda: len(json.dumps(data, separators=(",", ":")).encode())
    room = LIMIT - 400_000
    if size() > room and data["ideas"]:
        for r in data["ideas"]["rows"][200:]:
            r.pop("f", None)
    if size() > room and data["ideas"]:
        for r in data["ideas"]["rows"][200:]:
            r["y"], r["c"] = r["y"][:1], r["c"][:1]
    return data


def build(data, phrase=None):
    """Returns the files written. Without a passphrase there is no online file at all."""
    data = slim(data)
    data["code"] = hashlib.sha256(fill({}).encode()).hexdigest()[:12]       # an open page takes over new numbers by itself, but only from the same code
    out = [write(config.out_dir("carbon-copy.html"), fill(data))]
    online = config.out_dir("index.html")
    if phrase:
        import unicodedata
        links = '<link rel="manifest" href="manifest.json"><link rel="apple-touch-icon" href="icon.png">'
        out.append(write(online, fill(lock(data, unicodedata.normalize("NFC", phrase)), links)))
        write(config.out_dir("version.json"), json.dumps(dict(made_at=data["made_at"], code=data["code"])))
        write(config.out_dir("sw.js"), SW)
        write(config.out_dir("manifest.json"), json.dumps(dict(name="StockPrediction", short_name="StockPrediction", start_url="./", display="standalone", background_color="#3B5C50", theme_color="#3B5C50",
                                                              icons=[dict(src="icon.png", sizes="512x512", type="image/png")])))
        config.out_dir("icon.png").write_bytes((APP / "icon.png").read_bytes())
        write(config.out_dir("robots.txt"), "User-agent: *\nDisallow: /\n")
    elif online.exists():
        online.unlink()                                              # an old page must not outlive its passphrase
    return out
