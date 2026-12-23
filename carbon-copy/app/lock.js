/* The online page: its data is locked with a passphrase, and nothing is readable without it. */
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const keys = () => new Promise((ok, no) => { const r = indexedDB.open("carbon-copy", 1); r.onupgradeneeded = () => r.result.createObjectStore("k"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const kept = (how, act) => keys().then(db => new Promise((ok, no) => { const r = act(db.transaction("k", how).objectStore("k")); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); }));
const forget = () => kept("readwrite", s => s.clear()).catch(() => {});
async function openWith(L, key) {
  const zipped = await crypto.subtle.decrypt({name: "AES-GCM", iv: b64(L.iv)}, key, b64(L.data));
  return JSON.parse(await new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream("gzip"))).text());
}
async function makeKey(L, phrase) {
  const raw = await crypto.subtle.importKey("raw", new TextEncoder().encode(phrase.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({name: "PBKDF2", hash: "SHA-256", salt: b64(L.salt), iterations: L.rounds}, raw, {name: "AES-GCM", length: 256}, false, ["decrypt"]);
}
/* the newest page's data, opened with the key that is already here */
async function newest(L, key) {
  const m = (await (await fetch("./", {cache: "no-store"})).text()).match(/<script id="data" type="application\/json">(.*?)<\/script>/s), next = JSON.parse(m[1]).lock;
  if (next.salt !== L.salt) throw 0;
  return openWith(next, key);
}
function gate(L, start) {
  const app = document.getElementById("app");
  let started = false;
  const show = (msg, busy) => {
    app.className = started ? "" : "go go-deal"; started = true;
    app.innerHTML = `<div class="gate"><h1>StockPrediction</h1><div class="stack"><div class="ticket paper"><div class="in"><h2>This page is locked</h2><form><label for="pw">Passphrase</label><input id="pw" type="password" autocomplete="current-password" required ${busy ? "disabled" : ""}>
<label class="check"><input type="checkbox" id="keep"> Remember on this device</label><button class="btn main" ${busy ? "disabled" : ""}>${busy ? "Unlocking" : "Unlock"}</button></form><p role="alert" style="margin-top:12px">${msg || ""}</p></div></div></div></div>`;
    document.body.dataset.ready = "1";
    const f = app.querySelector("form");
    f.addEventListener("submit", async e => {
      e.preventDefault(); e.stopPropagation();
      const phrase = f.pw.value, keep = f.keep.checked;
      show("", true);
      let D, key;
      try { key = await makeKey(L, phrase); D = await openWith(L, key); }
      catch { show(crypto.subtle ? "That passphrase didn't work. Check it and try again." : "This browser can't unlock the page. Open it over https."); document.getElementById("pw").focus(); return; }
      if (keep) await kept("readwrite", s => s.put(key, L.salt)).catch(() => {});
      app.innerHTML = ""; start(D, () => newest(L, key));
    });
  };
  kept("readonly", s => s.get(L.salt)).then(k => k ? openWith(L, k).then(D => start(D, () => newest(L, k))) : show("")).catch(() => show(""));
}
