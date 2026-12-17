// Drives the real web app in a simulated browser (jsdom) against a running server.
// usage: node ui_smoke.js http://127.0.0.1:PORT   (needs: npm install jsdom)
const { JSDOM } = require("jsdom");
const base = process.argv[2];
const sleep = ms => new Promise(r => setTimeout(r, ms));
let failures = 0;
const check = (cond, msg) => { console.log((cond ? "ok   " : "FAIL ") + msg); if (!cond) failures++; };
async function until(fn, ms = 20000) { const t = Date.now(); while (Date.now() - t < ms) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(100); } return null; }

(async () => {
  const errors = [];
  const dom = await JSDOM.fromURL(base + "/", {
    runScripts: "dangerously", resources: "usable", pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = (u, o) => fetch(new URL(u, base), o);
      window.addEventListener("error", e => errors.push(String(e.message)));
      window.Element.prototype.scrollIntoView = function () {};
    }
  });
  const w = dom.window, d = w.document, $ = s => d.querySelector(s), $$ = s => Array.from(d.querySelectorAll(s));
  const click = el => el.dispatchEvent(new w.MouseEvent("click", { bubbles: true }));
  const set = (el, v) => { el.value = v; el.dispatchEvent(new w.Event("input", { bubbles: true })); el.dispatchEvent(new w.Event("change", { bubbles: true })); };

  // ---- cards
  check(await until(() => $$("#c-grid .tile").length === 150), "card browser shows all 150 cards");
  set($("#c-type"), "Legend");
  check($$("#c-grid .tile").length === 26, "type filter shows the 26 Legends");
  set($("#c-type"), ""); set($("#c-search"), "Adam Smasher");
  check($$("#c-grid .tile").length >= 2, "text search finds Adam Smasher cards");
  click($("#c-grid .tile"));
  check($("#c-detail h3") && $("#c-detail h3").textContent.includes("Adam Smasher"), "clicking a card shows its details");
  check($("#c-detail img").getAttribute("src").startsWith("/api/card_image?id="), "card detail uses the image endpoint");
  set($("#c-search"), "");

  // ---- deck builder
  click($('#tabs button[data-tab="decks"]'));
  check(!$("#tab-decks").hidden && $("#tab-cards").hidden, "tab switching works");
  click($("#d-random"));
  check(await until(() => $("#d-check") && $("#d-check").textContent.includes("Legal deck")), "random deck is legal");
  check($$("#d-legends .chip.up").length === 3, "three Legends are shown");
  const mainRows = $$("#d-main .row").length;
  check(mainRows >= 10, "main deck rows listed (" + mainRows + ")");
  check($("#d-main-n").textContent.includes("40 cards"), "main deck count shown");
  set($("#d-name"), "ui-test-deck"); click($("#d-save"));
  check(await until(() => $$("#d-load option").some(o => o.value === "ui-test-deck")), "saved deck appears in the load list");
  click($("#d-new"));
  check($$("#d-legends .chip.up").length === 0, "new deck clears the Legends");
  set($("#d-load"), "ui-test-deck");
  check(await until(() => $$("#d-legends .chip.up").length === 3), "loading a saved deck restores it");
  const plus = $("#d-main .row button[title='add one']"); const before = $("#d-main .row b").textContent;
  click(plus);
  check($("#d-main .row b").textContent !== before || $("#error").hidden === false, "+ either adds a copy or explains the 3-copy limit");

  // ---- game viewer
  click($('#tabs button[data-tab="game"]'));
  check(await until(() => $$("#g-deck0 option").some(o => o.value === "ui-test-deck")), "saved decks are offered in the game viewer");
  set($("#g-deck0"), "ui-test-deck"); set($("#g-deck1"), "random"); set($("#g-agent0"), "random"); set($("#g-agent1"), "random");
  set($("#g-seed"), "4"); click($("#g-play"));
  check(await until(() => !$("#g-view").hidden, 30000), "a game is played and the viewer opens");
  check($$("#g-board .board-side").length === 2, "board shows both players");
  const max = parseInt($("#g-slider").max, 10);
  check(max > 20, "game has many steps (" + max + ")");
  click($("#g-next")); click($("#g-next"));
  check($("#g-pos").textContent.includes("step 2"), "stepping forward works");
  set($("#g-slider"), String(max)); 
  check($("#g-decision").textContent.includes("Game over"), "last step shows the result");
  check($$("#g-log div").length === max + 1, "log lists every step");
  check($("#g-status").textContent.includes("won") || $("#g-status").textContent.includes("draw"), "result shown");
  set($("#g-agent0"), "greedy"); set($("#g-explain"), "on"); $("#g-explain").checked = true;

  // ---- optimiser
  click($('#tabs button[data-tab="optim"]'));
  check($$("#o-form input, #o-form select").length >= 10, "optimiser form rendered");
  set($("#o-name"), "ui-smoke"); set($("#o-agent"), "random"); set($("#o-population"), "3"); set($("#o-offspring"), "3");
  set($("#o-generations"), "2"); set($("#o-gauntlet"), "2"); set($("#o-matches"), "1"); set($("#o-holdout"), "2");
  set($("#o-holdout-matches"), "1"); set($("#o-workers"), "1");
  click($("#o-start"));
  check(await until(() => $$("#o-runs .row").some(r => r.textContent.includes("ui-smoke"))), "run appears in the list");
  check(await until(() => $("#o-chart polyline"), 60000), "chart is drawn once generations finish");
  check(await until(() => $("#o-best button"), 60000), "champion deck is shown with an 'Open in Deck Builder' button");
  check(errors.length === 0, "no JavaScript errors (" + errors.join("; ") + ")");
  console.log(failures ? failures + " FAILED" : "ALL UI CHECKS PASSED");
  process.exit(failures ? 1 : 0);
})().catch(e => { console.error("harness error", e); process.exit(2); });
