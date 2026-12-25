"""An email when there's something to do: a new list of trades, a day of a special offer, or a famous company that opens. It goes out through GitHub, so it costs nothing and needs no key.

The page says what there is to do (`letters` in app/view.js), so the email can't say anything else than the app. The page is opened in a browser with nothing in it, so it knows no budget and no marks of the owner. The program
then opens an issue in its own private repository, and GitHub sends that to the owner. Every thing has a key that stands in the issue too, so nothing comes twice, no matter how often the program runs.

`[letter]` in config.toml switches it on and off. That is the owner's decision."""
import json
import re
from datetime import datetime

from . import cal, cloud, config, tour

ASK = """<script>
(() => {
  const items = []; let bad = document.body.dataset.ready ? "" : "it never started";
  window.addEventListener("error", e => { bad = e.message; });
  document.dispatchEvent(new CustomEvent("letters", {detail: items}));
  const p = document.createElement("pre"); p.id = "letters"; p.textContent = JSON.stringify({bad, items}); document.body.innerHTML = ""; document.body.append(p);
})();
</script>
</body>"""
KEYS = re.compile(r"<!-- letter: ([\w.| -]+) -->")


def clean(text, most):
    """Only words. Names come from papers that anybody could have written, so nothing in them may turn into a link, a picture or a call to somebody on GitHub."""
    text = re.sub(r"[<>\[\]`*_|#@\\~]", " ", str(text)).replace("://", " ").replace("www.", "www ")
    return re.sub(r"\s+", " ", text).strip()[:most]


def key(x):
    return re.sub(r"[^\w.-]+", "-", x["key"])[:120]


def read(page):
    """What the page wants the owner to do now, or None if there's no browser to ask it with."""
    got, why = tour.inside(page, ASK, "letters")
    if got is None and why is None:
        return None
    if got is None or got["bad"]:
        raise cloud.CloudError(f"The email couldn't be written: {why or got['bad']}")
    return got["items"]


def compose(items, url, now):
    """(title, text) of one email about all of it."""
    more = len(items) - 1
    title = clean(items[0]["title"], 180) + (f" (and {more} more)" if more else "")
    parts = ["\n\n".join([f"**{clean(x['title'], 180)}**", *(["\n".join(f"- {clean(t, 300)}" for t in x["lines"])] if x["lines"] else []), clean(x["text"], 1200)]) for x in items]
    two = "Long term and short term are two separate versions. You only need the one that you picked in the app.\n\n" if any(x["key"].startswith(("long-", "short-")) for x in items) else ""
    foot = (f"{two}Everything about it is in the app: {url}\n\nWritten on {now:%A, %B} {now.day}, at {now:%I:%M %p} in New York, by your own StockPrediction program. It plays with practice money, and this isn't financial advice. "
            "Nobody can promise a profit.\n\nTo stop these emails, set `on = false` under `[letter]` in config.toml.").replace(" at 0", " at ")
    return title, "\n\n".join([*parts, "---", foot, f"<!-- letter: {' | '.join(key(x) for x in items)} -->"])


def sent(repo, newest):
    """The keys of everything that went out already."""
    old = json.loads(cloud.must("api", f"repos/{repo}/issues?state=all&per_page={newest}"))
    return {k for i in old for m in KEYS.findall(i.get("body") or "") for k in m.split(" | ")}


def post(page, url, say=print, now=None):
    """Sends what is new. Returns how many things that were."""
    cfg = config.load()["letter"]
    if not cfg["on"]:
        return 0
    items = read(page)
    if items is None:
        say("No browser here to read the page with, so no email goes out.")
    if not items:
        return 0
    repo = cloud.repo()
    old = sent(repo, cfg["newest"])
    items = [x for x in items if key(x) not in old][:cfg["most"]]
    if items:
        title, text = compose(items, url, now or datetime.now(cal.ET))
        cloud.must("api", f"repos/{repo}/issues", "-X", "POST", "-f", f"title={title}", "-f", f"body={text}", "-f", f"assignees[]={repo.split('/')[0]}")
        say(f"Sent an email about {len(items)} thing{'s' if len(items) > 1 else ''} to do.")
    return len(items)
