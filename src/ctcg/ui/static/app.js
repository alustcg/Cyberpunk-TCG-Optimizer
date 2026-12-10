"use strict";
// Cyberpunk TCG Optimizer - local web app (no dependencies).
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => Array.from(root.querySelectorAll(s));
function h(tag, attrs, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v !== false && v != null) e.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat()) if (kid != null) e.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  return e;
}
async function api(path, body) {
  const res = await fetch(path, body === undefined ? undefined :
    { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await res.json();
  if (data && data.error) throw new Error(data.error);
  return data;
}
function showError(e) {
  const box = $("#error");
  box.textContent = String(e && e.message ? e.message : e);
  box.hidden = false;
  clearTimeout(showError.t);
  showError.t = setTimeout(() => { box.hidden = true; }, 8000);
}
const guard = fn => async (...a) => { try { return await fn(...a); } catch (e) { showError(e); } };
const agentLabel = a => {
  const base = a.split("@")[0], model = a.includes("@") ? " + " + a.split("@")[1].split(/[\\/]/).pop() : "";
  return base + model + (base.startsWith("mc") ? "  (experimental: currently weaker than greedy)" : "");
};
const imgUrl = id => "/api/card_image?id=" + encodeURIComponent(id);

const S = { cards: [], byName: {}, byId: {}, decks: [], agents: [],
            deck: { legends: [], main: {}, sideboard: {} }, legalSet: null, trace: null, frame: 0, timer: null, run: null };

// ---------------------------------------------------------------- hover preview
function hoverable(node, cardId) {
  node.addEventListener("mouseenter", () => { const p = $("#hover"); $("img", p).src = imgUrl(cardId); p.hidden = false; });
  node.addEventListener("mousemove", ev => {
    const p = $("#hover");
    p.style.left = Math.min(ev.clientX + 18, window.innerWidth - 280) + "px";
    p.style.top = Math.max(8, Math.min(ev.clientY - 120, window.innerHeight - 380)) + "px";
  });
  node.addEventListener("mouseleave", () => { $("#hover").hidden = true; });
  return node;
}
const idOf = name => (S.byName[name] || {}).id || name;

// ------------------------------------------------------------------------ tabs
function showTab(name) {
  $$("#tabs button").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  $$(".tab").forEach(t => { t.hidden = t.id !== "tab-" + name; });
  if (name === "optim") refreshRuns();
  if (name === "game") fillGameSelects();
}

// ----------------------------------------------------------------- card browser
function cardInfoLines(c) {
  const bits = [c.type];
  if (c.cost != null) bits.push("cost " + c.cost);
  if (c.power != null) bits.push((c.type === "Gear" ? "power " + (c.power >= 0 ? "+" : "") : "power ") + c.power);
  if (c.ram != null) bits.push("RAM " + c.ram + " " + (c.colour || ""));
  if (c.sell) bits.push("sellable");
  return bits.join(" | ");
}
function showCardDetail(c) {
  const d = $("#c-detail");
  d.replaceChildren(h("img", { src: imgUrl(c.id), alt: c.name }), h("h3", {}, c.name),
    h("div", { class: "muted" }, cardInfoLines(c)),
    c.traits.length ? h("div", {}, "Traits: " + c.traits.join(", ")) : null,
    c.keywords.length ? h("div", {}, "Keywords: " + c.keywords.join(", ")) : null,
    h("p", {}, c.text || "(no rules text)"));
}
function renderCards() {
  const q = $("#c-search").value.toLowerCase(), type = $("#c-type").value, col = $("#c-colour").value, sell = $("#c-sell").checked;
  const rows = S.cards.filter(c => (!type || c.type === type) && (!col || c.colour === col) && (!sell || c.sell) &&
    (!q || (c.name + " " + c.text + " " + c.traits.join(" ")).toLowerCase().includes(q)));
  $("#c-count").textContent = rows.length + " cards";
  $("#c-grid").replaceChildren(...rows.map(c => {
    const t = h("div", { class: "tile", "data-id": c.id, onclick: () => { $$(".tile.sel").forEach(x => x.classList.remove("sel")); t.classList.add("sel"); showCardDetail(c); } },
      h("img", { src: imgUrl(c.id), loading: "lazy", alt: c.name }), h("small", {}, c.name));
    return t;
  }));
}

// ------------------------------------------------------------------ deck builder
const total = (d, name) => (d.main[name] || 0) + (d.sideboard[name] || 0);
const sum = o => Object.values(o).reduce((a, b) => a + b, 0);
function bump(zone, name, n) { S.deck[zone][name] = (S.deck[zone][name] || 0) + n; if (S.deck[zone][name] <= 0) delete S.deck[zone][name]; }
function addCard(zone, name) {
  const c = S.byName[name];
  if (!c) return;
  if (c.type === "Legend") return addLegend(name);
  if (total(S.deck, name) >= 3) return showError("At most 3 copies of " + name + " (main deck and sideboard together).");
  bump(zone, name, 1); deckChanged();
}
function addLegend(name) {
  if (S.deck.legends.includes(name)) return;
  if (S.deck.legends.length >= 3) return showError("A deck has exactly 3 Legends; remove one first.");
  S.deck.legends.push(name); deckChanged(true);
}
function deckRow(name, zone) {
  const c = S.byName[name] || { type: "?", cost: "", ram: "", colour: "" };
  const other = zone === "main" ? "sideboard" : "main";
  return h("div", { class: "row" },
    hoverable(h("span", { class: "name" }, name), idOf(name)),
    h("span", { class: "meta" }, c.type + (c.cost != null ? " c" + c.cost : "") + (c.ram != null ? " " + c.ram + (c.colour || "")[0] : "")),
    h("button", { title: "remove one", onclick: () => { bump(zone, name, -1); deckChanged(); } }, "-"),
    h("b", {}, S.deck[zone][name]),
    h("button", { title: "add one", onclick: () => addCard(zone, name) }, "+"),
    h("button", { title: "move one to " + other, onclick: () => { bump(zone, name, -1); bump(other, name, 1); deckChanged(); } }, zone === "main" ? "->S" : "->M"));
}
function renderDeck() {
  $("#d-legends").replaceChildren(...S.deck.legends.map((n, i) => hoverable(
    h("span", { class: "chip up" }, n + " ", h("button", { title: "remove", onclick: () => { S.deck.legends.splice(i, 1); deckChanged(true); } }, "x")), idOf(n))),
    ...(S.deck.legends.length < 3 ? [h("span", { class: "chip down" }, "pick " + (3 - S.deck.legends.length) + " more from the card list")] : []));
  const names = o => Object.keys(o).sort((a, b) => (S.byName[a] || {}).type?.localeCompare((S.byName[b] || {}).type || "") || a.localeCompare(b));
  $("#d-main").replaceChildren(...names(S.deck.main).map(n => deckRow(n, "main")));
  $("#d-side").replaceChildren(...names(S.deck.sideboard).map(n => deckRow(n, "sideboard")));
  $("#d-main-n").textContent = "(" + sum(S.deck.main) + " cards, 40-50)";
  $("#d-side-n").textContent = "(" + sum(S.deck.sideboard) + " cards, 0 or 7)";
}
function renderPool() {
  const q = $("#p-search").value.toLowerCase(), type = $("#p-type").value, only = $("#p-legal").checked;
  const rows = S.cards.filter(c => (!type || c.type === type) && (!q || (c.name + " " + c.text).toLowerCase().includes(q)) &&
    (!only || c.type === "Legend" || !S.legalSet || S.legalSet.has(c.name))).slice(0, 300);
  $("#p-list").replaceChildren(...rows.map(c => h("div", { class: "row" },
    hoverable(h("span", { class: "name" }, c.name), c.id), h("span", { class: "meta" }, cardInfoLines(c).split(" | ").slice(1, 3).join(" ")),
    c.type === "Legend" ? h("button", { onclick: () => addLegend(c.name) }, "+ Legend")
      : [h("button", { onclick: () => addCard("main", c.name) }, "+ main"), h("button", { onclick: () => addCard("sideboard", c.name) }, "+ side")])));
}
let checkTimer = null;
function deckChanged(legendsChanged) {
  renderDeck();
  clearTimeout(checkTimer);
  checkTimer = setTimeout(guard(async () => {
    if (legendsChanged) await refreshLegal();
    const r = await api("/api/deck/check", { deck: S.deck });
    const lim = Object.entries(r.ram_limits).map(([k, v]) => k + " " + v).join(", ") || "choose 3 Legends";
    $("#d-check").replaceChildren(
      h("div", { class: r.legal ? "ok" : "bad" }, r.legal ? "Legal deck" : "Not legal yet"),
      ...r.issues.map(i => h("div", { class: "bad" }, i)),
      h("div", { class: "muted" }, "RAM limits: " + lim),
      h("div", { class: "muted" }, "Main: " + r.main + " cards (" + Object.entries(r.by_type).map(([k, v]) => v + " " + k).join(", ") + "), sellable " + r.sellable),
      h("div", { class: "muted" }, "Cost curve: " + Object.entries(r.curve).sort().map(([k, v]) => k + ":" + v).join("  ")));
  }), 150);
}
async function refreshLegal() {
  if (S.deck.legends.length === 3) { S.legalSet = new Set((await api("/api/deck/legal", { legends: S.deck.legends })).cards); }
  else S.legalSet = null;
  renderPool();
}
async function refreshDecks() {
  S.decks = await api("/api/decks");
  $("#d-load").replaceChildren(h("option", { value: "" }, "Load a deck..."),
    ...S.decks.map(d => h("option", { value: d.name }, d.name + (d.legal ? "" : " (illegal)"))));
  fillGameSelects();
}
async function loadDeck(name) {
  const d = await api("/api/deck?name=" + encodeURIComponent(name));
  S.deck = { legends: d.legends || [], main: d.main || {}, sideboard: d.sideboard || {} };
  $("#d-name").value = d.name; deckChanged(true);
}
function initDecks() {
  $("#p-search").addEventListener("input", renderPool);
  $("#p-type").addEventListener("change", renderPool);
  $("#p-legal").addEventListener("change", renderPool);
  $("#d-load").addEventListener("change", guard(async e => { if (e.target.value) await loadDeck(e.target.value); }));
  $("#d-save").addEventListener("click", guard(async () => {
    const name = $("#d-name").value.trim();
    if (!name) return showError("Give the deck a name first.");
    await api("/api/deck", { name, deck: S.deck }); await refreshDecks(); $("#d-load").value = name;
  }));
  $("#d-delete").addEventListener("click", guard(async () => {
    const name = $("#d-load").value || $("#d-name").value.trim();
    if (name) { await api("/api/deck/delete", { name }); await refreshDecks(); }
  }));
  $("#d-new").addEventListener("click", () => { S.deck = { legends: [], main: {}, sideboard: {} }; $("#d-name").value = ""; deckChanged(true); });
  $("#d-random").addEventListener("click", guard(async () => {
    const d = await api("/api/deck/random", { legends: S.deck.legends.length === 3 ? S.deck.legends : null });
    S.deck = { legends: d.legends, main: d.main, sideboard: d.sideboard }; deckChanged(true);
  }));
  $("#d-export").addEventListener("click", () => { const t = $("#d-json"); t.hidden = false; t.value = JSON.stringify(S.deck, null, 1); });
  $("#d-import").addEventListener("click", guard(async () => {
    const t = $("#d-json");
    if (t.hidden || !t.value.trim()) { t.hidden = false; return showError("Paste deck JSON into the box, then press Import again."); }
    const d = JSON.parse(t.value);
    S.deck = { legends: d.legends || [], main: d.main || {}, sideboard: d.sideboard || {} }; deckChanged(true);
  }));
  renderDeck(); renderPool();
}

// ------------------------------------------------------------------- game viewer
function fillGameSelects() {
  const decks = ["random", ...S.decks.map(d => d.name)];
  for (const id of ["#g-deck0", "#g-deck1"]) {
    const el = $(id), keep = el.value;
    el.replaceChildren(...decks.map(n => h("option", { value: n }, n === "random" ? "random deck" : n)));
    if (decks.includes(keep)) el.value = keep;
  }
  for (const id of ["#g-agent0", "#g-agent1"]) {
    const el = $(id), keep = el.value;
    el.replaceChildren(...S.agents.map(a => h("option", { value: a }, agentLabel(a))));
    if (S.agents.includes(keep)) el.value = keep; else if (S.agents.includes("greedy")) el.value = "greedy";
  }
}
const deckRef = (sel, seed, slot) => { const v = $(sel).value; return v === "random" ? "random:" + (seed * 2 + slot) : v; };
async function playGame() {
  $("#g-status").textContent = "playing...";
  try {
    const seed = parseInt($("#g-seed").value || "1", 10);
    S.trace = await api("/api/game/play", { deck0: deckRef("#g-deck0", seed, 0), deck1: deckRef("#g-deck1", seed, 1),
      agent0: $("#g-agent0").value, agent1: $("#g-agent1").value, seed, first: $("#g-first").value, explain: $("#g-explain").checked });
    $("#g-view").hidden = false;
    const n = S.trace.frames.length;
    $("#g-slider").max = String(n - 1);
    $("#g-log").replaceChildren(...S.trace.frames.map((f, i) => h("div", { class: "p" + f.player, "data-i": i, onclick: () => goFrame(i) },
      "T" + f.turn + " P" + f.player + ": " + f.action)));
    goFrame(0);
    $("#g-status").textContent = S.trace.winner == null ? "draw (" + S.trace.result + ")" : "player " + S.trace.winner + " won (" + S.trace.result + ") in " + S.trace.turns + " turns";
  } catch (e) { $("#g-status").textContent = ""; showError(e); }
}
function cardChip(name, cls) { return hoverable(h("span", { class: "chip " + cls }, name), idOf(name)); }
function renderSide(p, st, label, active) {
  const me = st.players[p], hands = $("#g-hands").checked;
  return h("div", { class: "board-side" + (st.active === p ? " active" : "") },
    h("h4", {}, "Player " + p + " (" + label + ")" + (st.turn_player === p ? "  - their turn" : "")),
    h("div", {}, "Gigs: ", ...me.gigs.map(g => h("span", { class: "die" + (g.value === g.sides ? " max" : g.value === 1 ? " min" : "") }, "d" + g.sides + "=" + g.value)),
      me.gigs.length ? "  street cred " + me.street : "  (no Gigs)", h("span", { class: "muted" }, "   fixer: " + (me.fixer.map(s => "d" + s).join(" ") || "empty"))),
    h("div", { class: "chips" }, "Legends: ", ...me.legends.map(l => l.face_up ? cardChip(l.name + (l.spent ? " (spent)" : ""), "up" + (l.spent ? " spent" : ""))
      : hoverable(h("span", { class: "chip down" }, "face-down" + (l.spent ? " (spent)" : "") + (hands ? ": " + l.name : "")), l.id))),
    h("div", {}, ...(me.field.length ? me.field.map(u => hoverable(h("span", { class: "unit" + (u.spent ? " spent" : "") },
      h("div", {}, u.name), h("div", {}, h("span", { class: "pw" }, "power " + u.power), u.lag ? " (lag)" : "", u.legend ? " (Legend)" : ""),
      u.gear.length ? h("div", { class: "muted" }, "gear: " + u.gear.join(", ")) : null), u.id)) : [h("span", { class: "muted" }, "no Units")])),
    h("div", { class: "muted" }, "Eddies " + me.eddies_ready + "/" + me.eddies + "   deck " + me.deck + "   trash " + me.trash_n + "   removed " + me.removed_n),
    hands ? h("div", { class: "chips" }, "Hand: ", ...me.hand.map(c => cardChip(c.name, ""))) : h("div", { class: "muted" }, "Hand: " + me.hand.length + " cards"));
}
function goFrame(i) {
  if (!S.trace) return;
  i = Math.max(0, Math.min(S.trace.frames.length - 1, i));
  S.frame = i;
  const f = S.trace.frames[i], st = f.state;
  $("#g-slider").value = String(i);
  $("#g-pos").textContent = "step " + i + " / " + (S.trace.frames.length - 1) + "  turn " + st.turn + "  " + st.phase;
  $("#g-board").replaceChildren(renderSide(0, st, S.trace.agents[0]), renderSide(1, st, S.trace.agents[1]));
  const dec = [h("div", {}, h("b", {}, "P" + f.player + ": " + f.action)), h("div", { class: "muted" }, f.options + " legal option(s)")];
  if (st.decision) dec.push(h("div", { class: "muted" }, "Effect decision: " + (st.decision.prompt || "") + " [" + st.decision.labels.join(" | ") + "]"));
  if (f.scores) {
    const max = Math.max(...f.scores.map(s => s.score)), min = Math.min(...f.scores.map(s => s.score)), span = (max - min) || 1;
    dec.push(h("div", { class: "muted" }, "Candidates the agent weighed (higher is better):"));
    for (const s of f.scores) dec.push(h("div", {}, (s.chosen ? "> " : "  ") + s.action + "  (" + s.score + ")",
      h("div", { class: "bar" + (s.chosen ? " chosen" : ""), style: "width:" + Math.round(10 + 90 * (s.score - min) / span) + "%" })));
  }
  $("#g-decision").replaceChildren(...dec);
  $$("#g-log div").forEach(d => d.classList.toggle("cur", Number(d.dataset.i) === i));
  const cur = $("#g-log div.cur"); if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "nearest" });
}
function togglePlay() {
  if (S.timer) { clearInterval(S.timer); S.timer = null; $("#g-playpause").textContent = "Play"; return; }
  $("#g-playpause").textContent = "Pause";
  S.timer = setInterval(() => { if (!S.trace || S.frame >= S.trace.frames.length - 1) return togglePlay(); goFrame(S.frame + 1); }, 450);
}
function initGame() {
  $("#g-play").addEventListener("click", playGame);
  $("#g-prev").addEventListener("click", () => goFrame(S.frame - 1));
  $("#g-next").addEventListener("click", () => goFrame(S.frame + 1));
  $("#g-playpause").addEventListener("click", togglePlay);
  $("#g-slider").addEventListener("input", e => goFrame(parseInt(e.target.value, 10)));
  $("#g-hands").addEventListener("change", () => goFrame(S.frame));
}

