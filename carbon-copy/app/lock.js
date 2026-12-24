/* The online page: its data is locked with a passphrase, and nothing is readable without it. */
const b64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const keys = () => new Promise((ok, no) => { const r = indexedDB.open("carbon-copy", 1); r.onupgradeneeded = () => r.result.createObjectStore("k"); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
const soon = p => Promise.race([p, new Promise((_, no) => setTimeout(no, 1500, "slow"))]);          /* some phones never answer when a page asks for its storage */
const kept = (how, act) => soon(new Promise(ok => ok(keys())).then(db => new Promise((ok, no) => { const r = act(db.transaction("k", how).objectStore("k")); r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); })));
const forget = () => kept("readwrite", s => s.clear()).catch(() => {});
/* unzips by hand, for phones from before 2023 whose browser can't */
function unzip(z) {
  let at = 10, bit = 0, n = 0;
  if (z[3] & 4) at += 2 + z[at] + (z[at + 1] << 8);
  for (const f of [8, 16]) if (z[3] & f) while (z[at++]);
  if (z[3] & 2) at += 2;
  const e = z.length, out = new Uint8Array((z[e - 4] | z[e - 3] << 8 | z[e - 2] << 16 | z[e - 1] << 24) >>> 0);
  const one = () => { const b = z[at] >> bit & 1; if (++bit === 8) { bit = 0; at++; } return b; };
  const bits = k => { let v = 0; for (let i = 0; i < k; i++) v |= one() << i; return v; };
  const table = lens => {
    const count = new Uint16Array(16), from = new Uint16Array(16), sym = new Uint16Array(lens.length);
    for (const l of lens) count[l]++;
    count[0] = 0;
    for (let i = 1; i < 16; i++) from[i] = from[i - 1] + count[i - 1];
    lens.forEach((l, i) => { if (l) sym[from[l]++] = i; });
    return {count, sym};
  };
  const read = t => { let code = 0, first = 0, i = 0; for (let l = 1; l < 16; l++) { code |= one(); const c = t.count[l]; if (code - c < first) return t.sym[i + code - first]; i += c; first = first + c << 1; code <<= 1; } throw Error("broken file"); };
  const steps = (start, every, k) => { const add = Array.from({length: k}, (_, i) => Math.max(0, Math.floor(i / every) - 1)); let x = start; return add.map(a => { const v = [x, a]; x += 1 << a; return v; }); };
  const LEN = [...steps(3, 4, 28), [258, 0]], FAR = steps(1, 2, 30), ORDER = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
  for (let last = 0; !last;) {
    last = one();
    const kind = bits(2);
    if (kind === 0) {
      if (bit) { bit = 0; at++; }
      const k = z[at] | z[at + 1] << 8;
      out.set(z.subarray(at + 4, at + 4 + k), n); at += 4 + k; n += k;
      continue;
    }
    let lit, far;
    if (kind === 1) { lit = table(Array.from({length: 288}, (_, i) => i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8)); far = table(Array(30).fill(5)); }
    else {
      const a = bits(5) + 257, b = bits(5) + 1, c = bits(4) + 4, small = Array(19).fill(0), lens = [];
      for (let i = 0; i < c; i++) small[ORDER[i]] = bits(3);
      const t = table(small);
      while (lens.length < a + b) {
        const s = read(t);
        if (s < 16) lens.push(s);
        else { const v = s === 16 ? lens[lens.length - 1] : 0; for (let k = s === 16 ? 3 + bits(2) : s === 17 ? 3 + bits(3) : 11 + bits(7); k--;) lens.push(v); }
      }
      lit = table(lens.slice(0, a)); far = table(lens.slice(a));
    }
    for (let s; (s = read(lit)) !== 256;) {
      if (s < 256) { out[n++] = s; continue; }
      const [l, x] = LEN[s - 257], k = l + bits(x), [d, y] = FAR[read(far)], back = d + bits(y);
      for (let i = 0; i < k; i++, n++) out[n] = out[n - back];
    }
  }
  return out;
}
async function openWith(L, key) {
  const zipped = await crypto.subtle.decrypt({name: "AES-GCM", iv: b64(L.iv)}, key, b64(L.data));
  let text;
  try { text = await new Response(new Blob([zipped]).stream().pipeThrough(new DecompressionStream("gzip"))).text(); }
  catch { text = new TextDecoder().decode(unzip(new Uint8Array(zipped))); }
  return JSON.parse(text);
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
  const show = (msg, busy, was = {}) => {
    app.className = started ? "" : "go go-deal"; started = true;
    app.innerHTML = `<div class="gate"><h1>StockPrediction</h1><div class="stack"><div class="ticket paper"><div class="in"><h2>This page is locked</h2><form><label for="pw">Passphrase</label><input id="pw" type="${was.seen ? "text" : "password"}" autocomplete="current-password" autocapitalize="none" autocorrect="off" spellcheck="false" enterkeyhint="go" required ${busy ? "disabled" : ""}>
<label class="check"><input type="checkbox" id="seen" ${was.seen ? "checked" : ""}> Show what I type</label><label class="check"><input type="checkbox" id="keep" ${was.keep ? "checked" : ""}> Remember on this device</label><button class="btn main" ${busy ? "disabled" : ""}>${busy ? "Unlocking" : "Unlock"}</button></form><p role="alert" style="margin-top:12px">${msg || ""}</p></div></div></div></div>`;
    document.body.dataset.ready = "1";
    const f = app.querySelector("form");
    f.pw.value = was.phrase || "";
    f.seen.addEventListener("change", () => { f.pw.type = f.seen.checked ? "text" : "password"; });
    f.addEventListener("submit", async e => {
      e.preventDefault(); e.stopPropagation();
      const now = {phrase: f.pw.value, keep: f.keep.checked, seen: f.seen.checked};
      show("", true, now);
      let D, key;
      try {
        for (const phrase of new Set([now.phrase, now.phrase.trim()])) {              /* a phone's keyboard often adds a space at the end */
          key = await makeKey(L, phrase);
          D = await openWith(L, key).catch(e => { if (e?.name !== "OperationError") throw e; });
          if (D) break;
        }
      } catch (e) { show(window.crypto?.subtle ? odd(e) : "This browser can't unlock the page. Open it over https.", false, now); return; }
      if (!D) { show("That passphrase didn't work. Tick \"Show what I type\", check it, and try again. Capital letters and spaces count.", false, now); document.getElementById("pw").focus(); return; }
      if (now.keep) await kept("readwrite", s => s.put(key, L.salt)).catch(() => {});
      begin(D, key, now);
    });
  };
  const odd = e => `This browser couldn't open the page, and your passphrase isn't the reason. Update your phone or try another browser. (${String(e?.message || e).replace(/[<&]/g, "").slice(0, 90)})`;
  const begin = (D, key, now) => { app.innerHTML = ""; try { start(D, () => newest(L, key)); } catch (e) { show(odd(e), false, now); throw e; } };
  kept("readonly", s => s.get(L.salt)).then(k => k && openWith(L, k).then(D => [D, k])).catch(() => null).then(x => x ? begin(...x) : show(""));
}
