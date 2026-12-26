/* Opens the finished app in a real browser, in every state it can be in. Run `carbon demo --no-open` once, then `node tests/app_check.mjs`.
   Pictures go to data/app_check/. Every picture is also measured: cut-off text, sideways scrolling, contrast, letter size, touch size, names for screen readers.
   One word after the file name runs only the states with that word in their name. */
import {createRequire} from "module";
import {execFileSync, spawnSync} from "child_process";
import crypto from "crypto";
import fs from "fs";
import http from "http";
import os from "os";
import path from "path";
import zlib from "zlib";
const HERE = path.dirname(path.dirname(new URL(import.meta.url).pathname)), need = createRequire(import.meta.url);
let chromium, devices;
try { ({chromium, devices} = need("playwright")); } catch { ({chromium, devices} = need(path.join(execFileSync("npm", ["root", "-g"]).toString().trim(), "playwright"))); }
const DEMO = process.env.CARBON_PAGE || path.join(HERE, "data/demo/out/carbon-copy.html"), OUT = path.join(HERE, "data/app_check"), only = process.argv[2] || "";
if (!fs.existsSync(DEMO)) { console.log("There is no demo page yet. Run: carbon demo --no-open"); process.exit(1); }
fs.mkdirSync(OUT, {recursive: true});
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "carbon-")), HTML = fs.readFileSync(DEMO, "utf8"), CUT = /(<script id="data" type="application\/json">)([\s\S]*?)(<\/script>)/;
const BASE = JSON.parse(HTML.match(CUT)[2]), PHRASE = "a long sentence for the test only";
const page = (name, D) => { const f = path.join(TMP, name + ".html"); fs.writeFileSync(f, HTML.replace(CUT, (_, a, b, c) => a + JSON.stringify(D).replace(/</g, "\\u003c") + c)); return "file://" + f; };
const real = change => { const D = structuredClone(BASE); D.demo = false; change?.(D); return D; };
const plus = (d, n) => { const t = new Date(d.slice(0, 10) + "T15:00:00Z"); t.setUTCDate(t.getUTCDate() + n); return t.toISOString(); };
const NOW = new Date(BASE.made_at).toISOString(), bad = [], fail = (n, t) => { bad.push(`${n}: ${t}`); };

/* ---- the online copy, on a small server of our own ---- */
const site = path.join(TMP, "site");
fs.mkdirSync(site);
fs.writeFileSync(path.join(TMP, "d.json"), JSON.stringify(real()));
const py = path.join(HERE, ".venv", process.platform === "win32" ? "Scripts/python.exe" : "bin/python");
const made = spawnSync(py, ["-c", `import json,sys\nfrom engine import page\npage.build(json.load(open(sys.argv[1])), sys.argv[2])`, path.join(TMP, "d.json"), PHRASE], {cwd: HERE, env: {...process.env, CARBON_HOME: site}});
if (made.status) { console.log(made.stderr.toString()); process.exit(1); }
const KIND = {html: "text/html", json: "application/json", js: "text/javascript", png: "image/png", txt: "text/plain"};
const server = http.createServer((q, r) => { const f = path.join(site, "out", path.basename(q.url.split("?")[0]) || "index.html"); fs.existsSync(f) ? (r.setHeader("content-type", KIND[f.split(".").pop()]), r.end(fs.readFileSync(f))) : (r.statusCode = 404, r.end()); });
await new Promise(ok => server.listen(0, "127.0.0.1", ok));
const WEB = `http://127.0.0.1:${server.address().port}/`;

/* ---- measured on every picture ---- */
const measure = () => {
  const out = [], seen = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width > 1 && r.height > 1 && s.visibility !== "hidden" && !e.closest(".vh"); };
  const say = e => (e.id ? "#" + e.id : e.className?.baseVal ?? e.className ?? e.tagName) + " '" + (e.textContent || "").trim().slice(0, 30) + "'";
  const W = document.documentElement.clientWidth, dlg = document.querySelector("dialog[open]"), root = dlg || document.body;
  if (document.documentElement.scrollWidth > W) out.push(`sideways scroll, ${document.documentElement.scrollWidth}px wide`);
  const rgb = c => { const m = c.match(/[\d.]+/g).map(Number); return [m[0], m[1], m[2], m[3] ?? 1]; }, lum = c => c.slice(0, 3).map(v => (v /= 255) <= .03928 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((x, v, i) => x + v * [.2126, .7152, .0722][i], 0);
  const back = e => { for (; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c[3] > .5) return c; } return [255, 255, 255, 1]; };
  const walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n; n = walk.nextNode();) {
    const e = n.parentElement;
    if (!n.data.trim() || !seen(e) || e.closest("script,style,noscript,dialog:not([open])")) continue;
    const s = getComputedStyle(e), size = parseFloat(s.fontSize), r = document.createRange();
    r.selectNodeContents(n);
    const b = r.getBoundingClientRect();
    if (!b.width) continue;
    if (size < 13) out.push(`${size}px letters in ${say(e)}`);
    if (!e.closest(".scroll") && (b.left < -1 || b.right > W + 1)) out.push(`text runs off the screen in ${say(e)}`);
    for (let p = e; p && p !== root; p = p.parentElement) { const q = getComputedStyle(p); if (q.overflowX !== "visible" && !p.matches(".scroll,.dlg,dialog,svg")) { const z = p.getBoundingClientRect(); if (b.right > z.right + 1 || b.left < z.left - 1) out.push(`cut-off text in ${say(e)}`); } }
    const ink = rgb(e.closest("svg") ? s.fill : s.color), a = lum(ink), c = lum(back(e)), k = (Math.max(a, c) + .05) / (Math.min(a, c) + .05);
    if (k < 4.5 && !e.closest("[disabled]")) out.push(`contrast ${k.toFixed(1)} in ${say(e)}`);
  }
  for (const e of root.querySelectorAll("button,input,summary,a,label.btn")) {
    if (!seen(e)) continue;
    const b = e.getBoundingClientRect(), box = e.type === "checkbox" ? e.closest("label").getBoundingClientRect() : b;
    if (box.height < 43.5 || box.width < 30) out.push(`small target ${Math.round(box.width)}x${Math.round(box.height)} ${say(e)}`);
    if (!(e.textContent.trim() || e.getAttribute("aria-label") || e.labels?.length)) out.push(`no name for screen readers: ${e.outerHTML.slice(0, 60)}`);
  }
  for (const e of dlg ? [] : document.querySelectorAll("nav.tabs button")) {
    const r = document.createRange(), b = e.getBoundingClientRect();
    r.selectNodeContents(e.lastChild);
    const t = r.getBoundingClientRect();
    if (t.left < b.left - .5 || t.right > b.right + .5 || r.getClientRects().length > 1) out.push(`the tab ${say(e)} doesn't fit, ${Math.round(t.width)}px of ${Math.round(b.width)}px`);
  }
  if (document.body.dataset.broke) out.push("broken part: " + document.body.dataset.broke);
  return [...new Set(out)];
};

const browser = await chromium.launch();
const SIZES = [[390, 844, "phone"], [1280, 800, "desk"]];
async function open(name, url, {w = 390, h = 844, dark = false, now = NOW, seed, ua, scale = 1} = {}) {
  const c = await browser.newContext({viewport: {width: w, height: h}, colorScheme: dark ? "dark" : "light", timezoneId: "America/New_York", userAgent: ua, deviceScaleFactor: scale, reducedMotion: "reduce"});
  const p = await c.newPage();
  p.setDefaultTimeout(8000);
  p.on("pageerror", e => fail(name, "error " + e.message));
  p.on("console", m => m.type() === "error" && !m.text().includes("ERR_INTERNET_DISCONNECTED") && fail(name, "console " + m.text()));
  p.on("request", q => /^(file|data|blob):/.test(q.url()) || /^http:\/\/127\.0\.0\.1:/.test(q.url()) || fail(name, "outside request " + q.url()));
  await p.clock.setFixedTime(new Date(now));
  await p.goto(url);
  await p.waitForSelector("body[data-ready]");
  if (seed) {                                             /* saved once, like a person would, and never by a script that runs on every reload */
    await p.evaluate(s => { for (const k of ["carbon-copy", "carbon-copy-demo"]) localStorage.setItem(k, JSON.stringify(s)); }, seed);
    await p.reload();
    await p.waitForSelector("body[data-ready]");
  }
  return p;
}
const L = {v: 1, mode: "long", budget: 100}, S = {v: 1, mode: "short", budget: 100}, tab = t => p => p.click(`[data-go=${t}]:visible`);
const copyAll = async (p, side = "") => { for (let i = 0; i < 20; i++) { const b = p.locator(`${side} [data-copy]`).first(); if (!await b.count()) break; await b.click(); await p.click(".ask .main"); } };
const START = BASE.modes.short.days_line[0], fresh = plus(BASE.status.data_day, 1);