// -------------------------------------------------------------------- optimiser
const OPT_FIELDS = [["name", "Run name", "run1"], ["fmt", "Format", "bo3"], ["agent", "Agent", "greedy"], ["population", "Population", 8],
  ["offspring", "Offspring", 8], ["generations", "Generations", 30], ["gauntlet", "Gauntlet size", 8], ["matches", "Matches per pair", 3],
  ["holdout", "Holdout decks", 12], ["holdout-matches", "Holdout matches per deck", 8], ["workers", "Workers (CPU cores)", ""], ["seed", "Seed", 1]];
function initOptim() {
  $("#o-form").replaceChildren(...OPT_FIELDS.flatMap(([k, label, v]) => {
    const input = k === "fmt" ? h("select", { id: "o-" + k }, h("option", {}, "bo3"), h("option", {}, "bo1"))
      : k === "agent" ? h("select", { id: "o-" + k }, ...S.agents.map(a => h("option", { value: a }, agentLabel(a))))
      : h("input", { id: "o-" + k, value: v });
    return [h("label", { for: "o-" + k }, label), input];
  }));
  $("#o-start").addEventListener("click", guard(async () => {
    const body = {};
    for (const [k] of OPT_FIELDS) body[k] = $("#o-" + k).value;
    await api("/api/optim/start", body); await refreshRuns(); await selectRun(body.name);
  }));
  $("#o-stop").addEventListener("click", guard(async () => { if (S.run) { await api("/api/optim/stop", { name: S.run }); await refreshRuns(); } }));
  setInterval(() => { if (!$("#tab-optim").hidden) refreshRuns(); }, 5000);
}
async function refreshRuns() {
  try {
    const runs = await api("/api/optim/runs");
    $("#o-runs").replaceChildren(...runs.map(r => h("div", { class: "row", onclick: () => selectRun(r.name) },
      h("span", { class: "name" }, r.name), h("span", { class: "meta" }, (r.running ? "running" : r.done ? "done" : "stopped") + ", gen " + r.generations + (r.best != null ? ", best " + r.best : "")))));
    if (S.run) await selectRun(S.run, true);
  } catch (e) { showError(e); }
}
function lineChart(svg, series) {
  const W = 640, H = 260, L = 40, B = 24, T = 10, R = 10;
  const pts = series.flatMap(s => s.points);
  svg.replaceChildren();
  const ns = "http://www.w3.org/2000/svg";
  const mk = (tag, a) => { const e = document.createElementNS(ns, tag); for (const [k, v] of Object.entries(a)) e.setAttribute(k, v); return e; };
  if (!pts.length) return;
  const xmax = Math.max(...pts.map(p => p.x), 1), x = v => L + (W - L - R) * (xmax === 1 ? 0.5 : (v - 1) / (xmax - 1)), y = v => T + (H - T - B) * (1 - v);
  for (const t of [0, 0.25, 0.5, 0.75, 1]) {
    svg.append(mk("line", { x1: L, x2: W - R, y1: y(t), y2: y(t), stroke: "#25304a" }));
    const lab = mk("text", { x: 4, y: y(t) + 4 }); lab.textContent = t.toFixed(2); svg.append(lab);
  }
  series.forEach((s, k) => {
    if (!s.points.length) return;
    svg.append(mk("polyline", { fill: "none", stroke: s.color, "stroke-width": 2, points: s.points.map(p => x(p.x) + "," + y(p.y)).join(" ") }));
    s.points.forEach(p => svg.append(mk("circle", { cx: x(p.x), cy: y(p.y), r: 3, fill: s.color })));
    const lab = mk("text", { x: L + 10 + k * 110, y: H - 6 }); lab.textContent = s.name; lab.setAttribute("style", "fill:" + s.color); svg.append(lab);
  });
}
async function selectRun(name, quiet) {
  S.run = name;
  const r = await api("/api/optim/run?name=" + encodeURIComponent(name));
  $("#o-title").textContent = r.name + (r.running ? "  (running)" : "");
  const hist = r.history;
  lineChart($("#o-chart"), [
    { name: "best", color: "#00e5ff", points: hist.filter(x => x.best != null).map(x => ({ x: x.generation, y: x.best })) },
    { name: "mean", color: "#ff2bd6", points: hist.filter(x => x.mean != null).map(x => ({ x: x.generation, y: x.mean })) },
    { name: "holdout", color: "#fcee0a", points: hist.filter(x => x.holdout != null).map(x => ({ x: x.generation, y: x.holdout })) }]);
  const box = $("#o-best"); box.replaceChildren();
  if (r.best) {
    const d = r.best.best_deck;
    box.append(h("h3", {}, "Champion" + (r.best.partial ? " so far" : "") + (r.best.holdout_winrate != null ? "  (holdout " + (r.best.holdout_winrate * 100).toFixed(1) + "% +/- " + (r.best.holdout_ci95 * 100).toFixed(1) + ")" : "")),
      h("div", { class: "chips" }, ...d.legends.map(n => cardChip(n, "up"))),
      h("div", { class: "muted" }, sum(d.main) + " main / " + sum(d.sideboard) + " sideboard cards"),
      h("button", { onclick: guard(async () => {
        const nm = r.name + "-champion"; await api("/api/deck", { name: nm, deck: d }); await refreshDecks(); await loadDeck(nm); showTab("decks"); } ) }, "Open in Deck Builder"));
  }
  $("#o-report").textContent = r.report || "(the report appears when a run finishes)";
  $("#o-log").textContent = r.log || "";
}

// -------------------------------------------------------------------------- init
async function init() {
  $$("#tabs button").forEach(b => b.addEventListener("click", () => showTab(b.dataset.tab)));
  ["#c-search", "#c-type", "#c-colour", "#c-sell"].forEach(s => $(s).addEventListener("input", renderCards));
  try {
    const [info, cards, agents] = await Promise.all([api("/api/info"), api("/api/cards"), api("/api/agents")]);
    S.cards = cards; S.agents = agents;
    for (const c of cards) { S.byName[c.name] = c; S.byId[c.id] = c; }
    $("#status").textContent = info.cards + " cards, " + info.images + " images found";
    renderCards(); initDecks(); initGame(); initOptim();
    await refreshDecks();
  } catch (e) { showError(e); }
}
init();
