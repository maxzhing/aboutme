"""Opens the finished page in a real browser before it goes online, and goes through every screen of both accounts.

It uses the unlocked copy on this machine. Only the names of broken parts come back, never what the page shows."""
import html
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "/opt/pw-browsers/chromium")
# It taps what a person would tap. The marks it makes stay in its own empty browser folder, which is deleted
WALK = """<script>
(() => {
  const bad = [], seen = [], tap = q => { const e = document.querySelector(q); if (e && !e.disabled) e.click(); return !!e; }, all = q => [...document.querySelectorAll(q)];
  const step = (name, act) => { delete document.body.dataset.broke; try { act(); } catch (e) { bad.push(name + ": " + e.message); } if (document.body.dataset.broke) bad.push(name + ": " + document.body.dataset.broke); seen.push(name); };
  window.addEventListener("error", e => bad.push("page: " + e.message));
  window.addEventListener("unhandledrejection", e => bad.push("page: " + (e.reason && e.reason.message || e.reason)));
  if (!document.body.dataset.ready) bad.push("page: it never started" + (document.body.dataset.broke ? ", " + document.body.dataset.broke : ""));
  else {
    if (document.body.dataset.broke) bad.push("page: " + document.body.dataset.broke);
    for (const t of document.getElementById("plain") ? ["offers", "ipos"] : []) step(`first page ${t}`, () => { if (!tap(`#plain [data-go=${t}]`)) throw Error("no button"); if (document.getElementById("plain") || document.getElementById("main").textContent.trim().length < 200) throw Error("it didn't open"); if (!tap("main [data-go=tickets]")) throw Error("no way back"); });
    step("choose", () => tap("[data-pick=long]"));
    const empty = !document.querySelector("nav.tabs") && document.getElementById("main").textContent.trim().length > 40;          /* a first run without any data has no screens yet */
    for (const mode of empty ? [] : ["long", "short"]) {
      step(mode, () => tap(`[data-mode=${mode}]`));
      for (const t of ["tickets", "board", "ideas", "booms", "ipos", "report", "settings"]) step(`${mode} ${t}`, () => { if (!tap(`[data-go=${t}]`)) throw Error("no button"); if (document.getElementById("main").textContent.trim().length < 40) throw Error("it is empty"); });
      step(`${mode} offers`, () => { tap("[data-go=tickets]"); if (!tap("[data-go=offers]")) throw Error("no button"); if (document.getElementById("main").textContent.trim().length < 400) throw Error("it is empty"); });
      step(`${mode} hours`, () => { tap("[data-go=board]"); if (tap('[data-hall="1"]')) tap('[data-hall="0"]'); for (let i = 0; i < 80 && document.querySelector('[aria-label="The day before"]:not([disabled])'); i++) tap('[aria-label="The day before"]'); });
      step(`${mode} stocks`, () => { tap("[data-go=ideas]"); for (const s of [...new Set(all("[data-stock]").map(e => e.dataset.stock))].slice(0, 12)) { tap(`[data-stock="${s}"]`); tap("[data-act=close]"); } });
      step(`${mode} copy`, () => { tap("[data-go=tickets]"); if (tap("[data-copy]")) { tap(".ask .main"); tap("[data-undo]"); } });
    }
  }
  setTimeout(() => { const p = document.createElement("pre"); p.id = "walked"; p.textContent = JSON.stringify({bad: [...new Set(bad)], seen: seen.length}); document.body.innerHTML = ""; document.body.append(p); }, 400);
})();
</script>
</body>"""


def browser():
    return next((b for b in (os.environ.get("CARBON_BROWSER"), *BROWSERS) if b and shutil.which(b)), None)


def inside(page, script, answer, seconds=60):
    """Opens the page in a browser with nothing in it, runs a script at its end, and returns (what the script wrote into <pre id=answer>, None) or (None, why there is nothing). (None, None) means that there is no browser."""
    b = browser()
    if not b:
        return None, None
    text = Path(page).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as t:
        f = Path(t, "page.html")
        f.write_text(script.join(text.rsplit("</body>", 1)), encoding="utf-8")
        go = [b, "--headless", "--no-sandbox", "--disable-gpu", "--disable-extensions", "--disable-background-networking", "--disable-component-update", "--disable-sync", "--no-first-run", f"--user-data-dir={t}/me", "--window-size=390,844", "--virtual-time-budget=8000", "--dump-dom", f.as_uri()]
        try:
            out = subprocess.run(go, capture_output=True, text=True, timeout=seconds, env={k: v for k, v in os.environ.items() if not re.search("KEY|TOKEN|PASS|EMAIL|SECRET", k)}).stdout
        except subprocess.TimeoutExpired:
            return None, "the browser didn't finish"
    m = re.search(rf'<pre id="{answer}">(.*?)</pre>', out, re.S)
    return (json.loads(html.unescape(m[1])), None) if m else (None, "the page stopped the browser")


def walk(page, seconds=60):
    """Returns (what broke, how many steps it took), or None when there is no browser to try it with."""
    got, why = inside(page, WALK, "walked", seconds)
    if got is None:
        return ([why], 0) if why else None
    return got["bad"], got["seen"]