/* ---- every state in the spec ---- */
const first = D => { for (const m of Object.values(D.modes)) Object.assign(m, {opened: null, days: 0, tickets: [], holdings: [], days_line: [], ai: [], fund: [], random: [], brakes: [], fund_part: 1, cash_part: 0, value: undefined, bench: undefined}); D.ideas = null; D.work = null; D.booms = {month: null, themes: [], suggested: []}; D.status = {state: "no_data", text: "The free backup's prices for the S&P 500 fund stop on Nov 20."}; D.report.votes_line = []; };
const before = D => { const fill = plus(BASE.status.data_day, 3).slice(0, 10), keep = (k, n) => [...new Map(BASE.modes[k].tickets.filter(t => t.side === "buy").map(t => [t.sym, {...t, fill, ai: {status: "open"}}])).values()].slice(-n), t = keep("long", 9), s = keep("short", 5); first(D); D.modes.long.tickets = t; D.modes.short.tickets = s; D.status = {...BASE.status}; D.ideas = structuredClone(BASE.ideas); D.work = structuredClone(BASE.work); };
const dayOne = D => { for (const m of Object.values(D.modes)) { for (const k of ["days_line", "ai", "fund", "random"]) m[k] = m[k].slice(-1); m.ai = [99.31]; m.fund = [100.12]; for (const h in m.halves) m.halves[h] = [99.5]; m.opened = m.days_line[0]; m.days = 1; } };
/* made-up hours: three whole days, and today up to 12:46 PM */
const noon = (opened, big) => D => {
  const h = BASE.modes.long.holdings, day = plus(BASE.status.data_day, 3).slice(0, 10), deal = (x, side, at, i) => ({at, side, sym: x.sym, price: x.last, usd: 900, gain: side === "sell" ? .124 - i * .16 : null, why: null});
  const point = (d, m, c, f, v0, b0, did = [], miss = 0) => ({m, end: m === 390, at: `${d}T${m === 390 ? "16:46" : `${String(9 + Math.floor((30 + m) / 60)).padStart(2, "0")}:46`}`, c, f, v: v0 + c, b: b0 + f, miss, did});
  if (!opened) {
    before(D);
    D.hours = Object.fromEntries(["long", "short"].map(k => [k, [{day, length: 390, rough: true, real: null, pts: [point(day, 376, 62.28, 80.67, 20000, 20000), point(day, 390, 56.33, 87.23, 20000, 20000)]}]]));
    return;
  }
  D.hours = Object.fromEntries(["long", "short"].map(k => {
    let v = BASE.modes[k].value - 120, b = BASE.modes[k].bench - 60;
    const days = [6, 5, 4].map((back, q) => { const d = plus(day, -back).slice(0, 10), pts = [16, 76, 136, 196, 256, 316, 376, 390].map((m, i) => point(d, m, Math.round(Math.sin(i + q * 2) * 4000 + i * 700) / 100, i * 6.31 - q * 9, v, b, i === 1 && q === 0 ? [deal(h[5], "sell", d + "T10:46", 0)] : [])); v = pts[7].v; b = pts[7].b; return {day: d, length: 390, rough: false, pts, real: [v + (q === 1 ? 2.31 : 0), b]}; });
    const did = big ? h.slice(0, 12).map((x, i) => deal(x, i < 4 ? "sell" : "buy", day + "T10:46", i)) : [deal(h[6], "sell", day + "T10:46", 0), deal(h[7], "sell", day + "T10:46", 1), deal(h[4], "buy", day + "T10:46", 0)];
    return [k, [...days, {day, length: 390, rough: false, real: null, pts: [point(day, 16, -8.12, 6.4, v, b), point(day, 76, -31.07, 22.35, v, b, did), point(day, 136, -55.51, 41.02, v, b, [{...deal(h[8], "sell", day + "T11:46", 2), why: "emergency"}], 1), point(day, 196, -42.4, 61.2, v, b)]}]];
  }));
  D.today = {day, at: day + "T12:46", closed: false, modes: Object.fromEntries(["long", "short"].map(k => [k, {value: 1, bench: 1, change: -42.4, fund: 61.2, missing: [h[3].sym],
    stocks: h.map((x, i) => ({sym: x.sym, name: x.name, usd: i === 3 ? 0 : (3 - i) * 9.4, move: i === 3 ? null : (3 - i) / 100, held: i !== 6, missing: i === 3, ...(i !== 6 && {worth: 900 + (4 - i) * 21.7, put: 900, made: (4 - i) * 21.7, fund_made: 9.3})})),
    waiting: [{sym: h[9].sym, name: h[9].name, side: "buy", usd: 900, over: null, high: true, price: 41.2}, {sym: h[10].sym, name: h[10].name, side: "sell", usd: 900, over: null, high: false, price: null}]}]))};
  D.report.times = {buy: {n: 12, edge: -.0004}, sell: {n: 0, edge: null}};
  for (const t of D.modes.long.tickets) if (t.ai.status === "open") t.ai = {status: "open", price: t.ref, at: day + "T10:46"};
};
const idle = D => { for (const m of Object.values(D.modes)) m.tickets = m.tickets.filter(t => t.fill <= BASE.status.data_day); };
const unfold = p => p.evaluate(() => document.querySelectorAll("#plain details").forEach(d => { d.open = true; }));
const third = p => p.locator(".pads [data-mode=offers][aria-pressed=true]").count(), offers = async p => { if (!await third(p)) await p.click("#plain [data-go=offers]"); await p.waitForSelector("h1:text('Special offers')"); };
const all = async p => { await offers(p); await p.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; })); };
const fee = n => async p => { await offers(p); await p.click(`[data-fee="${n}"]`); await p.locator(`[data-fee="${n}"]`).scrollIntoViewIfNeeded(); };
const tap = sel => async p => { await tab("board")(p); await p.click(sel); };
/* the practice account that does only special offers. "every" has one line for each thing that it can do, hold and order */
const OWN = {
  new: a => Object.assign(a, {opens: plus(BASE.status.data_day, 3).slice(0, 10), opened: null, marks: [], holds: [], did: [], orders: a.orders.filter(o => o.side === "buy")}),
  "new-empty": a => Object.assign(a, {opens: plus(BASE.status.data_day, 3).slice(0, 10), opened: null, marks: [], holds: [], did: [], orders: []}),
  first: a => Object.assign(a, {opened: BASE.status.data_day, marks: [[BASE.status.data_day, 4981.2, 4981.2]], holds: [], did: [], orders: []}),
  behind: a => { a.marks = a.marks.map(([d, v, f], i) => [d, f - i * 1.7, f]); a.part = .1; },
  off: a => Object.assign(a, {on: false, orders: a.orders.filter(o => o.side === "sell")}),
  every: a => {
    const day = BASE.status.data_day, next = plus(day, 3).slice(0, 10), did = {day, id: "a", name: "Example Tools", sym: "EXTL", n: 12, price: 41.27, usd: 495.7, most: 42.1, why: null}, over = {...did, put: 480.4, gain: .0319, fund: -.0042}, own = {id: "a", name: "Example Tools", sym: "EXTL", kind: "range", n: 12, price: 41.27, since: day, usd: 495.7, now: 508.9, end: next, over: false};
    a.did = [["too expensive", 44.9], ["too cheap", 4.02], ["not worth it", 41.27], ["too big", 812.4], ["no price", null]].map(([why, price]) => ({...did, what: "left out", why, price, n: 0, usd: 0, most: why === "too expensive" ? 42.1 : null}))
      .concat(["swapped", "called off", "the market pays more", "gives too little"].map(why => ({...over, what: "sold", why, of: "EXTL"})), {...over, what: "paid", sure: true}, {...over, what: "paid", sure: false}, {...did, what: "bought"}, {...did, what: "bought", n: 1});
    a.holds = [own, {...own, n: 1, usd: 41.31, now: 42.02}, {...own, over: true}, {...own, kind: "swap", over: true}, {...own, n: 24.6912}];
    const order = {side: "sell", id: "a", name: "Example Tools", sym: "EXTL", kind: "range", day: next, usd: null, price: null, most: null, least: null, above: null, under: null, why: "called off"}, buy = {...order, side: "buy", usd: 604.2, price: 41.27, most: 42.1, why: null};
    a.orders = [buy, {...buy, kind: "swap", most: null, least: 1.03}, {...buy, price: 812.4}, {...order, above: 44, why: "the market pays more"}, {...order, kind: "swap", under: 1, why: "gives too little"}, {...order, kind: "swap", why: "swapped"}, order];
  },
};
const states = {
  "choose-a-mode": [real()], "first-run": [real(first)], "first-load": [real(D => { first(D); D.loading = {done: 140, total: 500}; })],
  "tickets-long": [real(), L], "tickets-short": [real(), S], "loading": [real(D => { D.loading = {done: 312, total: 500}; }), L],
  "price-form": [real(), L, async p => { await p.click("[data-copy]"); }],
  "copied-and-skipped": [real(), L, async p => { await p.click("[data-copy]"); await p.click(".ask .main"); await p.click("[data-skip]"); }],
  "round-started": [real(), S, async p => { await p.click('[data-round="3"]'); }],
  "round-odds": [real(), S, async p => { await p.click("details summary"); }],
  "no-trades": [real(D => { D.modes.long.tickets = D.modes.long.tickets.filter(t => t.fill < D.status.data_day); }), L],
  "old-data": [real(D => { D.status.data_day = "2026-11-24"; }), L], "waiting": [real(D => { D.status.state = "waiting"; D.status.wanted = "2026-12-04"; D.status.data_day = "2026-12-03"; }), L],
  "source-down": [real(D => { Object.assign(D.health[2], {status: "down", note: "It didn't answer: HTTP 503"}); }), L],
  "brake": [real(D => { D.modes.long.brakes = [{half: "rider", text: "The Rider fell more than 25% behind the fund, so it sold everything. It's in the fund until you type: carbon resume rider"}]; }), L],
  "alarm": [real(D => { Object.assign(D.status, {state: "alarm", text: "A 63-day signal came out above 0.12, which is too good to be true. Something is probably peeking at the future."}); }), L],
  "paused": [real(D => { D.paused = true; }), L], "demo": [structuredClone(BASE), L],
  "scoreboard": [real(), L, tab("board")], "daytime": [real(noon(true)), L, tab("board")], "daytime-first-day": [real(noon(false)), L, tab("board")], "daytime-day-before": [real(noon(true)), L, tap('[aria-label="The day before"]')], "daytime-every-hour": [real(noon(true)), L, tap('[data-hall="1"]')],
  "daytime-many-trades": [real(noon(true, true)), L, tap(".hours summary")], "daytime-close": [real(D => { noon(true)(D); dayOne(D); for (const k of ["long", "short"]) { const d = D.hours[k].pop(), z = d.pts[3]; d.pts.push({...z, m: 390, end: true, at: d.day + "T16:46", c: 18.05, f: 75.5, v: z.v + 60.45, b: z.b + 14.3}); D.hours[k] = [d]; } }), L, tab("board")],
  "daytime-tickets": [real(noon(true)), L], "daytime-report": [real(noon(true)), L, tab("report")], "scoreboard-waiting": [real(before), L, tab("board")], "scoreboard-first-day": [real(dayOne), L, tab("board")], "ideas": [real(), L, tab("ideas")], "ideas-search": [real(), L, async p => { await tab("ideas")(p); await p.fill("#q", "zzz"); }],
  "stock": [real(), L, async p => { await tab("ideas")(p); await p.click("[data-stock]"); }], "facts": [real(), L, async p => { await p.click("[data-facts]"); }],
  "booms": [real(), L, async p => { await tab("booms")(p); await p.locator("details").first().locator("summary").click(); }],
  "plain-open": [real(), L, unfold], "plain-nothing-to-buy": [real(idle), S, unfold], "plain-first-day": [real(D => { dayOne(D); idle(D); }), S, unfold], "plain-market-open": [real(noon(true)), S, unfold], "plain-first-looks": [real(noon(false)), null, unfold], "plain-before": [real(before), L],
  "plain-waits-in-the-fund": [real(D => { idle(D); for (const m of Object.values(D.modes)) { m.holdings = []; m.list = {...m.list, wait: true}; } }), L], "plain-late": [real(D => { idle(D); D.decided = {week: "2026-11-28", month: "2026-11-07"}; }), L],
  "plain-on-the-day": [real(noon(true)), L, async p => { await p.clock.setFixedTime(new Date(plus(BASE.status.data_day, 3).slice(0, 10) + "T17:46:00Z")); await p.reload(); await p.waitForSelector("body[data-ready]"); }],
  "plain-half-in-the-other": [real(), {...S, marks: {x: {id: "x", mode: "long", sym: BASE.modes.long.holdings[0].sym, name: BASE.modes.long.holdings[0].name, side: "buy", status: "copied", at: "2026-10-01T15:00:00Z", day: "2026-10-01", decided: "2026-09-30", usd: 38.4, price: BASE.modes.long.holdings[0].last}}}],
  "plain-new-list-tomorrow": [real(D => { idle(D); D.status.data_day = "2026-12-11"; }), L, async p => { await p.clock.setFixedTime(new Date("2026-12-11T22:00:00Z")); await p.reload(); await p.waitForSelector("body[data-ready]"); }], "plain-little-money": [real(), {...L, budget: 7}, unfold], "plain-lots-of-money": [real(), {...S, budget: 1234567.89}],
  "plain-long-names": [real(D => { for (const m of Object.values(D.modes)) for (const x of [...m.holdings, ...m.tickets]) x.name = "International Example Laboratories & Semiconductor Manufacturing Holdings Corporation Class A Common Stock"; D.modes.long.cash_part = .03; }), L], "plain-too-expensive": [real(D => { for (const t of D.modes.short.tickets) if (t.side === "buy" && t.fill > D.status.data_day) t.ai = {status: "above the skip price", price: 999.5}; }), S],
  "ipos": [real(), L, tab("ipos")], "ipos-nothing-looked-up": [real(D => { Object.assign(D.ipos, {day: null, dates: null, open: []}); D.ipos.soon = D.ipos.soon.slice(-1); }), L, tab("ipos")], "ipos-gone": [real(D => { delete D.ipos; }), L, tab("ipos")],
  "ipos-half-missing": [real(D => { Object.assign(D.ipos, {missed: ["finnhub", "hackernews", "sec"], dates: null}); const r = D.ipos.soon.find(r => r.stage === "papers"); Object.assign(r, {stage: "none", gone: "2026-11-30"}); }), S, tab("ipos")],
  "ipos-no-dates": [real(D => { D.ipos.dates = []; }), L, tab("ipos")], "plain-ipo-papers": [real(D => { D.ipos.soon = D.ipos.soon.filter(r => r.stage !== "dated"); }), S], "plain-ipo-slow": [real(D => { D.ipos.soon = D.ipos.soon.filter(r => r.stage === "papers"); D.ipos.soon[0].papers.day = "2026-08-01"; }), S], "plain-ipo-secret": [real(D => { D.ipos.soon = D.ipos.soon.filter(r => r.stage === "secret"); }), L],
  "plain-ipo-just-opened": [real(D => { Object.assign(D.ipos.open[0], {days: 2, name: "Made-up Minds"}); D.ipos.soon = D.ipos.soon.filter(r => r.stage === "none"); }), L],
  "offers": [real(), L, offers], "offers-fee": [real(), L, fee(38)], "offers-fee-some": [real(), {...L, budget: 2500}, fee(38)], "offers-fee-rich": [real(), {...L, budget: 20000}, fee(25)], "offers-tiny-budget": [real(), {...L, budget: 3}, offers], "offers-none": [real(D => { Object.assign(D.offers, {swaps: [], cash: [], cheap: 2}); }), L, offers], "offers-gone": [real(D => { delete D.offers; }), L], "offers-all-swaps": [real(), S, async p => { await offers(p); await p.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; })); }],
  "offers-first-look": [real(D => { Object.assign(D.offers, {day: null, swaps: [], cash: []}); }), L, offers], "offers-half-missing": [real(D => { Object.assign(D.offers, {missed: "The SEC didn't answer", odd: [{company: "Example Robots, Inc.", url: "https://example.com/odd", day: D.status.data_day, why: "KeyError"}]}); Object.assign(D.offers.cash[0], {part: 95.5, low: null, high: null, most: null, worth: null, kind: "fund"}); }), L, offers],
  ...Object.fromEntries([["wait", {}], ["buy", {buy: 0}], ["leave", {buy: 0, worth: [1.012, 1.012]}], ["leave-no-price", {buy: 0, worth: null}], ["tell", {buy: -1, last: 4}], ["turn", {buy: -1, last: 4, worth: [.973, .973]}], ["hold", {buy: -9, last: -2}], ["sell", {buy: -12, last: -5, sell: 0}], ["off", {off: 0}], ["over", {buy: -14, last: -7, sell: -1}],
    ["unread", {end: null, last: null, buy: null, sell: null, partner: null, worth: null, book: null}], ["everyone", {first: false}], ["late", {buy: null}]].flatMap(([name, set]) => { const D = real(D => { const o = D.offers.swaps[0]; D.offers.cash = []; for (const [k, v] of Object.entries(set)) o[k] = typeof v === "number" ? plus(BASE.made_at, v).slice(0, 10) : v; });
      return [["plain-offer-" + name, [D, S]], ["offers-" + name, [D, L, offers]]]; })),
  /* offers that pay money: the days count from today, everything else is written over the engine's own numbers */
  ...Object.fromEntries(Object.entries({wait: [{}], buy: [{buy: 0}], dear: [{buy: 0}, o => ({price: o.most + .01})], missed: [{buy: -1, last: 4}, o => ({fit: false, was: o.most + 1})], tell: [{buy: -1, last: 4}], "tell-limit": [{buy: -1, last: 4}, o => ({fit: false, got: true, was: o.most + .01})], "tell-dearer": [{buy: -1, look: 1, last: 4}, o => ({price: o.high * 1.1})],
    turn: [{buy: -4, look: 0, last: 2}, o => ({price: o.high * 1.1})], hold: [{buy: -9, last: -2, back: 5}, () => ({fit: true, was: 700})], over: [{buy: -14, last: -7, back: -1}, o => ({fit: true, was: 700, paid: o.high})], gone: [{buy: -14, last: -7, back: -1}, () => ({fit: false, was: 900})],
    off: [{off: 0}], late: [{buy: null}], unread: [{}, () => ({kind: "unread", low: null, high: null, most: null, worth: null})], many: [{}, () => ({many: true})], odd: [{}, () => ({odd: true})]}).flatMap(([name, [days, rest]]) => {
    const D = real(D => { const o = D.offers.cash.find(o => o.changed); D.offers.swaps = []; D.offers.cash = [o]; for (const [k, v] of Object.entries(days)) o[k] = v === null ? v : plus(BASE.made_at, v).slice(0, 10); Object.assign(o, rest?.(o)); });
    return [["plain-cash-" + name, [D, S]], ["cash-" + name, [D, L, offers]]]; })),
  ...Object.fromEntries(Object.entries(OWN).flatMap(([name, change]) => { const D = real(D => { change(D.offers.own, D); }); return [["plain-own-" + name, [D, S]], ["own-" + name, [D, L, all]]]; })), "own-none": [real(D => { D.offers.own = null; }), L, offers],
  ...Object.fromEntries(Object.entries(OWN).map(([name, change]) => ["third-board-" + name, [real(D => { change(D.offers.own, D); }), {...L, pad: "offers"}, tab("board")]])), "third-board": [real(), {...S, pad: "offers"}, tab("board")], "third-board-none": [real(D => { D.offers.own = null; }), {...L, pad: "offers"}, tab("board")],
  "third-open": [real(), {...L, pad: "offers"}, unfold], "third-first-day-of-the-big-ones": [real(dayOne), {...S, pad: "offers"}, unfold], "third-before-the-big-ones": [real(before), {...S, pad: "offers"}, unfold], "third-alarm": [real(D => { D.status.state = "alarm"; }), {...S, pad: "offers"}], "third-settings": [real(), {...L, pad: "offers"}, tab("settings")],
  "third-on-the-day": [real(D => { for (const o of [...D.offers.swaps, ...D.offers.cash]) if (o.buy > D.made_at.slice(0, 10)) o.buy = D.made_at.slice(0, 10); }), {...L, pad: "offers", budget: 5000}, unfold],
  "offers-soon": [real(D => { Object.assign(D.offers, {swaps: [], cash: []}); }), L, offers], "offers-soon-late": [real(D => { D.offers.soon[0].late = true; D.offers.soon.push({...D.offers.soon[0], name: "Example Robots", late: false}); }), L, offers], "offers-soon-none": [real(D => { D.offers.soon = []; D.offers.swaps = []; }), L, offers],
  "offers-soon-old": [real(D => { delete D.offers.soon; }), L, offers],
  "plain-offer-none": [real(D => { D.offers.swaps = D.offers.cash = []; }), S], "plain-offers-many": [real(), S], "offers-before-choosing": [real(), null, p => p.click("#plain [data-go=offers]")], "ipos-before-choosing": [real(), null, p => p.click("#plain [data-go=ipos]")],
  "report": [real(), L, tab("report")], "report-start": [real(D => { Object.assign(D.report, {days: 0, ic: null, chance: .75, calibration: [], losing: 0, look: [], mistakes: [], skeptic: [], predictions: 1, votes_line: []}); }), L, tab("report")],
  "settings": [real(), L, tab("settings")], "newer-page": [null, L], "locked": [null], "wrong-passphrase": [null, null, async p => { await p.fill("#pw", "not it"); await p.click("form .main"); await p.getByText("didn't work").waitFor(); }],
  "unlocked": [null, L, async p => { await p.fill("#pw", PHRASE); await p.click("form .main"); await p.waitForSelector("nav.tabs"); }],
  "backup-reminder": [real(), {...L, first: "2026-10-01", marks: {x: {id: "x", mode: "long", sym: BASE.modes.long.holdings[0].sym, name: BASE.modes.long.holdings[0].name, side: "buy", status: "copied", at: "2026-10-01T15:00:00Z", day: "2026-10-01", decided: "2026-09-30", price: 50, usd: 5}}}],
};
delete states["newer-page"];
async function endRound(p, url) {                       /* copy all 5, then move the clock to the last Saturday before the end */
  await p.click('[data-round="1"]');
  await copyAll(p, "section[aria-label='To buy']");
}
const END = plus("2027-01-05", -3);                     /* the round starts on Dec 5, ends on Jan 5, and the last Saturday before that is Jan 2 */
states["round-selling"] = [real(), S, async p => { await endRound(p); await p.clock.setFixedTime(new Date(END)); await p.reload(); await p.waitForSelector("body[data-ready]"); }];
states["round-over"] = [real(), S, async p => { await endRound(p); await p.clock.setFixedTime(new Date(END)); await p.reload(); await p.waitForSelector("body[data-ready]"); await copyAll(p, "section[aria-label='To sell']"); }];

