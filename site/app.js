{
// atfm.de zeigt nur an. Ergaenzt wird in MapComplete, mit dem eigenen OSM-Konto.
const OSM = "https://www.openstreetmap.org";
const MC = "https://mapcomplete.org/drinking_water.html";
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const fmt = n => n.toLocaleString("de-DE");

// Als Luecke zaehlt nur, was MapComplete bei Trinkbrunnen auch abfragt.
const GAPS = ["bottle","seasonal","fee"];
const LABEL = {
  _: {yes:"ja", no:"nein", limited:"eingeschränkt", unknown:"unklar"},
  wheelchair: {bad:"schlecht"},
  fee: {no:"kostenlos", yes:"kostet"},
  drinking_water: {conditional:"nur bedingt", untreated:"unbehandelt", mineral:"Mineralwasser", "yes;seasonal":"ja, saisonal"},
  access: {customers:"nur für Kunden", private:"privat", permissive:"geduldet", permit:"nur mit Berechtigung", no:"nicht öffentlich"},
  dog: {yes:"ja", designated:"ja, eigener Napf oder Trinkstelle"},
  fountain: {bubbler:"Trinkstrahl", drinking:"Trinkbrunnen", bottle_refill:"Flaschenfüller", water_tap:"Wasserhahn", nozzle:"Düse"},
  natural: {spring:"Quelle", hot_spring:"Thermalquelle"},
  man_made: {water_tap:"Wasserhahn", water_well:"Grundwasserbrunnen", drinking_fountain:"Trinkbrunnen", spring_box:"gefasste Quelle"},
};
const winterOff = f => /\bno\s*@\s*\(?\s*winter/i.test(f.t["access:conditional"] || "");
const show = (k, v) => k === "seasonal" ? (v === "no" ? "ganzjährig" : "nur saisonal") : (LABEL[k]?.[v] || LABEL._[v] || v);
const has = (f, k) => !!f.t[k] || (k === "seasonal" && winterOff(f));
const known = f => GAPS.filter(k => has(f, k)).length;
const art = f => [...new Set(["fountain","natural","man_made"].map(k => LABEL[k][f.t[k]]).filter(Boolean))].join(", ");

// Warnung ganz oben, wenn OpenStreetMap das Wasser nicht als Trinkwasser fuehrt
function warning(f) {
  const d = f.t.drinking_water, l = f.t["drinking_water:legal"];
  if (d === "no") return "In OpenStreetMap als „kein Trinkwasser“ eingetragen";
  if (l === "no") return "Laut OpenStreetMap nicht amtlich als Trinkwasser ausgewiesen";
  if (d === "untreated") return "In OpenStreetMap als „unbehandelt“ eingetragen";
  if (d === "conditional") return "In OpenStreetMap als „nur bedingt Trinkwasser“ eingetragen";
  return "";
}
// Nur Links zu http(s) und zu Wikimedia Commons; Fotos werden verlinkt, nicht eingebunden (Bildrechte)
function links(f) {
  const out = [], t = f.t, wiki = /^([a-z-]{2,12}):(.+)$/.exec(t.wikipedia || "");
  const add = (l, u) => out.push(`<a href="${esc(u)}" target="_blank" rel="noopener">${l}</a>`);
  if (/^https?:\/\/\S+$/.test(t.website || "")) add("Website", t.website);
  if (wiki) add("Wikipedia", `https://${wiki[1]}.wikipedia.org/wiki/${encodeURIComponent(wiki[2].replace(/ /g, "_"))}`);
  if (/^(File|Category):/.test(t.wikimedia_commons || "")) add("Fotos", `https://commons.wikimedia.org/wiki/${encodeURIComponent(t.wikimedia_commons.replace(/ /g, "_"))}`);
  else if (/^https:\/\/commons\.wikimedia\.org\/\S+$/.test(t.image || "")) add("Foto", t.image);
  return out.join(" · ");
}

let D, map, layer, markers = {}, sel = null;
// Reste der frueheren Test-Anmeldung aus dem Browser entfernen
try { ["atfm_token","atfm_user","atfm_cs","atfm_pkce"].forEach(k => localStorage.removeItem(k)); } catch {}

const typ = f => ({n:"node",w:"way",r:"relation"}[f.id[0]]) + "/" + f.id.slice(1);
const mc = (lat, lon, z, id) => `${MC}?z=${z}&lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}&language=de${id ? "#" + id : ""}`;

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
  $("panel").innerHTML = `<h2 style="margin-top:0">Brunnen antippen, Lücken finden</h2>
    <p>Pink umrandete Punkte haben Lücken. Volle Punkte sind vollständig beschrieben, braune laufen nur im Sommer.</p>
    <h3>Hier fehlt am meisten</h3><div>${worst.map(({r, p}) => `<a class="reg" href="#k-${esc(r.id)}"><span class="nm">${esc(r.name)}</span><small>${p} %</small><span class="bar"><i style="width:${p}%"></i></span></a>`).join("")}</div>
    <p class="mut">Ein Brunnen fehlt ganz? <button class="link" data-new>In MapComplete eintragen</button></p>`;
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
  const r = region(f.k), miss = GAPS.filter(k => !has(f, k));
  // Nicht oeffentliche Brunnen zeigt MapComplete nicht an
  const inMc = !["private","permissive"].includes(f.t.access);
  const t = f.t, rows = [["Kreis", esc(r?.name)]], warn = warning(f), more = links(f);
  const row = (l, v) => { if (v) rows.push([l, esc(v)]); };
  const gap = (l, v) => rows.push([l, v ? esc(v) : `<span class="miss">unbekannt</span>`]);
  row("Art", art(f));
  gap("Flaschen füllbar", t.bottle && show("bottle", t.bottle));
  gap("Betrieb", winterOff(f) ? "im Winter gesperrt" : t.seasonal && show("seasonal", t.seasonal));
  gap("Kosten", t.fee && show("fee", t.fee) + (t.charge ? ` (${t.charge})` : ""));
  if (t.access !== "yes") row("Zugang", t.access && show("access", t.access));
  if (t.indoor === "yes") row("Lage", "im Gebäude" + (t.level === "0" ? ", Erdgeschoss" : t.level ? `, Etage ${t.level}` : ""));
  row("Rollstuhl", t.wheelchair && show("wheelchair", t.wheelchair));
  if (!warn) row("Trinkwasser", t.drinking_water && show("drinking_water", t.drinking_water));
  if (t.water_characteristic === "mineral") row("Wasser", "Mineralwasser");
  row("Für Hunde", t.dog && show("dog", t.dog));
  if (f.t.operator) rows.push(["Betreiber", esc(f.t.operator)]);
  if (f.t.opening_hours) rows.push(["Öffnungszeiten", esc(f.t.opening_hours)]);
  if (f.t.check_date) rows.push(["Zuletzt geprüft", esc(f.t.check_date)]);
  $("panel").innerHTML = `<button class="back" data-go="k-${esc(f.k)}">← ${esc(r?.name || "Übersicht")}</button>
    <h2 style="margin-top:4px">${esc(nameOf(f))}</h2>
    ${warn ? `<p class="warn">⚠ ${warn}</p>` : ""}
    ${f.t.description ? `<p>${esc(f.t.description)}</p>` : ""}
    <dl class="facts">${rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>
    ${t.note ? `<p class="osmnote">„${esc(t.note)}“<br><small>Hinweis aus OpenStreetMap, möglicherweise veraltet</small></p>` : ""}
    ${more ? `<p>${more}</p>` : ""}
    ${inMc ? `<p><a class="btn" href="${esc(mc(f.lat, f.lon, 18, typ(f)))}" target="_blank" rel="noopener">${miss.length ? "In MapComplete ergänzen" : "In MapComplete ansehen"}</a></p>
    <p class="note">MapComplete ist eine freie Webseite zum Bearbeiten von OpenStreetMap. Zum Eintragen brauchst du ein kostenloses OpenStreetMap-Konto. Trag bitte nur ein, was du selbst vor Ort gesehen hast. Hier erscheint es meist nach ein bis zwei Tagen.</p>` : ""}
    <p><small><a href="${OSM}/${typ(f)}" target="_blank" rel="noopener">In OpenStreetMap ansehen</a></small></p>`;
  map.setView([f.lat, f.lon], Math.max(map.getZoom(), 15));
}
document.addEventListener("click", e => {
  if (e.target.closest("[data-new]") && map) { const c = map.getCenter(); open(mc(c.lat, c.lng, Math.max(map.getZoom(), 12)), "_blank", "noopener"); }
  const go = e.target.closest("[data-go]"); if (go) { location.hash = go.dataset.go; if (!go.dataset.go) panelHome(); }
  const fb = e.target.closest("[data-f]"); if (fb) location.hash = fb.dataset.f;
});

// ---------- Karte ----------
function style(f) {
  const full = known(f) === GAPS.length, seas = winterOff(f) || (f.t.seasonal && f.t.seasonal !== "no");
  const c = seas ? "#a8551b" : "#d6127e";
  return {radius: f === sel ? 10 : 6, color: f === sel ? "#13242e" : c, weight: f === sel ? 3 : 2, fillColor: c, fillOpacity: full ? 0.9 : 0.15};
}
function paint(f) { markers[f.id]?.setStyle(style(f)); }
function initMap() {
  map = L.map("map", {preferCanvas: true}).setView([50.1, 8.3], 8);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
  layer = L.layerGroup().addTo(map);
  for (const f of D.fountains) {
    markers[f.id] = L.circleMarker([f.lat, f.lon], style(f)).bindTooltip(esc(nameOf(f))).on("click", () => { location.hash = f.id; }).addTo(layer);
  }
}

// ---------- Routing ueber #k-<kreis> und #<osm-id> ----------
function route() {
  const h = decodeURIComponent(location.hash.slice(1));
  const prev = sel; sel = null; if (prev) paint(prev);
  if (h.startsWith("k-")) { panelRegion(h.slice(2)); document.getElementById("map").scrollIntoView({behavior:"smooth"}); }
  else if (/^[nwr]\d+$/.test(h)) { const f = D.fountains.find(x => x.id === h); if (f) { openF(f); paint(f); } else panelHome(); }
  else if (h !== "mitmachen" && h !== "regionen") panelHome();
}

(async () => {
  $("panel").textContent = "Brunnen werden geladen …";
  D = await (await fetch("data/fountains.json")).json();
  renderFigs(); renderRegions(); initMap(); route();
  addEventListener("hashchange", route);
})();
}
