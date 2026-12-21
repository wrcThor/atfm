{
const C = window.ATFM;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => n.toLocaleString("de-DE");
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`; };

// Fragen an die Community: OSM-Schluessel, Frage, Antworten [Wert, Text]
const Q = [
  {k:"bottle", q:"Lassen sich Flaschen füllen?", o:[["yes","Ja"],["no","Nein"]]},
  {k:"seasonal", q:"Im Winter abgestellt?", o:[["yes","Ja, nur im Sommer"],["no","Nein, ganzjährig"]]},
  {k:"wheelchair", q:"Mit Rollstuhl erreichbar?", o:[["yes","Ja"],["limited","Eingeschränkt"],["no","Nein"]]},
  {k:"fee", q:"Kostenlos?", o:[["no","Ja, kostenlos"],["yes","Nein, kostet"]]},
  {k:"drinking_water", q:"Ist es Trinkwasser?", o:[["yes","Ja"],["no","Nein"]]},
];
const OWN = `<p class="note">Bitte melde nur, was du selbst vor Ort gesehen hast. Übernimm nichts aus anderen Karten oder Webseiten und schreib keine persönlichen Daten hinein – Meldungen sind öffentlich.</p>`;
const GAPS = ["bottle","seasonal","wheelchair","fee"];
const STATUS = [["ok","Funktioniert"],["broken","Ist defekt / kein Wasser"],["gone","Gibt es nicht mehr"]];
const LABEL = {yes:"ja",no:"nein",limited:"eingeschränkt",conditional:"bedingt",summer:"nur im Sommer",customers:"nur Kunden",private:"privat",permissive:"geduldet"};
const show = (k, v) => k === "seasonal" ? (v === "no" ? "ganzjährig" : "nur saisonal") : k === "fee" ? (v === "no" ? "kostenlos" : v === "yes" ? "kostet" : v) : (LABEL[v] || v);
const known = f => GAPS.filter(k => f.t[k]).length;

let D, map, layer, markers = {}, sel = null, placing = null;
const toast = msg => { const t = $("toast"); t.textContent = msg; t.style.display = "block"; clearTimeout(t._h); t._h = setTimeout(() => t.style.display = "none", 5000); };

// ---------- OSM-Anmeldung (OAuth2 mit PKCE, ohne Server) ----------
const store = { get: k => { try { return localStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { v == null ? localStorage.removeItem(k) : localStorage.setItem(k, v); } catch {} } };
const redirect = () => location.origin + location.pathname;
const b64u = buf => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
async function login() {
  if (!C.CLIENT_ID) { toast("Die Anmeldung ist noch nicht eingerichtet."); return; }
  const v = b64u(crypto.getRandomValues(new Uint8Array(32)));
  const ch = b64u(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(v)));
  const st = b64u(crypto.getRandomValues(new Uint8Array(16)));
  store.set("atfm_pkce", JSON.stringify({v, st, hash: location.hash}));
  location.href = `${C.OSM}/oauth2/authorize?` + new URLSearchParams({response_type:"code", client_id:C.CLIENT_ID, redirect_uri:redirect(), scope:"read_prefs write_api write_notes", code_challenge:ch, code_challenge_method:"S256", state:st});
}
async function finishLogin() {
  const p = new URLSearchParams(location.search);
  if (!p.has("code")) return;
  const s = JSON.parse(store.get("atfm_pkce") || "{}");
  history.replaceState(null, "", redirect() + (s.hash || ""));
  store.set("atfm_pkce", null);
  if (p.get("state") !== s.st) { toast("Anmeldung abgebrochen."); return; }
  const r = await fetch(`${C.OSM}/oauth2/token`, {method:"POST", body:new URLSearchParams({grant_type:"authorization_code", code:p.get("code"), redirect_uri:redirect(), client_id:C.CLIENT_ID, code_verifier:s.v})});
  if (!r.ok) { toast("Anmeldung fehlgeschlagen."); return; }
  store.set("atfm_token", (await r.json()).access_token);
}
const token = () => store.get("atfm_token");
async function api(path, opt = {}) {
  const h = {...(opt.headers || {})};
  if (token()) h.Authorization = "Bearer " + token();
  const r = await fetch(C.API + "/api/0.6/" + path, {...opt, headers: h});
  if (r.status === 401) { store.set("atfm_token", null); store.set("atfm_user", null); renderWho(); }
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r;
}
async function loadUser() {
  if (!token() || store.get("atfm_user")) return;
  try { store.set("atfm_user", (await (await api("user/details.json")).json()).user.display_name); } catch {}
}
function renderWho() {
  const u = store.get("atfm_user");
  $("who").innerHTML = u ? `<span>${esc(u)}</span> <button class="link" id="logout">Abmelden</button>` : `<button class="link" id="login" title="Mit OpenStreetMap-Konto anmelden">Anmelden</button>`;
}
document.addEventListener("click", e => {
  if (e.target.id === "login") login();
  if (e.target.id === "logout") { store.set("atfm_token", null); store.set("atfm_user", null); store.set("atfm_cs", null); renderWho(); if (sel) openF(sel); }
});

// ---------- Senden ----------
const xml = s => esc(s);
async function sendNote(lat, lon, text) {
  if (C.MODE !== "live") return {test: `Hinweis an OpenStreetMap bei ${lat.toFixed(5)}, ${lon.toFixed(5)}:\n\n${text}`};
  const r = await api("notes.json", {method:"POST", body:new URLSearchParams({lat, lon, text})});
  const n = await r.json();
  return {url: `${C.OSM}/note/${n.properties.id}`};
}
// Mehrere Aenderungen im selben Kreis landen in einem Aenderungssatz. Er bleibt offen und wird
// weiterverwendet; OpenStreetMap schliesst ihn nach einer Stunde ohne Aenderung von selbst.
async function changeset(f, comment, fresh) {
  const c = JSON.parse(store.get("atfm_cs") || "null");
  if (!fresh && c && c.k === f.k && Date.now() - c.t < 50 * 60e3) return c.id;
  if (c) await api(`changeset/${c.id}/close`, {method:"PUT"}).catch(() => {});
  const id = await (await api("changeset/create", {method:"PUT", headers:{"Content-Type":"text/xml"},
    body:`<osm><changeset><tag k="comment" v="${xml(comment)}"/><tag k="created_by" v="atfm.de"/><tag k="hashtags" v="${xml(C.HASHTAG)}"/><tag k="source" v="survey"/></changeset></osm>`})).text();
  store.set("atfm_cs", JSON.stringify({id, k: f.k, t: Date.now()}));
  return id;
}
async function sendTags(f, changes, fresh) {
  const id = f.id.slice(1);
  const comment = `Trinkbrunnen-Angaben ergänzt über atfm.de ${C.HASHTAG} ${C.WIKI}`;
  if (C.MODE !== "live") return {test: `Änderungssatz „${comment}“\nnode ${id}:\n` + Object.entries(changes).map(([k, v]) => `  ${k}=${v}`).join("\n")};
  const cs = await changeset(f, comment, fresh);
  const node = (await (await api(`node/${id}.json`)).json()).elements[0];
  const tags = {...node.tags, ...changes};
  const body = `<osm><node id="${id}" version="${node.version}" changeset="${cs}" lat="${node.lat}" lon="${node.lon}">` +
    Object.entries(tags).map(([k, v]) => `<tag k="${xml(k)}" v="${xml(v)}"/>`).join("") + `</node></osm>`;
  try {
    await api(`node/${id}`, {method:"PUT", headers:{"Content-Type":"text/xml"}, body});
  } catch (err) {
    if (!fresh && /^409 .*changeset.*closed/is.test(err.message)) return sendTags(f, changes, true);
    throw err;
  }
  store.set("atfm_cs", JSON.stringify({id: cs, k: f.k, t: Date.now()}));
  Object.assign(f.t, changes);
  return {url: `${C.OSM}/changeset/${cs}`};
}

// ---------- Darstellung ----------
const region = id => D.regions.find(r => r.id === id);
const nameOf = f => f.t.name || (f.t.natural === "spring" ? "Quelle" : "Trinkbrunnen") + (f.o ? " in " + f.o : "");
function pct(list) { return list.length ? Math.round(100 * list.reduce((s, f) => s + known(f), 0) / (list.length * GAPS.length)) : 0; }

function renderFigs() {
  const all = D.fountains, gapsB = all.filter(f => !f.t.bottle).length, done = all.filter(f => known(f) === GAPS.length).length;
  $("figs").innerHTML = [
    [fmt(all.length), "Trinkbrunnen"],
    [fmt(D.regions.filter(r => r.n).length), "Kreise und Städte"],
    [fmt(gapsB), "ohne Angabe zur Flaschenfüllung", "acc"],
    [fmt(done), "mit allen Angaben"],
  ].map(([b, s, c]) => `<div class="${c || ""}"><b>${b}</b><span>${s}</span></div>`).join("");
  const d = new Date(D.generated);
  $("stamp").textContent = "Stand der Daten: " + d.toLocaleString("de-DE", {dateStyle:"medium", timeStyle:"short"});
}
function renderRegions() {
  const by = {};
  for (const r of D.regions) if (r.n) (by[r.state] ??= []).push(r);
  $("regions").innerHTML = Object.entries(by).map(([st, rs]) =>
    `<h3 class="state">${esc(st)} <small>${fmt(rs.reduce((s, r) => s + r.n, 0))} Brunnen</small></h3><div class="rgrid">` +
    rs.map(r => { const p = pct(D.fountains.filter(f => f.k === r.id));
      return `<a class="reg" href="#k-${esc(r.id)}"><span class="nm">${esc(r.name)}</span><small>${r.n}</small><span class="bar" title="${p} % vollständig"><i style="width:${p}%"></i></span></a>`; }).join("") +
    `</div>`).join("");
}
function panelHome() {
  sel = null;
  const worst = D.regions.filter(r => r.n >= 5).map(r => ({r, p: pct(D.fountains.filter(f => f.k === r.id))})).sort((a, b) => a.p - b.p).slice(0, 5);
  $("panel").innerHTML = `<h2 style="margin-top:0">Brunnen antippen und ergänzen</h2>
    <p>Pink umrandete Punkte haben Lücken. Volle Punkte sind vollständig beschrieben, braune laufen nur im Sommer.</p>
    <h3>Hier fehlt am meisten</h3><div>${worst.map(({r, p}) => `<a class="reg" href="#k-${esc(r.id)}"><span class="nm">${esc(r.name)}</span><small>${p} %</small><span class="bar"><i style="width:${p}%"></i></span></a>`).join("")}</div>
    <p><button class="btn sec" id="newBtn2">Neuen Brunnen melden</button></p>`;
}
function panelRegion(id) {
  const r = region(id); if (!r) return panelHome();
  sel = null;
  const fs = D.fountains.filter(f => f.k === id);
  $("panel").innerHTML = `<button class="back" data-go="">← Übersicht</button><h2 style="margin-top:4px">${esc(r.name)}</h2>
    <p class="mut">${fs.length} Brunnen · ${pct(fs)} % der Angaben vorhanden</p>
    <ul class="list">${fs.map(f => { const g = GAPS.length - known(f);
      return `<li><button data-f="${esc(f.id)}">${esc(nameOf(f))}${f.t.name && f.o ? " · " + esc(f.o) : ""}<br>${g ? `<span class="gap">${g} ${g === 1 ? "Angabe fehlt" : "Angaben fehlen"}</span>` : `<small>vollständig</small>`}</button></li>`; }).join("")}</ul>`;
  const b = L.latLngBounds(fs.map(f => [f.lat, f.lon]));
  if (b.isValid()) map.fitBounds(b, {padding:[30, 30], maxZoom:14});
}
function openF(f) {
  sel = f;
  const r = region(f.k), logged = !!store.get("atfm_user"), isNode = f.id[0] === "n";
  const rows = [["Kreis", esc(r?.name)], ...Q.map(q => [q.q.replace("?", ""), f.t[q.k] ? esc(show(q.k, f.t[q.k])) : `<span class="miss">unbekannt</span>`])];
  if (f.t.operator) rows.push(["Betreiber", esc(f.t.operator)]);
  if (f.t.opening_hours) rows.push(["Öffnungszeiten", esc(f.t.opening_hours)]);
  if (f.t.check_date) rows.push(["Zuletzt geprüft", esc(f.t.check_date)]);
  const ask = Q.map(q => `<fieldset><legend>${esc(q.q)}${f.t[q.k] ? ` <small>(bisher: ${esc(show(q.k, f.t[q.k]))})</small>` : ""}</legend><div class="chips">` +
    q.o.map(([v, t]) => `<label><input type="radio" name="${q.k}" value="${v}"><span>${esc(t)}</span></label>`).join("") + `</div></fieldset>`).join("");
  $("panel").innerHTML = `<button class="back" data-go="k-${esc(f.k)}">← ${esc(r?.name || "Übersicht")}</button>
    <h2 style="margin-top:4px">${esc(nameOf(f))}</h2>
    ${f.t.description ? `<p>${esc(f.t.description)}</p>` : ""}
    <dl class="facts">${rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>
    <p><small><a href="${C.OSM}/${{n:"node",w:"way",r:"relation"}[f.id[0]]}/${f.id.slice(1)}">In OpenStreetMap ansehen</a></small></p>
    <form id="ask"><h3>Du warst dort? Ergänze, was du weißt</h3>
    <fieldset><legend>Wie ist es heute vor Ort?</legend><div class="chips">${STATUS.map(([v, t]) => `<label><input type="radio" name="status" value="${v}"><span>${t}</span></label>`).join("")}</div></fieldset>
    ${ask}
    <fieldset><legend>Sonst noch etwas? <small>(optional)</small></legend><textarea id="free" maxlength="1000" placeholder="z. B. Wasserhahn mit Druckknopf, Hundenapf vorhanden"></textarea></fieldset>
    ${OWN}
    <p class="note">${logged && isNode ? `Angemeldet als <b>${esc(store.get("atfm_user"))}</b>: Deine Antworten werden direkt in OpenStreetMap eingetragen. Freitext und Störungen gehen als Hinweis an die Kartierenden.`
      : `Ohne Anmeldung wird daraus ein öffentlicher Hinweis in OpenStreetMap, den Kartierende prüfen und übernehmen. ${C.CLIENT_ID ? `<button class="link" id="login" type="button">Mit OpenStreetMap anmelden</button>, um direkt einzutragen.` : ""}`}</p>
    <p><button class="btn" type="submit">Absenden</button></p><div id="result"></div></form>`;
  $("ask").addEventListener("submit", e => { e.preventDefault(); submit(f); });
  map.setView([f.lat, f.lon], Math.max(map.getZoom(), 15));
}
async function submit(f) {
  const fd = new FormData($("ask")), free = $("free").value.trim(), status = fd.get("status");
  const changes = {};
  for (const q of Q) { const v = fd.get(q.k); if (v && v !== f.t[q.k]) changes[q.k] = v; }
  if (!Object.keys(changes).length && !status && !free) { toast("Bitte wähle mindestens eine Antwort."); return; }
  // "Funktioniert" allein ist kein Kartenfehler: Hinweise sollen Kartierenden etwas zu tun geben.
  if (status === "ok" && !free && !Object.keys(changes).length && !(store.get("atfm_user") && f.id[0] === "n")) {
    toast("Schön, dass er läuft! Ein Hinweis lohnt sich erst mit einer weiteren Angabe."); return;
  }
  const btn = $("ask").querySelector("[type=submit]"); btn.disabled = true;
  const logged = !!store.get("atfm_user") && f.id[0] === "n";
  const out = [];
  try {
    if (logged && (Object.keys(changes).length || status === "ok")) {
      if (status === "ok") changes.check_date = today();
      out.push(await sendTags(f, changes));
    }
    const lines = [];
    if (!logged) for (const [k, v] of Object.entries(changes)) { const q = Q.find(x => x.k === k); lines.push(`${q.q} ${q.o.find(o => o[0] === v)[1]} (${k}=${v})`); }
    if (status && status !== "ok") lines.push(STATUS.find(s => s[0] === status)[1] + (status === "gone" ? " (vor Ort nicht mehr vorhanden)" : ""));
    if (status === "ok" && !logged) lines.push(`Funktioniert (check_date=${today()})`);
    if (free) lines.push(free);
    if (lines.length) {
      const ref = `${C.OSM}/${{n:"node",w:"way",r:"relation"}[f.id[0]]}/${f.id.slice(1)}`;
      out.push(await sendNote(f.lat, f.lon, `${f.t.name ? `Trinkbrunnen „${f.t.name}“${f.o ? " in " + f.o : ""}` : nameOf(f)} (${ref}):\n- ${lines.join("\n- ")}\n\nGemeldet über atfm.de ${C.HASHTAG}`));
    }
    $("result").innerHTML = `<p><b>Danke!</b> ${C.MODE !== "live" ? "Testbetrieb – es wurde nichts an OpenStreetMap gesendet. So sähe es aus:" : "Deine Angaben sind unterwegs."}</p>` +
      out.map(o => o.test ? `<pre>${esc(o.test)}</pre>` : `<p><a href="${esc(o.url)}">Ansehen in OpenStreetMap</a></p>`).join("");
    paint(f);
  } catch (err) {
    $("result").innerHTML = `<p class="gap">Das hat nicht geklappt (${esc(err.message.slice(0, 120))}). Bitte später noch einmal versuchen.</p>`;
  } finally { btn.disabled = false; }
}

// ---------- Neuen Brunnen melden ----------
function startNew() {
  location.hash = "";
  document.getElementById("map").scrollIntoView({behavior:"smooth"});
  $("panel").innerHTML = `<button class="back" data-go="">← Übersicht</button><h2 style="margin-top:4px">Neuen Brunnen melden</h2>
    <p>Tippe auf der Karte auf die Stelle, an der der Brunnen steht. Zoome dafür nah heran.</p>
    <form id="newF"><p id="pos" class="mut">Noch keine Stelle gewählt.</p>
    <fieldset><legend>Was weißt du darüber?</legend><textarea id="newT" maxlength="1000" placeholder="z. B. Trinkbrunnen am Spielplatz, Flaschen füllbar, läuft ganzjährig"></textarea></fieldset>
    ${OWN}
    <p><button class="btn" type="submit">Melden</button></p><div id="result"></div></form>`;
  placing = {m: null};
  $("newF").addEventListener("submit", async e => {
    e.preventDefault();
    if (!placing?.m) { toast("Bitte zuerst die Stelle auf der Karte antippen."); return; }
    const p = placing.m.getLatLng();
    try {
      const o = await sendNote(p.lat, p.lng, `Neuer Trinkbrunnen gemeldet (amenity=drinking_water):\n${$("newT").value.trim() || "keine weiteren Angaben"}\n\nGemeldet über atfm.de ${C.HASHTAG}`);
      $("result").innerHTML = o.test ? `<p><b>Danke!</b> Testbetrieb – so sähe der Hinweis aus:</p><pre>${esc(o.test)}</pre>` : `<p><b>Danke!</b> <a href="${esc(o.url)}">Dein Hinweis in OpenStreetMap</a></p>`;
    } catch (err) { $("result").innerHTML = `<p class="gap">Das hat nicht geklappt. Bitte später noch einmal versuchen.</p>`; }
  });
}
document.addEventListener("click", e => {
  if (e.target.id === "newBtn" || e.target.id === "newBtn2") startNew();
  const go = e.target.closest("[data-go]"); if (go) { location.hash = go.dataset.go; if (!go.dataset.go) panelHome(); }
  const fb = e.target.closest("[data-f]"); if (fb) location.hash = fb.dataset.f;
});

// ---------- Karte ----------
function style(f) {
  const full = known(f) === GAPS.length, seas = f.t.seasonal && f.t.seasonal !== "no";
  const c = seas ? "#a8551b" : "#d6127e";
  return {radius: f === sel ? 10 : 6, color: f === sel ? "#13242e" : c, weight: f === sel ? 3 : 2, fillColor: c, fillOpacity: full ? 0.9 : 0.15};
}
function paint(f) { markers[f.id]?.setStyle(style(f)); }
function initMap() {
  map = L.map("map", {preferCanvas: true}).setView([50.1, 8.3], 8);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
  layer = L.layerGroup().addTo(map);
  for (const f of D.fountains) {
    markers[f.id] = L.circleMarker([f.lat, f.lon], style(f)).bindTooltip(esc(nameOf(f))).on("click", () => { placing = null; location.hash = f.id; }).addTo(layer);
  }
  map.on("click", e => {
    if (!placing) return;
    if (placing.m) placing.m.setLatLng(e.latlng); else placing.m = L.marker(e.latlng).addTo(map);
    $("pos").textContent = `Gewählt: ${e.latlng.lat.toFixed(5)}, ${e.latlng.lng.toFixed(5)}`;
  });
}

// ---------- Routing ueber #k-<kreis> und #<osm-id> ----------
function route() {
  const h = decodeURIComponent(location.hash.slice(1));
  const prev = sel; sel = null; if (prev) paint(prev);
  if (placing?.m) { placing.m.remove(); } placing = null;
  if (h.startsWith("k-")) { panelRegion(h.slice(2)); document.getElementById("map").scrollIntoView({behavior:"smooth"}); }
  else if (/^[nwr]\d+$/.test(h)) { const f = D.fountains.find(x => x.id === h); if (f) { openF(f); paint(f); } else panelHome(); }
  else if (h !== "mitmachen" && h !== "regionen") panelHome();
}

(async () => {
  await finishLogin().catch(() => toast("Anmeldung fehlgeschlagen."));
  renderWho();
  loadUser().then(renderWho);
  $("panel").textContent = "Brunnen werden geladen …";
  D = await (await fetch("data/fountains.json")).json();
  renderFigs(); renderRegions(); initMap(); route();
  addEventListener("hashchange", route);
  if (C.MODE !== "live") toast("Testbetrieb: Es wird nichts an OpenStreetMap gesendet.");
})();
}