const jobs = [];
for (const [name, [D, seed, steps]] of Object.entries(states)) {
  if (!name.includes(only)) continue;
  const url = D ? page(name, D) : WEB;
  for (const [w, h, size] of SIZES) for (const dark of [false, true]) jobs.push(async () => {
    const id = `${name}-${size}-${dark ? "dark" : "light"}`, p = await open(id, url, {w, h, dark, seed});
    try { await steps?.(p); } catch (e) { fail(id, e.message.split("\n")[0]); }
    await p.waitForTimeout(60);
    for (const x of await p.evaluate(measure)) fail(id, x);
    await p.screenshot({path: path.join(OUT, id + ".png"), fullPage: !await p.locator("dialog[open]").count()});
    await p.context().close();
  });
}

/* ---- what it does ---- */
const say = (n, ok, more = "") => { ok ? console.log(`  ok  ${n}`) : fail(n, "FAILED " + more); };
const sells = p => p.locator("section[aria-label='To sell'] li").evaluateAll(x => x.map(e => e.dataset.stack));
const LIVE = page("live", real());
const acts = {
  async "switching 100 times changes nothing"() {
    const p = await open("switch", LIVE, {seed: S});
    await p.click('[data-round="0"]'); await copyAll(p, "section[aria-label='To buy']");
    const look = () => p.evaluate(() => { const s = JSON.parse(localStorage.getItem("carbon-copy")); delete s.mode; delete s.pad; return JSON.stringify(s) + [...document.querySelectorAll("section[aria-label='To sell'] li")].map(e => e.outerHTML) + document.getElementById("data").textContent.length; });
    const a = await look();
    for (let i = 0; i < 34; i++) for (const m of ["long", "offers", "short"]) await p.click(`[data-mode=${m}]`);
    say("switching 100 times changes nothing", a === await look());
    await p.context().close();
  },
  async "a round that ends sells what I copied in it and nothing else"() {
    const p = await open("round", LIVE, {seed: L});
    await p.click("section[aria-label='To buy'] [data-copy]"); await p.click(".ask .main");
    await p.click("[data-mode=short]"); await p.click('[data-round="1"]');
    const want = [];
    for (let i = 0; i < 3; i++) { want.push((await p.locator("section[aria-label='To buy'] .t1 b").first().textContent()).slice(4)); await p.click("section[aria-label='To buy'] [data-copy]"); await p.click(".ask .main"); }
    await p.clock.setFixedTime(new Date(plus(END, -1))); await p.reload(); await p.waitForSelector("body[data-ready]");
    const early = (await sells(p)).filter(x => x.startsWith("end|"));
    await p.clock.setFixedTime(new Date(END)); await p.reload(); await p.waitForSelector("body[data-ready]");
    const got = (await sells(p)).filter(x => x.startsWith("end|")).map(x => x.split("|")[2]), buys = await p.locator("section[aria-label='To buy']").count();
    say("a round that ends sells what I copied in it and nothing else", !early.length && got.sort().join() === want.sort().join() && !buys, `${want} / ${got} / early ${early} / buys ${buys}`);
    await copyAll(p, "section[aria-label='To sell']");
    say("the result shows when all of it is sold", await p.getByText("Your round is over").count() === 1);
    await p.context().close();
  },
  async "two open tabs keep each other's marks"() {
    const p = await open("tabs", LIVE, {seed: L}), q = await p.context().newPage(), n = x => x.evaluate(() => Object.values(JSON.parse(localStorage.getItem("carbon-copy")).marks).length);
    await q.clock.setFixedTime(new Date(NOW)); await q.goto(LIVE); await q.waitForSelector("body[data-ready]");
    const before = await q.locator("[data-copy]").count();
    await p.click("[data-skip]"); await q.waitForFunction(b => document.querySelectorAll("[data-copy]").length < b, before);
    await q.click("[data-skip]");
    say("two open tabs keep each other's marks", await n(p) === 2, `${await n(p)} marks`);
    await p.context().close();
  },
  async "a skipped or copied ticket can be undone"() {
    const p = await open("undo", LIVE, {seed: L}), marks = () => p.evaluate(() => Object.keys(JSON.parse(localStorage.getItem("carbon-copy")).marks).length);
    const n = await p.locator("[data-copy]").count();
    await p.click("[data-copy]"); await p.fill("#price", "12.34"); await p.click(".ask .main");
    const saved = await marks(), text = await p.locator(".sheet").first().textContent();
    await p.click(".sheet [data-undo]");
    await p.click("[data-skip]"); await p.click(".sheet [data-undo]");
    say("a skipped or copied ticket can be undone", saved === 1 && text.includes("$12.34") && await marks() === 0 && await p.locator("[data-copy]").count() === n);
    await p.context().close();
  },
  async "the paper moves, and my copy lands where I can see it"() {
    const c = await browser.newContext({viewport: {width: 390, height: 700}, timezoneId: "America/New_York"}), p = await c.newPage(), at = sel => p.evaluate(x => { const r = document.querySelector(x).getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; }, sel);
    p.on("pageerror", e => fail("motion", e.message)); await p.clock.setFixedTime(new Date(NOW));
    await p.goto(LIVE); await p.evaluate(s => localStorage.setItem("carbon-copy", JSON.stringify(s)), L);
    await p.reload(); await p.waitForSelector("body[data-ready]");
    const dealt = await p.evaluate(() => document.getAnimations().length);
    const buy = p.locator("section[aria-label='To buy']");
    if (!await buy.count()) { await c.close(); return say("the paper moves, and my copy lands where I can see it", false, "no tickets"); }
    await p.click("[data-copy]"); await p.click(".ask .main");
    const slid = await p.evaluate(() => document.getAnimations().length);
    await p.evaluate(() => document.getAnimations().forEach(a => a.finish()));
    const copy = await at(".sheet .pen");
    await p.click("[data-skip]"); await p.evaluate(() => document.getAnimations().forEach(a => a.finish()));
    say("the paper moves, and my copy lands where I can see it", dealt > 5 && slid > 3 && copy && await at(".sheet.skip"), `${dealt} ${slid} ${copy}`);
    await c.close();
  },
  async "the top of the first page, worked out by hand"() {               /* what to buy, how the AI is doing, what each stock is worth: read like a person, and compared with the engine's numbers without the page's own code */
    const out = [], cent = x => Math.round(x * 100), money = x => "$" + Math.abs(x).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}), num = t => +t.replace(/[$,]/g, ""), KINDS = {short: "Short term", long: "Long term"};
    const read = p => p.evaluate(() => {
      const clean = e => (e?.innerText || "").replace(/\s+/g, " ").trim(), [buy, doing, worth] = document.querySelectorAll("#plain .first > div"), lists = {list: [], "What to sell": [], "Special offers": []};
      let now = "list";
      for (const e of buy.children) { if (e.tagName === "H3") now = clean(e); if (e.matches("ul.lines")) lists[now] = [...e.children].map(l => l.querySelector(".num") ? {sym: clean(l.querySelector("b")), right: clean(l.querySelector(".num")), tag: clean(l.querySelector(".tag")), small: clean(l.querySelector(".small"))} : clean(l)); }
      return {...lists, heads: [...document.querySelectorAll("#plain .first h2")].map(clean), y: [document.querySelector(".pads"), ...document.querySelectorAll("#plain .first h2"), document.getElementById("main")].map(e => Math.round(e.getBoundingClientRect().top + scrollY)), on: document.querySelector(".pads [aria-pressed=true]").textContent.match(/^\s*(\w+ term)/)?.[1],
        buy: clean(buy), doing: clean(doing), when: clean(buy.querySelector(".do")), lines: doing.querySelectorAll("svg[role=img] .ln").length, totals: [...doing.querySelectorAll(".totals dd small:last-child")].map(clean), rows: [...worth.querySelectorAll("tbody tr")].map(r => [clean(r.querySelector("b")), clean(r.cells[1]), clean(r.cells[2].querySelector("b")), clean(r.cells[2].querySelector("small"))])};
    });
    /* the list on paper: what it holds, less what it sells, plus what it buys. Short term: a fifth each. The rest is the fund */
    const paper = (D, k, bought = t => ["open", "filled"].includes(t.ai.status)) => {
      const m = D.modes[k], part = {}, tag = {}, day = D.status.data_day; for (const h of m.holdings) part[h.sym] = (part[h.sym] || 0) + h.w;
      const had = {...part}, held = m.holdings.length; for (const t of m.tickets) if (t.fill > day) { if (t.side === "sell") { part[t.sym] *= 1 - t.part; tag[t.sym] = "Less"; } else if (bought(t)) { part[t.sym] = (part[t.sym] || 0) + t.w; if (held) tag[t.sym] = had[t.sym] ? "More" : "New"; } }
      const own = Object.keys(part).filter(q => part[q] > .0005), gone = Object.keys(had).filter(q => !own.includes(q)); if (k === "short") for (const q of own) part[q] = .2;
      const all = own.reduce((a, q) => a + part[q], 0); if (all > 1) for (const q of own) part[q] /= all;                       /* never more than all of the money */
      return {part: Object.fromEntries(own.map(q => [q, part[q]])), tag, gone};
    };
    const compare = (name, got, want, budget, cash = 0) => {
      const list = got.list.filter(r => !["SPY", "Cash"].includes(r.sym)), one = budget >= 100 ? 1 : .01, whole = Math.floor(budget / one + 1e-6) * one, sum = Object.values(want.part).reduce((a, b) => a + b, 0), spy = got.list.find(r => r.sym === "SPY"), dollars = got.list.map(r => num(r.right));
      if (list.map(r => r.sym).sort().join() !== Object.keys(want.part).sort().join()) out.push(`${name}: it lists ${list.map(r => r.sym)}, not ${Object.keys(want.part)}`);
      for (const r of list) if (Math.abs(num(r.right) - want.part[r.sym] * whole) > one * 1.001) out.push(`${name}: ${r.sym} for ${r.right}, not ${want.part[r.sym] * whole}`);
      for (const r of list) if (r.tag !== (want.tag[r.sym] || "")) out.push(`${name}: ${r.sym} is marked "${r.tag}"`);
      if (cent(dollars.reduce((a, b) => a + b, 0)) !== cent(whole)) out.push(`${name}: the dollars add up to ${dollars.reduce((a, b) => a + b, 0)}, not ${whole}`);
      if (!!spy !== 1 - sum - cash > .004 || spy && Math.abs(num(spy.right) - (1 - sum - cash) * whole) > one * 1.001) out.push(`${name}: the fund gets ${spy?.right}`);
      if (got["What to sell"].map(r => r.sym).sort().join() !== want.gone.sort().join() || got["What to sell"].some(r => r.right !== "All of it")) out.push(`${name}: to sell ${got["What to sell"].map(r => r.sym)}, not ${want.gone}`);
      if (/undefined|null|NaN/.test(got.buy + got.doing)) out.push(`${name}: a hole in the text`);
    };
    /* what the graph says at its last two points, read with the arrow keys */
    const graph = async (D, k) => { const p = await open("top-graph", page("top-graph", D), {seed: {v: 1, mode: k, budget: 100}}), box = p.locator("#plain [data-chart=mine]"), look = async () => (await box.locator(".read").innerText()).replace(/\s+/g, " "); await box.locator("svg[role=img]").focus(); await p.keyboard.press("ArrowLeft"); const then = await look(); await p.keyboard.press("ArrowRight"); const now = await look(); await p.context().close(); return [then, now]; };
    const at = async (name, D, k, budget = 100, time, seed) => { const p = await open("top-" + name, page("top-" + name, D), {seed: seed === undefined ? {v: 1, mode: k, budget} : seed, now: time || NOW}), got = await read(p); await p.context().close(); return got; };
    const fill = plus(BASE.status.data_day, 3).slice(0, 10), bare = real(), next = {short: "Saturday, Jan 2, 2027", long: "Saturday, Dec 12"};
    for (const k of ["short", "long"]) {
      const m = BASE.modes[k], got = await at(k, bare, k), want = paper(bare, k); compare(k, got, want, 100);
      if (got.heads.join("|") !== "What to buy|How the AI is doing|What each stock is worth" || got.y.some((y, i) => i && y <= got.y[i - 1]) || got.on !== KINDS[k]) out.push(`${k}: ${got.on}, ${got.heads} at ${got.y}`);
      if (got.when !== "On Monday, Dec 7" || !got.buy.includes("Any time from 9:30 AM to 4 PM in New York. The dollars are for your $100.") || !got.buy.includes(`The next list comes on ${next[k]}.`) || !got.buy.includes("you only need the ones with a mark")) out.push(`${k}: ${got.buy.slice(0, 200)}`);
      const marked = got.list.map(r => ["New", "More", "Less", ""].indexOf(r.tag)); if (marked.some((x, i) => i && x < marked[i - 1])) out.push(`${k}: the new ones aren't on top`);
      for (const t of m.tickets.filter(t => t.fill > BASE.status.data_day)) { const r = [...got.list, ...got["What to sell"]].find(r => r.sym === t.sym), words = t.side === "buy" ? `Don't pay more than ${money(t.skip)} a share.` : t.part < .9995 ? `sell ${Math.round(t.part * 100)}% of it.` : t.why[0]; if (!r?.small.includes(words)) out.push(`${k}: ${t.sym} doesn't say "${words}"`); }
      /* the graph, and one sentence */
      const gap = m.value - m.bench; if (got.lines !== 2 || got.totals.join("|") !== [m.value, m.bench].map(v => `$20,000 is now ${money(v)}`).join("|") || !got.doing.includes(`It's ${money(gap)} ${gap > 0 ? "ahead of" : "behind"} the S&P 500 fund since`)) out.push(`${k}: ${got.lines} lines, ${got.totals}`);
      const points = await graph(bare, k), n = m.ai.length, seen = [[20000 * m.ai[n - 2] / 100, 20000 * m.fund[n - 2] / 100], [m.value, m.bench]]; seen.forEach((v, i) => { if (!v.every(x => points[i].includes(money(x)))) out.push(`${k}: the graph says "${points[i]}", not ${v}`); });
      /* every stock, and all of them together to the cent */
      const own = {}; for (const h of m.holdings) { const x = own[h.sym] ||= [0, 0, 0]; x[0] += h.put; x[1] += h.usd; x[2] += h.made; }
      const rows = got.rows.slice(0, -1), stocks = rows.filter(r => r[0] !== "SPY"), all = got.rows[got.rows.length - 1];
      if (stocks.length !== Object.keys(own).length || stocks.some(([q, put, now, made]) => put !== money(own[q][0]) || now !== money(own[q][1]) || !made.startsWith((own[q][2] > 0 ? "+" : "−") + money(own[q][2])))) out.push(`${k}: worth ${JSON.stringify(stocks.slice(0, 3))}`);
      if (all[0] !== "All together" || all[2] !== money(m.value) || Math.abs(rows.reduce((a, r) => a + cent(num(r[2])), 0) - cent(m.value)) > (rows.length > stocks.length ? 0 : 3)) out.push(`${k}: the lines add up to ${rows.reduce((a, r) => a + cent(num(r[2])), 0) / 100}, not ${m.value}`);
      for (const budget of [1, 7, 33.33, 1234.56, 20000]) { const g = await at(`${k}-${budget}`, bare, k, budget); compare(`${k} with $${budget}`, g, want, budget); if (Object.values(want.part).some(w => w * budget < 1) !== g.buy.includes("Some of these are under $1")) out.push(`${k} with $${budget}: the smallest buy`); }
    }
    /* what a day can bring. Each state changes the engine's own output in one place */
    const buy = (D, k) => D.modes[k].tickets.find(t => t.fill > D.status.data_day && t.side === "buy"), evening = fill + "T22:00:00Z", noonish = fill + "T17:00:00Z", not = t => ["open", "filled"].includes(t.ai.status), any = () => true;
    let D = bare, g = await at("evening", D, "short", 100, evening); compare("evening", g, paper(D, "short"), 100); if (g.when !== "Tomorrow, Tuesday") out.push(`evening: ${g.when}`);
    g = await at("in-the-day", D, "short", 100, noonish); compare("in the day", g, paper(D, "short"), 100); if (g.when !== "Today" || !g.buy.includes("Any time until 4 PM in New York.")) out.push(`in the day: ${g.when}`);
    /* the stock market is closed at night, on weekends and on holidays, and the page says until when */
    for (const [name, time, words, change] of [["saturday", null, "until Monday, Dec 7"], ["sunday", "2026-12-06T17:00:00Z", "until tomorrow, Monday"], ["early", fill + "T14:29:00Z", "until 9:30 AM in New York"], ["opens", fill + "T14:30:00Z", ""], ["last-minute", fill + "T20:59:00Z", ""], ["shut", fill + "T21:00:00Z", "until tomorrow, Tuesday"],
      ["half", fill + "T18:00:00Z", "until tomorrow, Tuesday", D => { D.half = [fill]; }], ["holiday", fill + "T17:00:00Z", "until tomorrow, Tuesday", D => { D.closed = [...D.closed, fill]; }]]) {
      const got = (await at("market-" + name, real(change), "short", 100, time)).doing, is = got.match(/The stock market is closed (until .*?), so nothing moves before then\./)?.[1] || ""; if (is !== words || !words && got.includes("closed")) out.push(`${name}, the market: "${is}", not "${words}"`);
    }
    D = real(D => { D.half = [fill]; }); g = await at("half-day", D, "short"); if (!g.buy.includes("Any time from 9:30 AM to 1 PM in New York.")) out.push("half day");
    for (const k of ["short", "long"]) {
      D = real(D => { buy(D, k).ai = {status: "above the skip price", price: 999.5}; }); g = await at(k + "-dear", D, k, 100, noonish); compare(k + ", too expensive so far", g, paper(D, k, any), 100); if (!g.list.find(r => r.sym === buy(D, k).sym)?.small.includes("It was too expensive for the AI.")) out.push(`${k}: too expensive, but it doesn't say so`);
      g = await at(k + "-dear-over", D, k, 100, evening); compare(k + ", too expensive all day", g, paper(D, k, not), 100);
      D = real(D => { for (const m of Object.values(D.modes)) { m.tickets = []; m.holdings = []; m.list = {...m.list, wait: true}; } }); g = await at(k + "-waits", D, k); compare(k + ", waits", g, {part: {}, tag: {}, gone: []}, 100); if (g.list.length !== 1 || !g.buy.includes("The S&P 500 fund is lower than two years ago.")) out.push(`${k}: it waits, but it doesn't say why`);
      D = real(before); g = await at(k + "-before", D, k); compare(k + ", before the first buys", g, paper(D, k), 100); if (!g.doing.includes("The graph starts with the first buys.") || g.rows.length || g.list.some(r => r.tag)) out.push(`${k}: before the first buys`);
      D = real(D => { const m = D.modes[k], t = buy(D, k); for (const h of new Set(m.holdings.map(h => h.sym))) if (!m.tickets.some(t => t.sym === h && t.fill > D.status.data_day && t.part >= 1)) m.tickets.push({...m.tickets.find(t => t.side === "sell"), id: "x" + h, sym: h, fill: t.fill, day: t.day, part: 1, ai: {status: "open"}}); }); g = await at(k + "-all-new", D, k); compare(k + ", all new", g, paper(D, k), 100); if (!g.buy.includes("you only need the ones with a mark")) out.push(`${k}: all new, but it doesn't say so`);
      for (const [name, change] of Object.entries({alarm: D => { D.status.state = "alarm"; }, old: D => { D.status.data_day = "2026-11-24"; }})) { g = await at(`${k}-${name}`, real(change), k); if (g.when !== "Don't buy anything right now" || g.list.length || g["What to sell"].length) out.push(`${k}, ${name}: ${g.buy}`); }
    }
    /* nobody buys what the AI sells in an emergency: not in the list, not on a ticket, not in the email */
    for (const [name, change] of Object.entries({
      "after the sale": t => { t.ai = {status: "not bought, because it was sold in an emergency", price: null}; },
      "before the first visit": (t, D) => { D.modes.long.tickets.push({...t, id: "x", side: "sell", reason: "emergency", part: 1, w: .01, day: D.status.data_day, why: ["It handed in its numbers late"], ai: {status: "open"}}); }})) {
      D = real(D => { change(buy(D, "long"), D); }); const sym = buy(D, "long").sym, p = await open("top-emergency", page("top-emergency", D), {seed: L}); g = await read(p); compare("emergency " + name, g, paper(D, "long", t => t.sym !== sym && not(t)), 100);
      const mail = await p.evaluate(() => { const x = []; document.dispatchEvent(new CustomEvent("letters", {detail: x})); return JSON.stringify(x); }), tickets = await p.locator("section[aria-label='To buy'] .t1 strong").allInnerTexts();
      if (tickets.includes(sym) || !tickets.length || mail.includes(`Buy ${sym} `) || !mail.includes("Buy ")) out.push(`emergency ${name}: tickets ${tickets}`); await p.context().close();
    }
    /* the list before a new one, on its day, and too late */
    const quiet = more => real(D => { idle(D); more?.(D); });
    for (const [extra, row] of [[-.02, false], [.03, false], [75.5, true]]) { g = await at("cents", real(D => { D.modes.short.value = Math.round((D.modes.short.holdings.reduce((a, h) => a + h.usd, 0) + extra) * 100) / 100; }), "short"); if (g.rows.some(r => r[0] === "SPY") !== row || row && g.rows[g.rows.length - 2][2] !== "$75.50") out.push(`${extra} left: ${JSON.stringify(g.rows.slice(-2))}`); }
    for (const [name, time, day, words] of [["friday", "2026-12-11T22:00:00Z", "2026-12-11", "A new list comes tomorrow, Saturday. Look here again before you buy."], ["saturday", "2026-12-12T09:00:00Z", "2026-12-11", "A new list comes today, by 8 AM in New York. Look here again before you buy."], ["sunday", "2026-12-13T15:00:00Z", "2026-12-11", "The new list is late. Look here again tomorrow morning."]]) {
      g = await at(name, quiet(D => { D.status.data_day = day; }), "long", 100, time); if (!g.buy.includes(words) || g.buy.includes("The next list comes") || g.when !== (name === "sunday" ? "Tomorrow, Monday" : "On Monday, Dec 14") || !g.list.length) out.push(`${name}: ${g.buy.slice(0, 220)}`);
    }
    D = quiet(D => { const m = D.modes.long; m.cash_part = .05; }); g = await at("cash", D, "long", 1000); compare("cash", g, paper(D, "long"), 1000, .05); if (g.list[g.list.length - 1].sym !== "Cash" || num(g.list[g.list.length - 1].right) !== 50) out.push("no line for the cash");
    /* my own money: a part or all of it in the other version, and what I have already */
    const h = BASE.modes.long.holdings[0], mine = usd => ({v: 1, mode: "short", budget: 100, marks: {x: {id: "x", mode: "long", sym: h.sym, name: h.name, side: "buy", status: "copied", at: "2026-10-01T15:00:00Z", day: "2026-10-01", decided: "2026-09-30", usd, price: h.last}}});
    g = await at("half", bare, "short", 100, NOW, mine(38.4)); compare("half of it", g, paper(bare, "short"), 61.6); if (!g.buy.includes("The dollars are for the $61.60 of your money that isn't in long term.")) out.push("half of it: " + g.buy.slice(0, 160));
    g = await at("none-left", bare, "short", 100, NOW, mine(100)); compare("none left", g, paper(bare, "short"), 100); if (!g.buy.includes("Your $100 is all in long term, so this is for the same money once more.")) out.push("none left: " + g.buy.slice(0, 160));
    g = await at("have", bare, "long", 100, NOW, {...mine(10), mode: "long"}); if (g.list.find(r => r.sym === h.sym)?.tag !== "You have it" || g.list.filter(r => r.tag === "You have it").length !== 1) out.push("it doesn't see what I have");
    /* nobody has chosen yet: the one with 5 stocks, and the switch shows the other one */
    const p = await open("top-nobody", page("top-nobody", bare)); g = await read(p); compare("nobody chose", g, paper(bare, "short"), 100); if (g.on !== "Short term") out.push(`nobody chose: ${g.on}`);
    await p.click("[data-mode=long]"); g = await read(p); compare("then long", g, paper(bare, "long"), 100); if (g.on !== "Long term") out.push(`then long: ${g.on}`); await p.context().close();
    say("the top of the first page, worked out by hand", !out.length, out.slice(0, 8).join("; "));
    const q = await open("begin", page("begin", real(idle)), {seed: S});
    await unfold(q); await q.click("[data-act=begin]");
    say("start now leads to the round", await q.locator("[data-mode=short]").getAttribute("aria-pressed") === "true" && await q.evaluate(() => !!document.activeElement.closest("#round")) && await q.locator("[data-round]").count() > 3);
    await q.context().close();
  },
  async "what the stocks are worth while the market is open"() {          /* the newest visit knows the price of this minute */
    const D = real(noon(true)), out = [], cent = x => Math.round(x * 100), num = t => +t.replace(/[$,]/g, "");
    for (const k of ["short", "long"]) {
      const p = await open("worth", page("worth", D), {seed: {v: 1, mode: k, budget: 100}}), text = await p.locator("#plain .first > div").nth(2).innerText(), rows = await p.locator("#plain .first > div").nth(2).locator("tbody tr").evaluateAll(r => r.map(x => [x.querySelector("b").textContent, x.cells[2].querySelector("b").textContent]));
      const own = {}; for (const h of D.today.modes[k].stocks) if (h.held) own[h.sym] = (own[h.sym] || 0) + h.worth; const day = D.hours[k][D.hours[k].length - 1], v = day.pts[day.pts.length - 1].v, lines = rows.slice(0, -1), stocks = lines.filter(([q]) => q !== "SPY");
      if (stocks.length !== Object.keys(own).length || stocks.some(([q, now]) => cent(num(now)) !== cent(own[q])) || cent(num(rows[rows.length - 1][1])) !== cent(v) || lines.reduce((a, r) => a + cent(num(r[1].replace("−", "-"))), 0) !== cent(v)) out.push(`${k}: ${JSON.stringify(rows)}`);
      if (!text.includes("12:46 PM in New York")) out.push(`${k}: no time`); await p.context().close();
    }
    say("what the stocks are worth while the market is open", !out.length, out.join("; "));
  },
  async "the third choice, worked out by hand"() {                        /* the same three parts for the special offers: read like a person, and compared with the engine's numbers without the page's own code */
    const out = [], today = NOW.slice(0, 10), own = BASE.offers.own, money = v => "$" + Math.abs(v).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}), small = v => v < 10 ? money(v) : "$" + Math.round(v).toLocaleString("en-US"), sign = (v, d = 1) => (v > 0 ? "+" : "−") + Math.abs(v * 100).toFixed(d) + "%", nice = d => new Date(d.slice(0, 10) + "T12:00:00Z").toLocaleDateString("en-US", {month: "short", day: "numeric", timeZone: "UTC"});
    const read = p => p.evaluate(() => { const clean = e => (e?.innerText || "").replace(/\s+/g, " ").trim(), [buy, doing, worth] = document.querySelectorAll("#plain .first > div");
      return {heads: [...document.querySelectorAll("#plain .first h2")].map(clean).join("|"), on: [...document.querySelectorAll(".pads [aria-pressed=true]")].map(e => e.dataset.mode).join(), pads: [...document.querySelectorAll(".pad")].map(e => clean(e.querySelector(".so"))).join("|"), when: clean(buy.querySelector(".do")), list: [...buy.querySelectorAll(".idea")].map(e => ({sym: clean(e.querySelector("b")), day: clean(e.querySelector(".num")), small: clean(e.querySelector(".small"))})), mine: [...buy.querySelectorAll("h3 + ul.lines li")].map(clean).join("|"),
        buy: clean(buy), doing: clean(doing), lines: doing.querySelectorAll("svg[role=img] .ln").length, totals: [...doing.querySelectorAll(".totals dd small:last-child")].map(clean).join("|"), rows: [...worth.querySelectorAll("tbody tr")].map(r => [clean(r.querySelector("b")), clean(r.cells[1]), clean(r.cells[2].querySelector("b")), clean(r.cells[2].querySelector("small"))].join("|")), worth: clean(worth)}; });
    const at = async (name, change, {budget = 100, time = NOW} = {}) => { const p = await open("third-" + name, page("third-" + name, real(change)), {seed: {...L, pad: "offers", budget}, now: time}), got = await read(p); await p.context().close();
      if (/undefined|null|NaN|\$0\.00/.test(got.buy + got.doing + got.worth + got.pads)) out.push(`${name}: a hole in the text`); if (got.heads !== "What to buy|How the AI is doing|What each stock is worth" || got.on !== "offers") out.push(`${name}: ${got.on}, ${got.heads}`); return got; };
    const every = [...BASE.offers.swaps, ...BASE.offers.cash], next = day => every.filter(o => o.buy > day).sort((a, b) => a.buy < b.buy ? -1 : 1), pad = (v, f, start) => `${Math.abs((v - f) / start * 100).toFixed(1)}% ${v > f ? "ahead" : "behind"}`;
    /* what to buy: every day, highest price and dollar, with four budgets */
    const made = BASE.exams.offers.made;
    if (next(today).length < 3 || !every.some(o => o.kind === "swap") || !every.some(o => o.kind === "range")) out.push("the demo page has too few offers for this check");
    for (const budget of [100, 250, 3000, 40000]) {
      const g = await at("buy-" + budget, null, {budget}), want = next(today), brings = [];
      if (g.list.map(r => r.sym + r.day).join() !== want.map(o => o.sym + nice(o.buy)).join() || g.when !== "Nothing today" || !g.buy.includes(`The next day to buy is Monday, ${nice(want[0].buy)}.`)) out.push(`$${budget}: ${g.when}, ${JSON.stringify(g.list)}`);
      want.forEach((o, i) => { const price = Math.min(o.price, o.most || o.price), pay = o.kind === "range" ? (Math.max(o.low, price) + o.high) / 2 : o.kind === "swap" ? price * o.worth[0] : o.low, each = o.kind === "swap" ? price * (o.worth[0] * .999 - 1.001) : pay - price * 1.001, n = Math.min(99, Math.floor(budget / price)); brings.push(n * each);
        const words = [o.kind === "swap" ? `The company swaps them for shares of ${o.partner}. For every $100 you'd get about $${Math.round(100 * o.worth[0])} now. Only buy if it's still at least $103.` : `for each share. One costs ${money(o.price)} now. Don't pay more than ${money(o.most)}.`, o.kind === "swap" ? "" : `The company pays ${o.kind === "fund" ? "" : o.low === o.high ? money(o.low) : `${money(o.low)} to ${money(o.high)}`}`, !n ? `One costs more than your $${budget}.` : n === 99 ? `99 shares should bring about ${small(99 * each)} more than they cost.` : n === 1 ? `Your $${budget} buys one, and it should bring about ${small(each)} more than it costs.` : `Your $${budget.toLocaleString("en-US")} buys ${n}, and they should bring about ${small(n * each)} more than they cost.`]; for (const w of words) if (!g.list[i].small.includes(w)) out.push(`$${budget}, ${o.sym}: "${g.list[i].small}", not "${w}"`); });
      if (!g.buy.includes("Some take nothing, others $38 for each offer.") || g.buy.includes("so with such a fee leave it") !== Math.max(...brings) < 38 || !g.buy.includes("Never buy more than 99 shares of one company.") || !g.buy.startsWith("What to buy Sometimes a company buys back its own shares, and pays a little more than they cost.") || !g.buy.includes(`It can go wrong: ${made[1] - made[0]} of ${made[1]} old offers lost money (past-data test, without a broker's fee).`)) out.push(`$${budget}: the fee`);
      if (budget === 100 && !g.mine.startsWith("Own ")) out.push(`what to do with one that I own: ${g.mine}`);
    }
    const soon = next(today)[0]; let g = await at("today", null, {time: soon.buy + "T17:00:00Z"}); if (g.when !== "Today" || g.list[0].sym !== soon.sym || g.list[0].day !== "Today" || !g.buy.includes("Before the market closes at 4 PM in New York.") || g.list.slice(1).some(r => r.day === "Today")) out.push(`on the day: ${g.when}, ${JSON.stringify(g.list)}`);
    g = await at("evening", null, {time: soon.buy + "T22:00:00Z"}); if (g.when !== "Nothing today" || g.list.some(r => r.sym === soon.sym) || !g.mine.includes("Tell your broker now")) out.push(`in the evening: ${g.when}, ${g.mine}`);
    g = await at("half-day", D => { D.half = [soon.buy]; }, {time: soon.buy + "T17:00:00Z"}); if (!g.buy.includes("Before the market closes at 1 PM in New York.")) out.push("half day");
    g = await at("none", D => { D.offers.swaps = D.offers.cash = []; }); if (g.when !== "Nothing right now" || g.list.length || g.buy.includes("Ask your broker") || !g.buy.includes("keep the difference")) out.push(`none: ${g.buy}`);
    for (const [name, change] of [["alarm", D => { D.status.state = "alarm"; }], ["old", D => { D.status.data_day = "2026-11-24"; }]]) { g = await at(name, change); if (g.when !== "Don't buy anything right now" || g.list.length) out.push(`${name}: ${g.buy}`); }
    g = await at("gone", D => { delete D.offers; }); if (g.when !== "Nothing yet" || !g.doing.includes("There's no practice account for this yet.") || g.pads.split("|")[2]) out.push(`gone: ${g.when}, ${g.doing}`);
    /* how it's doing, and what each stock is worth */
    g = await at("account", null); const end = own.marks[own.marks.length - 1], gap = end[1] - end[2], cents = Math.round(Math.abs(gap) / own.start * 1e4);
    if (g.lines !== 2 || g.totals !== [end[1], end[2]].map(v => `$5,000 is now ${money(v)}`).join("|") || !g.doing.includes(`It's ${money(gap)} ${gap > 0 ? "ahead of" : "behind"} the S&P 500 fund since ${nice(own.marks[0][0])}, ${own.marks[0][0].slice(0, 4)}. For every $100 that's ${money(cents / 100)}.`)) out.push(`the account: ${g.lines} lines, ${g.totals}, ${g.doing}`);
    const rest = end[1] - own.holds.reduce((a, h) => a + h.now, 0), rows = [...own.holds.map(h => [h.sym, money(h.usd), money(h.now), `${h.now > h.usd ? "+" : "−"}${money(h.now - h.usd)}, ${sign(h.now / h.usd - 1)}`]), ["SPY", "", (rest < 0 ? "−" : "") + money(rest), ""], ["All together", "", money(end[1]), ""]].map(r => r.join("|"));
    if (own.holds.length < 2 || JSON.stringify(g.rows) !== JSON.stringify(rows) || !g.worth.includes("The money is on the way")) out.push(`worth: ${JSON.stringify(g.rows)}, not ${JSON.stringify(rows)}`);
    if (g.pads !== [...["short", "long"].map(k => pad(BASE.modes[k].value, BASE.modes[k].bench, 20000)), pad(end[1], end[2], 5000)].join("|")) out.push(`the choice on top: ${g.pads}`);
    g = await at("new", D => OWN.new(D.offers.own)); if (!g.doing.includes("Starts Monday, Dec 7 It gets $5,000 of practice money") || !g.doing.includes("At most half of it goes into one offer") || g.lines || !g.worth.includes("It owns nothing yet.") || !g.pads.endsWith("|Starts Monday")) out.push(`new: ${g.doing} ${g.pads}`);
    g = await at("first", D => OWN.first(D.offers.own)); if (JSON.stringify(g.rows) !== JSON.stringify(["SPY||$4,981.20|", "All together||$4,981.20|"]) || !g.doing.includes("It's level with the S&P 500 fund since") || !g.doing.includes("It has run for 1 trading day, and less than a year is mostly luck.") || !g.pads.endsWith("|Level with the fund")) out.push(`first day: ${JSON.stringify(g.rows)} ${g.doing} ${g.pads}`);
    say("the third choice, worked out by hand", !out.length, out.slice(0, 8).join("; "));
  },
  async "all three compared, counted by hand"() {                         /* the live part with the engine's numbers, the tests with engine/exams.json, which tests/test_lab_three.py compares with the lab */
    const out = [], usd = v => "$" + Math.abs(v).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}), sign = (v, d = 1) => Math.abs(v) < .5 / 10 ** (d + 2) ? (0).toFixed(d) + "%" : (v > 0 ? "+" : "−") + Math.abs(v * 100).toFixed(d) + "%", one = v => (v * 100).toFixed(1) + "%", x = BASE.exams.three, NAMES = {short: "Short term", long: "Long term", offers: "Special offers"};
    const read = async (name, change, seed = S) => { const p = await open("compared-" + name, page("compared-" + name, real(change)), {seed, w: 1280}); await unfold(p);
      const got = await p.evaluate(() => { const clean = e => (e?.innerText || "").replace(/\s+/g, " ").trim(), box = [...document.querySelectorAll("#plain > section")].find(s => s.querySelector("h3.how")?.textContent === "All three compared"), cells = t => t && [...t.tBodies[0].rows].map(r => [...r.cells].map(clean)); return {race: cells(box.querySelector(".race")), nums: [...box.querySelectorAll(".nums")].map(cells), bold: [...box.querySelectorAll(".nums")].pop() && [...[...box.querySelectorAll(".nums")].pop().tBodies[0].rows].map(r => [...r.cells].slice(1).map(c => !!c.querySelector("b"))), years: cells(box.querySelector(".tight")), text: clean(box), lines: box.querySelectorAll("svg[role=img] .ln").length}; });
      if (got.lines) { const g = p.locator("#plain [data-chart=whole]"); await g.locator("svg[role=img]").focus(); await p.keyboard.press("ArrowLeft"); await p.keyboard.press("ArrowRight"); got.last = (await g.locator(".read").innerText()).replace(/\s+/g, " "); await p.keyboard.press("PageUp"); for (let i = 0; i < 15; i++) await p.keyboard.press("PageUp"); got.start = (await g.locator(".read").innerText()).replace(/\s+/g, " "); }
      await p.context().close(); if (/undefined|null|NaN/.test(got.text)) out.push(`${name}: a hole in the text`); return got; };
    const side = (D, k) => { if (k === "offers") { const m = D.offers.own.marks, e = m[m.length - 1]; return {v: e[1], f: e[2], start: 5000, from: m[0][0]}; } const m = D.modes[k]; return {v: m.value, f: m.bench, start: 20000, from: m.days_line[0]}; };
    const long = d => new Date(d + "T12:00:00Z").toLocaleDateString("en-US", {month: "short", day: "numeric", year: "numeric", timeZone: "UTC"});
    const check = (name, D, got, on, first) => {
      const want = Object.keys(NAMES).map(k => { if (!on.includes(k)) return null; const s = side(D, k); return [`${NAMES[k]} Since ${long(s.from)}`, sign(s.v / s.start - 1), sign(s.f / s.start - 1), sign((s.v - s.f) / s.start)]; });
      want.forEach((w, i) => { if (w ? JSON.stringify(got.race[i]) !== JSON.stringify(w) : got.race[i].slice(1).join() !== "–,–,–") out.push(`${name}: ${got.race[i]}, not ${w}`); });
      if (got.lines !== on.length + 1) out.push(`${name}: ${got.lines} lines`);
      const base = side(D, first), road = 100 * base.f / base.start;                                        /* every line stands on the fund's line, by its own lead */
      for (const k of on) { const s = side(D, k), y = road * s.v / s.f, label = {short: "Short", long: "Long", offers: "Offers"}[k]; if (!got.last.includes(`${label} ${usd(y)}`)) out.push(`${name}: the graph says "${got.last}", not ${label} ${usd(y)}`); }
      if (!got.last.includes(`S&P 500 ${usd(road)}`)) out.push(`${name}: the graph says "${got.last}", not the fund ${usd(road)}`);
      for (const k of on) { const s = side(D, k), d = s.v - s.f, w = `${NAMES[k]} ${k === "offers" ? "are" : "is"} ${Math.abs(d) < .5 ? "level with" : `${usd(d)} ${d > 0 ? "ahead of" : "behind"}`} the S&P 500 fund`; if (!got.text.includes(w)) out.push(`${name}: no "${w}"`); }
    };
    const calm = f => D => { D.today = null; f?.(D); }, whole = await read("whole", calm()); check("whole", real(calm()), whole, ["short", "long", "offers"], "short");
    if (!whole.start.includes("Short $100.00") || !whole.start.includes("Offers $100.00") || !whole.start.includes("S&P 500 $100.00")) out.push(`the graph starts with "${whole.start}"`);
    const D1 = real(calm(D => OWN.first(D.offers.own))), late = await read("late", calm(D => OWN.first(D.offers.own))); check("late", D1, late, ["short", "long", "offers"], "short"); if (!late.text.includes("Special offers began later, so their line starts on the line of the fund.")) out.push("late: it doesn't say so");
    const D2 = real(calm(dayOne)), young = await read("young", calm(dayOne)); check("young", D2, young, ["short", "long", "offers"], "offers"); if (!young.text.includes("Short term and Long term began later, so their line starts on the line of the fund.")) out.push("young: it doesn't say so");
    const fresh = await read("new", calm(D => OWN.new(D.offers.own))); check("new", real(calm()), fresh, ["short", "long"], "short"); if (!fresh.text.includes("Special offers Starts Monday, Dec 7") || fresh.text.includes("began later")) out.push("new: when it starts");
    const alone = await read("alone", calm(before)); check("alone", real(calm()), alone, ["offers"], "offers");
    const nothing = await read("nothing", calm(D => { before(D); OWN.new(D.offers.own); })); if (nothing.lines || nothing.nums.length !== 1 || nothing.race.some(r => r[1] !== "–")) out.push("nothing: it shows numbers");
    /* more numbers */
    const row = n => whole.nums[0].find(r => r[0] === n)?.slice(1).join("|"), all = ["short", "long", "offers"].map(k => side(BASE, k));
    if (row("Money now") !== all.map(s => usd(s.v)).join("|") || row("Total return") !== all.map(s => sign(s.v / s.start - 1, 2)).join("|") || row("The S&P 500 fund's total return") !== all.map(s => sign(s.f / s.start - 1, 2)).join("|") || row("Money at the start") !== "$20,000|$20,000|$5,000") out.push(`more numbers: ${JSON.stringify(whole.nums[0].slice(0, 4))}`);
    let top = 0, fall = 0, won = 0; for (const [, v, f] of [[null, 5000, 5000], ...BASE.offers.own.marks]) { top = Math.max(top, v); fall = Math.max(fall, 1 - v / top); won += v > f; } if (row("Biggest fall on the way").split("|")[2] !== `−${one(fall)}` || row("Days that ended ahead of the fund").split("|")[2] !== `${won} of ${BASE.offers.own.marks.length}`) out.push(`the offers' worst fall: ${row("Biggest fall on the way")}, days ${row("Days that ended ahead of the fund")}`);
    /* the tests on old prices: every number on the page is the one in the file */
    const table = whole.nums[1], LINES = [["short", "Short term"], ["long", "Long term"], ["offers", "Special offers, no fee"], ["offers_fee", "Special offers, $38 fee"], ["fund", "S&P 500 fund"], ["random", "Random stocks"]], COL = {short: 1, long: 2, offers: 3, fund: 5};
    LINES.forEach(([k, n], i) => { const w = [`${n} ${k === "fund" ? "" : `Ahead in ${x.ahead[k]} of ${x.of} years. `}Worst year ${sign(x.worst[k][0], 0)}`, ...x.a_year[k].map(one)]; if (JSON.stringify(table[i]) !== JSON.stringify(w) || whole.bold[i].join() !== x.a_year[k].map((v, j) => v > x.a_year.fund[j]).join()) out.push(`old prices: ${table[i]}, not ${w}`); });
    if (whole.years.length !== x.rows.length || [...x.rows].reverse().some((r, i) => JSON.stringify(whole.years[i]) !== JSON.stringify([String(r[0]), ...Object.values(COL).map(c => sign(r[c]))]))) out.push(`the years: ${JSON.stringify(whole.years.slice(0, 2))}`);
    const h = BASE.exams.how_good, both = BASE.exams.offers.both, o26 = x.rows[x.rows.length - 1]; for (const w of ["Past-data tests, not real results.", `${BASE.exams.tried_before.toLocaleString("en-US")} recipes were tried`, `it made ${one(x.fair.short)} a year since 2010 and the fund ${one(x.fair.fund)}, both without dividends, and it was ahead in only ${x.fair.ahead} of ${x.fair.of} years`, `${both[1]} of ${both[0]} old offers did better than the fund`,
      `since 2023 they were ${((x.a_year.offers[2] - x.a_year.fund[2]) * 100).toFixed(1)} points a year ahead`, "and with $38 each time about level", `In 2026 they're behind so far: ${sign(o26[3])}, the fund ${sign(o26[5])}.`, `Short term 1999 to 2026 ${Math.round(h.short.right * 100)}%`, `Long term 1999 to 2026 ${Math.round(h.long.right * 100)}%`, `It was ${((x.a_year.long[0] - x.a_year.fund[0]) * 100).toFixed(1)} points a year ahead since 2010, and ${((x.a_year.fund[2] - x.a_year.long[2]) * 100).toFixed(1)} points behind since 2023.`, `the same rules made between ${one(x.days[0])} and ${one(x.days[1])} a year since April 2012, just by deciding on another day of the week`, `Special offers 2001 to 2026 ${Math.round(both[1] / both[0] * 100)}%`, "Nobody knows which one wins from now on."]) if (!whole.text.includes(w)) out.push(`no "${w}"`);
    say("all three compared, counted by hand", !out.length, out.slice(0, 8).join("; "));
  },
  async "the comparison fits on every phone"() {
    const p = await open("fits", page("fits", real()), {seed: S}), out = []; await p.addStyleTag({content: "nav.tabs{display:none!important}"});           /* the tabs have a check of their own */
    for (const w of [320, 344, 360, 375, 393, 430, 479, 480, 600, 768]) for (const k of ["short", "long", "offers"]) {
      await p.setViewportSize({width: w, height: 700}); await p.click(`[data-mode=${k}]`); await unfold(p);
      out.push(...[...await p.evaluate(measure), ...await p.evaluate(() => [...document.querySelectorAll("#plain :is(td,th), .pad *")].filter(e => !e.closest(".vh") && e.clientWidth && e.scrollWidth > e.clientWidth + 1 && !e.querySelector(".vh")).map(e => `too narrow for '${e.textContent.trim().slice(0, 30)}'`))].map(x => `${w}px, ${k}: ${x}`));
      const tall = await p.evaluate(() => Math.max(...[...document.querySelectorAll("#plain :is(.race,.nums,.tight) tbody tr")].map(r => r.getBoundingClientRect().height))); if (tall > 110) out.push(`${w}px, ${k}: a line of a table is ${Math.round(tall)}px tall`);
    }
    say("the comparison fits on every phone", !out.length, [...new Set(out)].slice(0, 12).join("; ")); await p.context().close();
  },
  async "why it's ahead or behind, counted by hand"() {                    /* the engine's own numbers first, then made-up ones with a known answer */
    const out = [], usd = v => "$" + Math.abs(v).toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}), signed = v => (v > 0 ? "+" : "−") + usd(v), NAMES = {short: "Short term", long: "Long term"};
    const read = async (name, change) => { const p = await open(name, page(name, real(change)), {seed: S}), t = (await p.innerText("#plain")).replace(/\s+/g, " "); await p.context().close(); return t; };
    const calm = D => { D.today = null; }, text = await read("why", calm);
    for (const k of ["short", "long"]) {
      const m = BASE.modes[k], g = m.value - m.bench, by = {}; for (const h of m.holdings) by[h.sym] = (by[h.sym] || 0) + h.made - h.fund_made;
      const list = Object.entries(by).filter(([, d]) => d * g > 0).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])); let sum = 0, n = 0; while (n < Math.min(3, list.length) && sum < Math.abs(g) / 2) sum += Math.abs(list[n++][1]);
      const names = list.slice(0, n).map(([s, d]) => `${s} (${signed(d)})`), want = `${NAMES[k]} is ${usd(g)} ${g > 0 ? "ahead of" : "behind"} the S&P 500 fund${sum >= Math.abs(g) / 2 ? `, mostly because of ${names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names[names.length - 1] : names[0]}` : ""}.`;
      if (!text.includes(want)) out.push(`no "${want}"`);
    }
    const four = (...d) => D => { calm(D); const m = D.modes.short, h = m.holdings[0]; m.holdings = d.map((x, i) => ({...h, sym: "ABCD"[i] + "X", name: "ABCD"[i] + " Works, Inc.", put: 4000, fund_made: 40, made: x === null ? 5 : 40 + x, ...(x === null && {fund_made: null})})); m.bench = 20100; m.value = 20100 + d.reduce((a, x) => a + x, 0); };
    for (const [name, change, want, not] of [["two", four(-88, -59, 6, 7), "Short term is $134.00 behind the S&P 500 fund, mostly because of AX (−$88.00). "], ["even", four(-30, -30, -30, -30), "Short term is $120.00 behind the S&P 500 fund, mostly because of AX (−$30.00) and BX (−$30.00). "],
      ["ahead", four(90, 20, -30, -20), "Short term is $60.00 ahead of the S&P 500 fund, mostly because of AX (+$90.00). "], ["old", D => { four(10, 10, 10, 10)(D); D.modes.short.value += 500; }, "Short term is $540.00 ahead of the S&P 500 fund. ", "Short term is $540.00 ahead of the S&P 500 fund,"],
      ["unknown", four(-50, null), "Short term is $50.00 behind the S&P 500 fund, mostly because of AX (−$50.00). ", "NaN"], ["level", four(.2, .1), "Short term is level with the S&P 500 fund. "], ["tiny", four(-1.5), "Short term is $1.50 behind the S&P 500 fund, mostly because of AX (−$1.50). "],
      ["new", D => { four(-88, -59, 6, 7)(D); for (const m of Object.values(D.modes)) { m.days_line = m.days_line.slice(-2); m.ai = [100, 100]; m.fund = [100, 100]; } D.hours = {short: [], long: []}; D.modes.long.value = 20050; D.modes.long.bench = 20100; }, "Short term is $134.00 behind the S&P 500 fund, mostly because of AX (−$88.00). "]]) { const t = await read("why-" + name, change); if (!t.includes(want) || not && t.includes(not)) out.push(`${name}: ${t.slice(t.indexOf("Short term is"), t.indexOf("Short term is") + 160)}`);
      const top = t.match(/It's ((?:level|\$).*?) since \w+ \d+, \d+(.*?)\.(?: For every \$100 that's (.*?)\.)? (?:It has run for|The stock market)/) || [], who = [...want.matchAll(/([ABCD])X \(/g)].map(x => x[1] + " Works"), size = {two: "67 cents", even: "60 cents", ahead: "30 cents", old: "$2.70", unknown: "25 cents", tiny: "1 cent", new: "67 cents"}[name];
      if (top[1] !== want.match(/Short term is (.*? the S&P 500 fund)/)[1] || top[2] !== (who.length ? `, mostly because of ${who.join(" and ")}` : "") || top[3] !== size) out.push(`${name}, under the graph: ${top}`);
      if (t.includes("It's zoomed in, so small gaps look big.") !== (name === "new") || t.includes("It has run for 2 trading days, and less than a year is mostly luck. The stock market is closed until Monday, Dec 7,") !== (name === "new")) out.push(`${name}: ${t.slice(t.indexOf("Slide along"), t.indexOf("Slide along") + 500)}`); }
    say("why it's ahead or behind, counted by hand", !out.length, out.join("; "));
  },
  async "how good it is, counted by hand"() {
    const read = async p => (await unfold(p), p.evaluate(() => { const h = [...document.querySelectorAll("#plain h3.how")].pop(), part = []; for (let e = h.nextElementSibling; e; e = e.nextElementSibling) part.push(e); const text = part.map(e => e.innerText).join("\n");
      return {verdict: part[0].textContent, cells: part.filter(e => e.matches(".three:not(.fair)")).flatMap(e => [...e.children]).map(d => d.innerText.replace(/\s+/g, " ").trim()), text, tables: part.filter(e => e.tagName === "TABLE").map(t => [...t.rows].slice(1).map(r => [...r.cells].map(c => c.innerText.replace(/\s+/g, " ").trim())))}; }));
    const own = k => { const by = {}; for (const h of BASE.modes[k].holdings) { const x = by[h.sym] ||= [0, 0]; x[0] += h.made; x[1] += h.fund_made; } const v = Object.values(by); return `${v.filter(x => x[0] > x[1]).length} of ${v.length}`; };
    const sold = BASE.modes.short.sold, more = BASE.modes.long.sold, x = BASE.exams.how_good, c = BASE.report.guesses.checks, whole = v => Math.round(v * 100) + "%", one = v => (v * 100).toFixed(1) + "%";
    const p = await open("good", LIVE, {seed: S}), a = await read(p);
    say("how good it is, counted by hand", a.verdict === "Too early to tell" && JSON.stringify(a.cells) === JSON.stringify([`Short term, now ${own("short")}`, `Long term, now ${own("long")}`, `Already sold ${sold.won + more.won} of ${sold.n + more.n}`])
      && JSON.stringify(a.tables[0].map(r => r.slice(1))) === JSON.stringify(c.filter(q => q.days).map(q => [whole(q.right), whole(q.all), String(q.days)]))
      && a.tables.length === 1 && a.text.includes("Past-data tests, not real results") && a.text.includes(`In a test with S&P 500 companies long term made ${one(x.long.made)} a year with these two clues and ${one(x.long.without)} without them.`) && a.text.includes("their 20 best ideas did no better than the fund")
      && [`Short term\n${one(x.fair.short)}`, `The fund\n${one(x.fair.fund)}`, "Why short term's lead in tests isn't proven", `ahead of the fund in ${x.fair.short_ahead} of ${x.fair.of} years`, `made ${one(x.fair.five)} and ${one(x.fair.twenty)}`, `${x.fair.five_ahead} and ${x.fair.twenty_ahead} of ${x.fair.of} years`].every(s => a.text.includes(s)), JSON.stringify(a));
    await p.context().close();
    const young = D => { D.report.days = 0; D.report.guesses = {top: 30, first: "2026-12-01", checks: [[21, "2027-01-02"], [63, "2027-03-03"], [252, "2027-12-02"]].map(([h, due]) => ({h, days: 0, right: null, all: null, due}))}; for (const m of Object.values(D.modes)) m.sold = {n: 0, won: 0}; };
    const q = await open("good-young", page("good-young", real(young)), {seed: S}), b = await read(q);
    say("the first checks have a date", b.text.includes("since Dec 1. They get checked after 1 month, the first ones on Jan 2, 2027, and after 3 months, the first ones on Mar 3, 2027.") && !b.text.includes("after a year") && b.cells.length === 2 && !b.tables.length, JSON.stringify(b));
    await q.context().close();
    const old = D => { noon(true)(D); for (const m of Object.values(D.today.modes)) for (const h of m.stocks) delete h.fund_made; D.report.days = 400; D.report.chance = .97; };          /* a visit from before the fund was counted: no number is better than a wrong one */
    const r = await open("good-old", page("good-old", real(old)), {seed: S}), d = await read(r);
    say("without the fund's side nothing is counted", d.verdict === "It looks like real skill" && d.cells.length === 1 && !/NaN|undefined/.test(d.text), JSON.stringify(d.cells));
    await r.context().close();
    const none = await open("good-none", page("good-none", real(first)), {seed: null}), e = await none.evaluate(() => document.getElementById("plain")?.innerText || "");
    say("before the first buys it says so", !e || e.includes("Nobody can know yet") && !/NaN|undefined/.test(e), e.slice(-300));
    await none.context().close();
  },
  async "it works with only a keyboard"() {
    const p = await open("keys", LIVE), where = () => p.evaluate(() => { const e = document.activeElement; return {t: e.textContent.trim(), d: {...e.dataset}, ring: getComputedStyle(e).outlineStyle !== "none" && parseFloat(getComputedStyle(e).outlineWidth) >= 2, tag: e.tagName, id: e.id}; });
    const to = async (f, back) => { for (let i = 0; i < 150; i++) { await p.keyboard.press(back ? "Shift+Tab" : "Tab"); const x = await where(); if (f(x)) { if (!x.ring) throw new Error("no visible focus on " + x.t); return x; } } throw new Error("never reached " + f); };
    await to(x => x.d.pick === "long"); await p.keyboard.press("Enter");
    await to(x => x.d.copy); await p.keyboard.press("Enter");
    if ((await where()).id !== "price") throw new Error("the price box isn't focused");
    await p.keyboard.type("20"); await p.keyboard.press("Enter");
    if (!(await where()).d.undo) throw new Error("focus is lost after copying");
    await to(x => x.d.go === "ideas", true); await p.keyboard.press("Space");
    await to(x => x.id === "q"); await p.keyboard.type("a");
    await to(x => x.d.stock); await p.keyboard.press("Enter");
    const inside = await p.evaluate(() => !!document.activeElement.closest("dialog"));
    await p.keyboard.press("Escape");
    say("it works with only a keyboard", inside && !await p.locator("dialog[open]").count() && !!(await where()).d.stock);
    await p.context().close();
  },
  async "a backup brings everything back"() {
    const p = await open("backup", LIVE, {seed: L});
    await p.click("[data-copy]"); await p.click(".ask .main"); await tab("settings")(p);
    const [d] = await Promise.all([p.waitForEvent("download"), p.click("[data-act=backup]")]), f = path.join(TMP, "b.json");
    await d.saveAs(f);
    const q = await open("restore", LIVE, {seed: S});
    await tab("settings")(q); await q.setInputFiles("#restore", f); await q.getByText("Restored 1 marked ticket").waitFor();
    const a = await p.evaluate(() => JSON.stringify(JSON.parse(localStorage.getItem("carbon-copy")).marks)), b = await q.evaluate(() => JSON.stringify(JSON.parse(localStorage.getItem("carbon-copy")).marks));
    fs.writeFileSync(f, '{"app":"other"}'); await q.setInputFiles("#restore", f); await q.getByText("isn't a StockPrediction backup").waitFor();
    say("a backup brings everything back", a === b && b === await q.evaluate(() => JSON.stringify(JSON.parse(localStorage.getItem("carbon-copy")).marks)));
    await p.context().close(); await q.context().close();
  },
  async "the locked page opens with the right passphrase only"() {
    const html = fs.readFileSync(path.join(site, "out/index.html"), "utf8"), names = BASE.ideas.rows.slice(0, 40).map(r => r.n).filter(n => html.includes(n));
    say("the locked file shows nothing", !names.length && !html.includes(PHRASE) && !html.includes("holdings\":") && /noindex/.test(html), names.join());
    const p = await open("lock", WEB, {seed: L});
    await p.fill("#pw", PHRASE); await p.check("#keep"); await p.click("form .main"); await p.waitForSelector("nav.tabs");
    await p.reload(); await p.waitForSelector("nav.tabs");
    fs.writeFileSync(path.join(site, "out/version.json"), JSON.stringify({made_at: "2099-01-01T00:00:00"}));
    await p.reload(); await p.getByText("A newer page is ready").waitFor();
    await p.context().setOffline(true); await p.reload(); await p.waitForSelector("nav.tabs"); await p.context().setOffline(false);
    await tab("settings")(p); await p.click("[data-act=forget]"); await p.waitForSelector("#pw");
    say("the locked page opens with the right passphrase only", true);
    await p.context().close();
  },
  async "an open page takes in new numbers by itself"() {
    /* a second small site, so the other checks keep their own files */
    const out = f => fs.readFileSync(path.join(site, "out", f), "utf8"), files = {"/": out("index.html"), "/version.json": '{"made_at":"2000"}'};
    const two = http.createServer((q, r) => { const n = path.basename(q.url.split("?")[0]) || "index.html"; r.setHeader("content-type", KIND[n.split(".").pop()]); r.end(files["/" + (n === "index.html" ? "" : n)] ?? fs.readFileSync(path.join(site, "out", n))); });
    await new Promise(ok => two.listen(0, "127.0.0.1", ok));
    const newer = change => {
      const m = files["/"].match(/(<script id="data" type="application\/json">)(.*?)(<\/script>)/s), l = JSON.parse(m[2]).lock, key = crypto.pbkdf2Sync(PHRASE, Buffer.from(l.salt, "base64"), l.rounds, 32, "sha256"), raw = Buffer.from(l.data, "base64");
      const open = crypto.createDecipheriv("aes-256-gcm", key, Buffer.from(l.iv, "base64")); open.setAuthTag(raw.subarray(-16));
      const d = JSON.parse(zlib.gunzipSync(Buffer.concat([open.update(raw.subarray(0, -16)), open.final()]))), iv = crypto.randomBytes(12); change(d);
      const shut = crypto.createCipheriv("aes-256-gcm", key, iv), data = Buffer.concat([shut.update(zlib.gzipSync(JSON.stringify(d))), shut.final(), shut.getAuthTag()]);
      files["/"] = files["/"].replace(m[0], () => m[1] + JSON.stringify({lock: {...l, iv: iv.toString("base64"), data: data.toString("base64")}}) + m[3]);
      files["/version.json"] = JSON.stringify({made_at: d.made_at, code: d.code});
    };
    const p = await open("fresh", `http://127.0.0.1:${two.address().port}/`, {seed: L}), look = () => p.evaluate(() => { document.dispatchEvent(new Event("visibilitychange")); });
    await p.fill("#pw", PHRASE); await p.click("form .main"); await p.waitForSelector("nav.tabs"); await tab("board")(p); await p.evaluate(() => { window.same = true; });
    newer(d => { d.made_at = "2098-01-01T00:00:00"; d.modes.long.ai[d.modes.long.ai.length - 1] = 250; });
    await look(); await p.getByText("+$30,000").waitFor();
    say("an open page takes in new numbers by itself", await p.evaluate(() => window.same && document.querySelector("h1").textContent === "Scoreboard"));
    newer(d => { d.made_at = "2099-01-01T00:00:00"; d.code = "other"; });                  /* new code needs a real reload */
    await look(); await p.getByText("A newer page is ready").waitFor();
    await p.context().close(); two.close();
  },
  async "the iPhone reminder"() {
    const p = await open("ios", WEB, {seed: L, ua: "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile/15E148 Safari/604.1"});
    await p.fill("#pw", PHRASE); await p.click("form .main");
    await p.getByText("Add to Home Screen").waitFor(); say("the iPhone reminder", true); await p.context().close();
  },
  async "one broken part leaves the rest standing"() {
    const D = real(noon(true)); for (const d of D.hours.long) for (const q of d.pts) delete q.at;                    /* this really happened on December 24, 2026 */
    const p = await open("broken", page("broken", D), {seed: L}); await tab("board")(p);
    const text = await p.innerText("main"); await tab("ideas")(p);
    say("one broken part leaves the rest standing", text.includes("The hourly graph couldn't be shown") && text.includes("What the AI holds") && await p.locator("[data-stock]").count() > 5 && /hourly graph/.test(await p.evaluate(() => document.body.dataset.broke)));
    await p.context().close();
  },
  async "the tabs fit on every phone"() {
    const p = await open("tabs", page("tabs", real()), {seed: L}), out = [];
    for (const w of [320, 344, 360, 375, 393, 412, 430, 479, 480, 600, 768, 999, 1000, 1100]) for (const t of ["tickets", "board", "ipos"]) {
      await p.setViewportSize({width: w, height: 700}); await tab(t)(p);
      out.push(...(await p.evaluate(measure)).filter(x => /tab |sideways|off the screen/.test(x)).map(x => `${w}px: ${x}`));
    }
    say("the tabs fit on every phone", !out.length, [...new Set(out)].join("; ")); await p.context().close();
  },
  async "news about an opening can't bring anything bad with it"() {
    const D = real(d => { const r = d.ipos.soon.find(r => r.headline); r.headline = {title: "<img src=x onerror=\"document.title='bad'\"> & more", url: "javascript:document.title='bad'", site: "<b>x</b>", day: "2026-11-30"}; r.url = "http://example.com/"; });
    const p = await open("news", page("news", D), {seed: L}); await p.click("#plain [data-go=ipos]");
    await p.waitForSelector("h1:text('On their way')");
    const text = await p.innerText("main"), links = await p.$$eval("main a", x => x.map(a => [a.protocol, a.target, a.rel].join(" ")));
    say("news about an opening can't bring anything bad with it", await p.title() === "StockPrediction" && text.includes("<img src=x") && text.includes("<b>x</b>") && links.length > 1 && links.every(l => l === "https: _blank noopener noreferrer"), JSON.stringify(links));
    await p.context().close();
  },
  async "openings and special offers open before an account is chosen"() {
    const p = await open("not-chosen", page("not-chosen", real())), out = [], saved = () => p.evaluate(() => { const s = JSON.parse(localStorage.getItem("carbon-copy") || "{}"); return [s.mode, s.pad].join(); });
    await p.click("#plain [data-go=ipos]"); if (await p.innerText("h1") !== "On their way" || await p.locator("#plain").count()) out.push("the openings");
    await p.click("main [data-go=tickets]"); if (!(await p.innerText("main")).includes("Which one do you want to follow?") || await saved() !== ",") out.push("no way back from the openings");
    await p.click("#plain [data-go=offers]"); if (await p.innerText("h1") !== "Special offers" || !await third(p) || await p.locator("#plain .first").count() !== 1 || !await p.locator("nav.tabs").count()) out.push("the offers");
    if (await saved() !== "short,offers" || await p.evaluate(() => document.activeElement.dataset.mode) !== "offers") out.push(`it saved ${await saved()}`);
    await p.click("[data-act=steps]"); if (await p.evaluate(() => document.activeElement.textContent) !== "Special offers") out.push("the button to the steps");
    await p.click("[data-mode=long]"); await p.reload(); await p.waitForSelector("body[data-ready]"); if (await saved() !== "long," || await third(p) || !(await p.innerText("#main h1")).includes("Tickets")) out.push(`then long: ${await saved()}`);
    await p.click("[data-mode=offers]"); await p.reload(); await p.waitForSelector("body[data-ready]"); if (await saved() !== "long,offers" || !await third(p)) out.push(`then the offers: ${await saved()}`);
    await tab("settings")(p); await p.click('[data-set="mode|short"]'); if (await saved() !== "short," || await third(p)) out.push(`in the settings: ${await saved()}`);
    const q = await open("chosen-third", LIVE); await q.click("main [data-pick=offers]"); if (!await third(q) || !await q.locator("nav.tabs").count()) out.push("the button below the page"); await q.context().close();
    say("openings and special offers open before an account is chosen", !out.length, out.join("; ")); await p.context().close();
  },
  async "a swap says the right thing in every state"() {
    const words = {wait: "Don't buy yet", buy: "Buy up to 99 shares of", leave: "It gives only about $101 for every $100 now", "leave-no-price": "A price is missing", tell: "Tell your broker now", turn: "only about $97.30 in", hold: "Wait for your", sell: "Sell your", off: "called its swap off", over: "The swap of", unread: "needs a look", everyone: "Owners of few shares don't go first in it", late: "too soon to buy now"}, out = [];
    for (const [name, text] of Object.entries(words)) {
      const p = await open("swap-" + name, page("swap-" + name, states["offers-" + name][0]), {seed: L}), quiet = ["over", "unread", "everyone", "late"].includes(name), first = await p.innerText("#plain");
      if (quiet !== first.includes("Nothing to do right now")) out.push(`${name}: first page`);
      await offers(p); if (!(await p.innerText("main")).includes(text)) out.push(`${name}: no "${text}"`); await p.context().close();
    }
    say("a swap says the right thing in every state", !out.length, out.join("; "));
  },
  async "a swap that is only announced stands there with its source, and nothing to buy"() {
    const w = BASE.offers.soon[0], out = [], look = async (name, change) => { const p = await open(name, page(name, real(change)), {seed: L}); await offers(p); const text = await p.innerText("section:has(> h2:text-is('Swaps'))"), links = await p.$$eval("section:has(> h2:text-is('Swaps')) a", a => a.map(x => [x.href, x.innerText])); await p.context().close(); return [text, links]; };
    let [text, links] = await look("soon", D => { D.offers.swaps = []; });
    for (const t of ["None is open right now", "Announced, not started yet", `${w.name} plans a swap`, w.what, `Expected ${w.when}.`, "Don't buy anything for it yet"]) if (!text.includes(t)) out.push(`no "${t}"`);
    if (!links.some(([href, t]) => href === w.url && t.includes(w.source))) out.push("no link to the source"); if (text.includes("Buy up to")) out.push("it says to buy");
    [text, links] = await look("soon-late", D => { D.offers.soon[0].late = true; D.offers.soon[0].what = "<img src=x onerror='document.title=1'>"; D.offers.soon[0].url = "javascript:alert(1)"; });
    if (!text.includes(`It was expected ${w.when}, but it hasn't started.`)) out.push("late: it doesn't say so"); if (!text.includes("<img src=x")) out.push("late: words can become a picture"); if (links.some(([href]) => href.startsWith("javascript"))) out.push("late: a bad link");
    [text] = await look("soon-none", D => { D.offers.soon = []; D.offers.swaps = []; }); if (text.includes("Announced")) out.push("none: a headline without a list");
    say("a swap that is only announced stands there with its source, and nothing to buy", !out.length, out.join("; "));
  },
  async "a swap says the right thing on every day"() {                    /* with the engine's own output: nothing in the data is changed, only the clock */
    const o = BASE.offers.swaps[0], p = await open("swap", page("swap", real(D => { D.offers.cash = []; })), {seed: S}), out = [];
    const back = (d, n) => { while (n--) do d = plus(d, -1).slice(0, 10); while ([0, 6].includes(new Date(d + "T12:00:00Z").getUTCDay()) || BASE.closed.includes(d)); return d; }, on = {[back(o.buy, 1)]: "Don't buy yet", [o.buy]: "Buy up to 99 shares of", [o.last]: "Tell your broker now", [plus(o.last, 1).slice(0, 10)]: "Wait for your", [o.sell]: "Sell your", [plus(o.sell, 1).slice(0, 10)]: "Nothing to do right now"};
    for (const [day, words] of Object.entries(on)) {
      await p.clock.setFixedTime(new Date(day + "T17:00:00Z")); await p.reload(); await p.waitForSelector("body[data-ready]");
      const text = await p.innerText("#plain"); if (!text.includes(words)) out.push(`${day}: no "${words}"`);
      if (Object.values(on).filter(w => text.includes(w)).length !== 1) out.push(`${day}: says more than one thing`);
    }
    say("a swap says the right thing on every day", o.first === true && o.buy === back(o.last, BASE.offers.buy_days) && !out.length, out.join("; ")); await p.context().close();
  },
  async "an offer of money says the right thing in every state"() {
    const words = {wait: "Don't buy yet", buy: "Buy up to 99 shares of", dear: "costs too much right now", missed: "The rule wanted at most", tell: "Tell your broker now", "tell-limit": "Tell your broker now", "tell-dearer": "Tell your broker now", turn: "Sell it on the market instead", hold: "The money should be there by", over: "It paid $", gone: "None is open right now",
      off: "called its offer off", late: "too soon to buy now", unread: "couldn't read what it pays", many: "more than one price", odd: "That can't be right"}, now = ["buy", "dear", "tell", "tell-limit", "tell-dearer", "turn", "off"], out = [];
    for (const [name, text] of Object.entries(words)) {
      const D = states["cash-" + name][0], o = D.offers.cash[0], p = await open("cash-" + name, page("cash-" + name, D), {seed: L}), first = await p.innerText("#plain");
      if (now.includes(name) === first.includes("Nothing to do right now") || now.includes(name) !== first.includes(text)) out.push(`${name}: first page`);
      if (name === "wait" !== first.includes("The next day to buy is")) out.push(`${name}: the next day to buy`);
      await offers(p); const list = await p.innerText("section:has(> h2:text-is('Offers that pay money'))"); if (!list.includes(text)) out.push(`${name}: no "${text}"`);
      if (Object.entries(words).some(([k, w]) => w !== text && list.includes(w))) out.push(`${name}: says more than one thing`);
      if (["wait", "buy", "dear", "missed"].includes(name) && !list.includes(`$${o.most.toFixed(2)}`)) out.push(`${name}: no highest price`);
      if (/undefined|null|NaN|\$0\.00/.test(list + first)) out.push(`${name}: a hole in the text`); await p.context().close();
    }
    say("an offer of money says the right thing in every state", !out.length, out.join("; "));
  },
  async "an offer of money says the right thing on every day"() {        /* with the engine's own output again: only the clock changes */
    const o = BASE.offers.cash.find(o => o.kind === "range"), p = await open("cash", page("cash", real(D => { D.offers.swaps = []; D.offers.cash = [structuredClone(o)]; })), {seed: S}), out = [], day = (d, n) => plus(d, n).slice(0, 10);
    const at = [[day(o.buy, -1), "17:00", "The next day to buy is"], [o.buy, "17:00", "Buy up to 99 shares of"], [o.buy, "22:00", "Tell your broker now"], [o.look, "17:00", "Tell your broker now"], [o.last, "17:00", "Tell your broker now"], [o.last, "22:00", "Nothing to do right now"], [day(o.back, 1), "17:00", "Nothing to do right now"]];
    for (const [d, time, words] of at) {
      await p.clock.setFixedTime(new Date(`${d}T${time}:00Z`)); await p.reload(); await p.waitForSelector("body[data-ready]");
      if (!(await p.innerText("#plain")).includes(words)) out.push(`${d} ${time}: no "${words}"`);
    }
    say("an offer of money says the right thing on every day", !out.length && o.buy < o.look && o.look < o.last && o.last < o.back, out.join("; ")); await p.context().close();
  },
  async "the offers that are left out"() {                              /* with the engine's own output, then with names that are no friends of a page */
    const out = [], look = async (name, change) => { const p = await open(name, page(name, real(change)), {seed: L}); await offers(p); const t = await p.innerText("section:has(> h2:text-is('Offers that pay money'))"), title = await p.title(); await p.context().close(); return [t, title]; }, why = ", because the company's home country keeps a part of the money.";
    if (BASE.offers.taxed.length !== 1 || !(await look("left", () => {}))[0].includes(`Left out: the offer of ${BASE.offers.taxed[0]}${why}`)) out.push("the engine's own");
    const [text, title] = await look("left-two", D => { D.offers.cheap = 2; D.offers.taxed = ["Maple Example", "<img src=x onerror='document.title=1'>"]; });
    if (!text.includes(`Left out: 2 more offers for a stock under $5.50. And the offers of Maple Example and <img src=x onerror='document.title=1'>${why}`) || title === "1") out.push("two of them");
    if ((await look("left-none", D => { D.offers.cheap = 0; delete D.offers.taxed; }))[0].includes("Left out")) out.push("none, but it says so");
    say("the page says which offers are left out, and why", !out.length, out.join("; "));
  },
  async "what the broker takes"() {                                      /* the engine's own numbers, for every fee and every size of account */
    const m = BASE.exams.offers, out = [], sure = x => (Math.abs(x) < .0005 ? "" : x > 0 ? "+" : "−") + Math.abs(x * 100).toFixed(1) + "%", box = p => p.locator("section.panel:has(> h2:text-is('How much money?'))"), p = await open("fee", page("fee", real()), {seed: L});
    for (const [budget, size] of [[100, 1000], [2400, 2500], [5000, 5000], [9000, 10000], [1e6, 20000]]) {
      await p.evaluate(b => { const s = JSON.parse(localStorage.getItem("carbon-copy")); s.budget = b; localStorage.setItem("carbon-copy", JSON.stringify(s)); }, budget); await p.reload(); await p.waitForSelector("body[data-ready]"); await offers(p);
      for (const f of ["0", ...Object.keys(m.fees)]) {
        await p.click(`[data-fee="${f}"]`); const text = await box(p).innerText(), rows = (+f ? m.fees[f] : m.sizes).find(s => s[0] === size)[1], cells = await box(p).locator("tbody tr").evaluateAll(r => r.map(x => [...x.children].slice(1).map(c => c.innerText)));
        if (JSON.stringify(cells) !== JSON.stringify(rows.map(r => r.slice(1, 4).map(sure))) || !text.includes(`With $${size.toLocaleString("en-US")} and`)) out.push(`$${budget}, fee $${f}: other numbers`);
        if ((+f > 0 && rows.every(r => r[2] <= 0)) !== text.includes("it isn't worth it") || !+f !== text.includes("With a fee of $38 the line")) out.push(`$${budget}, fee $${f}: other words`);
        if (await p.locator("[data-fee][aria-pressed=true]").count() !== 1 || !await p.evaluate(f => document.activeElement?.dataset.fee === f, f)) out.push(`$${budget}, fee $${f}: the button`);
      }
    }
    await p.context().close();
    for (const [name, seed, list] of [["cash-wait", {...L, budget: 1000}, "Offers that pay money"], ["offers-wait", {...L, budget: 1000}, "Swaps"], ["cash-buy", L, "Offers that pay money"], ["offers-buy", {...L, budget: 3}, "Swaps"]]) {
      const D = states[name][0], o = (list === "Swaps" ? D.offers.swaps : D.offers.cash)[0], q = await open(name + "-fee", page(name + "-fee", D), {seed}), first = await q.innerText("#plain"), usd = x => "$" + x.toLocaleString("en-US", x < 10 ? {minimumFractionDigits: 2, maximumFractionDigits: 2} : {maximumFractionDigits: 0});
      const price = Math.min(o.price, o.most || o.price), pay = o.kind === "range" ? (Math.max(o.low, price) + o.high) / 2 : o.kind === "swap" ? price * o.worth[0] : o.low, each = o.kind === "swap" ? price * (o.worth[0] * .999 - 1.001) : pay - price * 1.001, n = Math.floor(seed.budget / price);
      await offers(q); const text = await q.innerText(`section:has(> h2:text-is('${list}'))`), want = [`99 shares would bring about ${usd(99 * each)} more than they cost`, n >= 99 ? "Your broker's fee comes off that" : n ? `about ${usd(n * each)}.` : `One costs more than your $${seed.budget}.`];
      for (const w of want) if (!text.includes(w)) out.push(`${name}: no "${w}"`);
      if (name.endsWith("buy") && !first.includes(`if its fee is much smaller than what this should bring: about ${usd(99 * each)} with 99 shares${n && n < 99 ? `, or ${usd(n * each)} with your $${seed.budget}` : ""}.`)) out.push(`${name}: nothing about the fee on the first page`); await q.context().close();
    }
    say("what the broker takes", !out.length, out.slice(0, 6).join("; "));
  },
  async "the practice account for special offers"() {                     /* first with the engine's own numbers, then with every line that it can write */
    const a = BASE.offers.own, out = [], money = v => "$" + v.toLocaleString("en-US", {minimumFractionDigits: 2, maximumFractionDigits: 2}), panel = p => p.locator("section.panel:has(> h2:text-is('A practice account that does only this'))"), end = a.marks[a.marks.length - 1], gap = end[1] - end[2], over = a.did.filter(d => d.gain != null);
    let p = await open("own", page("own", real()), {seed: L}), text = await p.innerText("#plain");
    if (!text.includes(`A practice account that does only this has ${money(end[1])}. The same money in the fund: ${money(end[2])}.`)) out.push("first page");
    await offers(p); text = await panel(p).innerText(); if (await panel(p).locator("svg[role=img]").count() || await p.locator("#plain .first svg[role=img]").count() !== 1) out.push("one graph is enough"); for (const t of [`${over.length} offers are over`, "What it did"]) if (!text.includes(t)) out.push(`below the first page: no "${t}"`);
    await tab("board")(p); text = await panel(p).innerText();
    for (const t of [money(end[1]), money(end[2]), `${money(Math.abs(gap))} ${gap > 0 ? "ahead of" : "behind"} the fund`, `${over.length} offers are over, and ${over.filter(d => d.gain > d.fund).length} of them did better`, "never puts more than half", ...a.did.filter(d => d.price).slice(-4).map(d => money(d.price))]) if (!text.includes(t)) out.push(`no "${t}"`);
    const graph = panel(p).locator("svg[role=img]"), read = async () => (await panel(p).locator(".read").innerText()).replace(/\s+/g, " "); await graph.focus(); await p.keyboard.press("ArrowLeft"); await p.keyboard.press("ArrowRight");
    const now = await read(); await p.keyboard.press("ArrowLeft"); const then = await read(), was = a.marks[a.marks.length - 2];
    for (const [got, [, v, f]] of [[now, end], [then, was]]) if (!got.includes(money(v)) || !got.includes(money(f))) out.push(`the graph reads "${got}"`);
    await p.context().close();
    const say2 = {new: ["It starts", "$5,000 of practice money", "What it ordered"], "new-empty": ["It starts", "$5,000 of practice money"], first: ["It's level with the fund. No offer is over yet. Less than a year is mostly luck."], behind: ["behind the fund", "never puts more than a tenth"], off: ["It doesn't start anything new right now"],
      every: ["Bought 12 shares of Example Tools at $41.27.", "Bought 1 share of", "Example Tools paid $41.27 for each share.", "this is the least that it can be", "Sold the new shares from Example Tools at", "because the offer was called off", "because the market paid more than the offer", "because the swap gave less than it cost", "The money in it made +3.2%, and the same money in the fund −0.4%.",
        "One cost $44.90, and at most $42.10 was allowed", "because one cost only $4.02", "The swap gave too little", "because one share costs more than half of its money", "because a price was missing", "12 shares of Example Tools", "1 share of Example Tools", "24.69 shares of", "about $508.90 is on the way", "new shares worth about $508.90 are on the way",
        "Buy Example Tools for up to $604, if one costs at most $42.10.", "if it gives at least $103 for every $100", "It leaves Example Tools out, because one share costs more than half of its money.", "only if one costs more than $44.00 the evening before", "only if the swap gives less than $100 for every $100 by then", "Sell the new shares from Example Tools.", "Sell Example Tools, because the offer was called off."]};
    for (const [name, words] of Object.entries(say2)) {
      p = await open("own-" + name, page("own-" + name, states["own-" + name][0]), {seed: L}); const first = await p.innerText("#plain"); await all(p); await tab("board")(p); await p.evaluate(() => document.querySelectorAll("details").forEach(d => { d.open = true; })); text = (await panel(p).innerText()).replace(/\s+/g, " ");
      for (const w of words) if (!text.includes(w)) out.push(`${name}: no "${w}"`);
      if (/undefined|null|NaN|\$0\.00/.test(text + first)) out.push(`${name}: a hole in the text`); if (name.startsWith("new") !== first.includes("A practice account that does only this starts")) out.push(`${name}: first page`); await p.context().close();
    }
    p = await open("own-none", page("own-none", states["own-none"][0]), {seed: L}); const first = await p.innerText("#plain"); await offers(p); if (await panel(p).count() || first.includes("A practice account that does only this") || !(await p.innerText("main")).includes("It only shows them, and the AI's practice money stays out of it.")) out.push("it's there before it was started"); await p.context().close();
    say("the practice account for special offers", !out.length, out.join("; "));
  },
  async "the email says what the first page says"() {                    /* engine/letter.py asks the page with this event. Every state of the first page, with a budget that nobody else may see */
    const out = [], ask = p => p.evaluate(() => { const x = [], main = document.getElementById("main"), before = main.innerHTML; document.dispatchEvent(new CustomEvent("letters", {detail: x})); if (main.innerHTML !== before) x.push({key: "changed"}); return x; });
    let some = 0;
    const list = Object.entries(states).filter(([name, [D]]) => D && !D.demo && /^(plain|offers-|cash-|alarm|old-data|waiting|first-|no-trades|brake|paused)/.test(name));
    const one = async ([name, [D, , steps]]) => {
      const p = await open("mail-" + name, page("mail-" + name, D), {seed: {...L, budget: 7777}}), x = [], bad = t => out.push(`${name}: ${t}`);
      if (name === "plain-on-the-day") await steps(p);
      x.push(...await ask(p)); some += x.length;
      const first = await p.innerText("#plain").catch(() => ""), todo = await p.locator("#plain .way p.do").allInnerTexts(), head = k => p.locator(`#plain .way:has(> h3:text-is('${k}'))`);
      const wants = x.map(l => l.title);
      if (/undefined|null|NaN|\$0\.00|7,777/.test(JSON.stringify(x)) || x.some(l => !l.key || !l.title || !l.text || l.key.includes(" | "))) bad("a hole, or the budget");
      if (new Set(x.map(l => l.key)).size !== x.length) bad("one thing twice");
      if (["alarm", "old-data"].includes(name) || name.startsWith("first-")) { if (wants.join() !== (name === "alarm" ? "Don't buy anything right now" : "")) bad(`says ${wants.join(", ")}`); return p.context().close(); }
      const calls = await p.locator("#plain .first [data-go=offers]").allInnerTexts();
      for (const [k, title] of [["long", "Long term"], ["short", "Short term"]]) {                                                       /* the same stocks, with the same part of the money */
        await p.click(`[data-mode=${k}]`);
        const rows = await p.locator("#plain .first ul.lines [data-stock]").evaluateAll(b => b.map(e => ({sym: e.dataset.stock, right: e.querySelector(".num").textContent, tag: e.querySelector(".tag")?.textContent || "", small: e.querySelector(".small")?.textContent || ""}))), mail = x.filter(l => l.title.startsWith(title + ": ")).flatMap(l => l.lines);
        const due = rows.filter(r => r.right === "All of it" || r.tag || !D.modes[k].holdings.length), num = s => +s.replace(/[$,]/g, ""), WORD = {half: .5, "a third": 1 / 3, "a quarter": .25, "a fifth": .2, "a tenth": .1, "a twentieth": .05};
        if (mail.length !== due.length) bad(`${title}: ${mail.length} stocks in the email, ${due.length} on the page`);
        for (const l of mail) {
          const [, side, sym] = l.match(/^(Buy|Sell)(?: \d+% of)? ([A-Z.-]+) \(/) || [], r = due.find(r => r.sym === sym), w = l.match(/with (.+?) of your money/)?.[1], m = l.match(/at most (\$[\d.,]*\d)/)?.[1], part = l.match(/^Sell (\d+%) of/)?.[1];
          if (!r) { bad(`${title}: "${l}" isn't on the page`); continue; }
          if (side === "Buy" && (Math.abs((WORD[w] || parseFloat(w) / 100) * 7777 - num(r.small.match(/add (\$[\d.,]*\d)/)?.[1] || r.right)) > 7777 * .0051 || m && !r.small.includes(`Don't pay more than ${m} a share`))) bad(`${title}: "${l}", but the page says ${r.right}, ${r.small}`);
          if (side === "Sell" && !(part ? r.tag === "Less" && r.small.includes(`sell ${part} of it`) : r.right === "All of it")) bad(`${title}: "${l}", but the page says ${r.right}, ${r.small}`);
        }
      }
      const offer = x.filter(l => /-(buy|sell|turn|off|dear|tell|leave|wait)/.test(l.key) && !/^(long|short)-/.test(l.key)), asks = offer.filter(l => !/-(wait|leave)/.test(l.key));
      for (const l of asks) if (!todo.includes(l.title) || !calls.includes(l.title)) bad(`"${l.title}" isn't on the first page`);
      if (calls.length !== asks.length) bad(`${calls.length} offers in the list, ${asks.length} in the email`);
      if (asks.length && first.includes("Nothing to do right now")) bad("the page has nothing to do, but the email does");
      for (const t of await head("Special offers").locator("p.do").allInnerTexts()) if (!/^(Nothing to do|Wait for)/.test(t) && !offer.some(l => l.title === t)) bad(`"${t}" isn't in the email`);
      for (const l of x.filter(l => l.key.startsWith("open"))) if (!first.includes(l.title.split(" opens ")[0])) bad(`"${l.title}" isn't on the first page`);
      await p.context().close();
    };
    await Promise.all([0, 1, 2, 3].map(async k => { for (let i = k; i < list.length; i += 4) await one(list[i]); }));
    const p = await open("mail-demo", "file://" + DEMO, {seed: L}); if ((await ask(p)).length) out.push("an email about made-up trades"); await p.context().close();
    say("the email says what the first page says", !out.length && some > 100, [`${some} things`, ...out].slice(0, 12).join("; "));
  },
  async "an evil company name does nothing"() {
    const D = real(d => { for (const t of d.modes.long.tickets) { t.name = "<img src=x onerror=\"document.title='bad'\">"; t.why = ["</script><script>document.title='bad'</script>"]; } });
    const p = await open("evil", page("evil", D), {seed: L}); await p.waitForTimeout(150);
    say("an evil company name does nothing", await p.title() === "StockPrediction"); await p.context().close();
  },
};
/* the locked page the way phones open it: unlock, every screen, one stock. Nothing may ever be wider than the screen, not even while it moves */
const PHONES = {
  "small iPhone": {w: 320}, "iPhone": {}, "Android": {like: "Galaxy S9+"}, "a space at the end": {typed: PHRASE + " "}, "a wrong try first": {wrong: "A long sentence"},
  "iPhone from 2021": {w: 375, before: "delete window.DecompressionStream; delete Blob.prototype.stream; delete HTMLDialogElement.prototype.showModal; delete HTMLDialogElement.prototype.close;"},
  "storage that never answers": {before: "indexedDB.open = () => ({});"},
  "no storage": {before: "for (const k of ['indexedDB', 'localStorage']) Object.defineProperty(window, k, {get() { throw Error('blocked'); }});"},
  "a browser that is too old": {before: "delete window.matchMedia;", stop: "isn't the reason"},
};
for (const [name, {w, like = "iPhone 13", before, typed = PHRASE, wrong, stop}] of Object.entries(PHONES)) acts["phone: " + name] = async () => {
  const c = await browser.newContext({...devices[like], ...(w && {viewport: {width: w, height: 600}})}), p = await c.newPage(), errors = [], wide = [];
  p.setDefaultTimeout(9000); p.on("pageerror", e => errors.push(e.message));
  if (before) await p.addInitScript(before);
  await p.clock.setFixedTime(new Date(NOW));
  await p.goto(WEB); await p.waitForSelector("#pw");
  if (wrong) {
    await p.fill("#pw", wrong); await p.tap("form .main"); await p.getByText("didn't work").waitFor(); await p.check("#seen");
    say(`phone: ${name}: what was typed stays, and can be seen`, await p.inputValue("#pw") === wrong && await p.getAttribute("#pw", "type") === "text");
  }
  await p.fill("#pw", typed); await p.tap("form .main");
  if (stop) { await p.getByText(stop).waitFor(); say(`phone: ${name}`, true); return c.close(); }
  await p.tap("[data-pick=long]"); await p.waitForSelector("nav.tabs");
  await p.evaluate(() => { window.most = 0; (function look() { window.most = Math.max(window.most, innerWidth, document.scrollingElement.scrollWidth); requestAnimationFrame(look); })(); });
  for (const t of ["board", "ideas", "booms", "ipos", "report", "settings", "tickets", "ideas"]) { await p.tap(`[data-go=${t}]`); await p.waitForSelector(`[data-go=${t}][aria-current]`); await p.waitForTimeout(120); }
  await p.tap("[data-go=tickets]"); await p.tap("#plain [data-go=offers]"); await p.waitForSelector("h1:text('Special offers')"); await p.waitForTimeout(120); await p.tap("[data-go=ideas]"); await p.waitForSelector("[data-go=ideas][aria-current]");
  const full = p.viewportSize().width, most = await p.evaluate(() => window.most);
  if (most > full) wide.push(`${most} wide on a ${full} screen`);
  await p.locator("[data-stock]").first().tap(); await p.waitForSelector("#dlg[open]");
  const b = await p.locator("[data-act=close]").boundingBox();
  if (b.y < 0 || b.x + b.width > full) wide.push("the Close button is off the screen");
  await p.tap("[data-act=close]"); await p.waitForSelector("#dlg:not([open])", {state: "attached"});
  await p.tap("[data-go=tickets]"); await p.tap("[data-mode=long]"); await p.locator("[data-copy]").first().tap(); await p.tap(".ask .main"); await p.waitForSelector("[data-undo]"); await p.tap("[data-undo]"); await p.waitForSelector("[data-undo]", {state: "detached"});
  say(`phone: ${name}`, !errors.length && !wide.length, [...errors, ...wide].join("; "));
  await c.close();
};
for (const [n, f] of Object.entries(acts)) if (n.includes(only)) jobs.unshift(() => f().catch(e => fail(n, e.message.split("\n")[0])));
const width = Math.max(2, Math.min(8, os.cpus().length + 1));
await Promise.all(Array.from({length: width}, async () => { for (let j; j = jobs.shift();) await j().catch(e => fail("?", e.message)); }));
await browser.close(); server.close(); fs.rmSync(TMP, {recursive: true});
const size = fs.statSync(DEMO).size;
if (size > 3e6) fail("size", `${size} bytes`);
console.log(bad.length ? `\n${bad.length} problems:\n` + [...new Set(bad)].join("\n") : `\nEvery state looks right. ${Object.keys(states).length} states, 4 pictures each, in data/app_check/. The page is ${Math.round(size / 1000)} KB.`);
process.exit(bad.length ? 1 : 0);
