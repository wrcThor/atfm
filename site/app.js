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
  fountain: {bubbler:"Trinkstrahl", drinking:"Trinkbrunnen", bottle_refill:"Flaschenfüller", water_tap:"Wasserhahn", tap:"Wasserhahn", nozzle:"Düse"},
  natural: {spring:"Quelle", hot_spring:"Thermalquelle"},
  man_made: {water_tap:"Wasserhahn", water_well:"Grundwasserbrunnen", drinking_fountain:"Trinkbrunnen", spring_box:"gefasste Quelle"},
};
// Regeln wie in build/regeln.py, garmin/tools/test_regeln.py und build/test_teilen.py vergleichen beides
const tag = (f, k) => (f.t[k] || "").trim().toLowerCase();
const MONTHS = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"];
const RANGE = `\\b(${MONTHS.join("|")})\\b(?:\\s*\\d+)?(?:\\s*-\\s*(${MONTHS.join("|")})\\b)?`;
const OFF = /\b(off|closed)\b/;
// Oeffnungszeiten: im Januar ausdruecklich zu, oder nur fuer andere Monate angegeben
function closedInJanuary(hours) {
  const rules = hours.toLowerCase().split(/;|\|\|/).filter(r => r.trim());
  let seasons = 0;
  for (const r of rules) {
    const months = [...r.matchAll(new RegExp(RANGE, "g"))].map(m => [MONTHS.indexOf(m[1]), MONTHS.indexOf(m[2] || m[1])]);
    if (months.some(([a, b]) => a === 0 || a > b) || r.includes("winter")) return OFF.test(r);
    if (months.length && !OFF.test(r)) seasons++;
  }
  // Regeln ohne Monat gelten das ganze Jahr, ausser sie nennen nur freie Tage wie "PH off"
  return seasons > 0 && rules.every(r => new RegExp(RANGE).test(r) || OFF.test(r));
}
const winterOff = f => !["", "no"].includes(tag(f, "seasonal")) || /\bno\s*@\s*\(?\s*winter/i.test(f.t["access:conditional"] || "")
  || closedInJanuary(f.t.opening_hours || "") || tag(f, "drinking_water:seasonal") === "yes" || tag(f, "drinking_water").includes("seasonal");
const show = (k, v) => (LABEL[k]?.[v] || LABEL._[v] || v);
// Einen Flaschenfueller fragt MapComplete nicht nach bottle
const has = (f, k) => !!f.t[k] || (k === "seasonal" && winterOff(f)) || (k === "bottle" && f.t.fountain === "bottle_refill");
const known = f => GAPS.filter(k => has(f, k)).length;
const art = f => [...new Set(["fountain","natural","man_made"].map(k => LABEL[k][f.t[k]]).filter(Boolean))].join(", ");

// In OpenStreetMap ausdruecklich kein Trinkwasser
const noWater = f => ["no", "legal:no"].includes(tag(f, "drinking_water")) || tag(f, "drinking_water:legal") === "no";
const broken = f => tag(f, "disused") === "yes" || ["closed", "off"].includes(tag(f, "opening_hours"))
  || ["broken", "closed", "out_of_order", "non-operational", "under_construction"].includes(tag(f, "operational_status"));
// Warnung ganz oben, wenn OpenStreetMap das Wasser nicht als Trinkwasser fuehrt oder der Brunnen defekt ist
function warning(f) {
  const d = tag(f, "drinking_water");
  if (d === "no") return "Nicht trinken! In OpenStreetMap als „kein Trinkwasser“ eingetragen";
  if (noWater(f)) return "Nicht trinken! Laut OpenStreetMap nicht amtlich als Trinkwasser ausgewiesen";
  if (f.x) return "Laut einem Hinweis in OpenStreetMap möglicherweise kein Trinkwasser";
  if (broken(f)) return "Laut OpenStreetMap zurzeit außer Betrieb";
  if (d === "untreated") return "In OpenStreetMap als „unbehandelt“ eingetragen";
  if (d === "conditional") return "In OpenStreetMap als „nur bedingt Trinkwasser“ eingetragen";
  if (/eigene gefahr|own risk/i.test(`${f.t.description || ""} ${f.t.note || ""}`)) return "Laut OpenStreetMap Trinken nur auf eigene Gefahr";
  return "";
}
// Auf Friedhoefen sind viele Haehne nur zum Giessen da. Hinweis, solange OpenStreetMap das Wasser nicht ausdruecklich bestaetigt
const unsure = f => !!f.c && f.t.drinking_water !== "yes" && f.t["drinking_water:legal"] !== "yes" && !warning(f);
// Quellen und Grundwasserbrunnen: Dass jemand "Trinkwasser" eingetragen hat, heisst nicht, dass es geprueft wird oder zugaenglich ist
function caution(f) {
  if (warning(f)) return "";
  if (unsure(f)) return `<b>Trinkbarkeit nicht bestätigt.</b> Diese Wasserstelle liegt auf einem Friedhof, und in OpenStreetMap steht nicht ausdrücklich, ob man das Wasser trinken kann. Achte vor Ort auf Schilder.`;
  if (/^(hot_)?spring$/.test(f.t.natural || "") && f.t["drinking_water:legal"] !== "yes")
    return `<b>Trinkbarkeit nicht amtlich bestätigt.</b> Das ist eine Quelle. In OpenStreetMap steht nicht, ob das Wasser amtlich geprüft ist. Achte vor Ort auf Schilder.`;
  if (f.e === "schacht") return `<b>Zugang unklar.</b> Ob du an diesem Grundwasserbrunnen selbst Wasser bekommst, steht nicht in OpenStreetMap.`;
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

// D.regions kommt aus index.json, D.fountains waechst mit jedem geladenen Bundesland
let D, map, layer, areas = {}, markers = {}, sel = null, showC = false;   // showC: Friedhoefe anzeigen, ab Werk aus wie im Datenfeld
let land = "", kreis = "";   // geoeffnetes Bundesland (Schluessel wie "07") und geoeffneter Kreis
const byId = new Map(), loading = {};
const stateName = s => D.regions.find(r => r.id.startsWith(s))?.state;
const ofState = s => D.regions.filter(r => r.id.startsWith(s)).sort((a, b) => a.name.localeCompare(b.name, "de"));
async function getJson(url) { const r = await fetch(url); if (!r.ok) throw new Error(url + ": HTTP " + r.status); return r.json(); }
// Laedt die Brunnen eines Bundeslands einmal und zeichnet sie
function loadLand(s) {
  return loading[s] ??= getJson(`data/land-${s}.json`).then(d => {
    for (const f of d.fountains) {
      D.fountains.push(f); byId.set(f.id, f);
      markers[f.id] = L.circleMarker([f.lat, f.lon], style(f)).bindTooltip(sign(f) + esc(nameOf(f)));
      if (visible(f)) layer.addLayer(markers[f.id]);
    }
  }).catch(e => { delete loading[s]; throw e; });
}
const failed = `<p class="warn">Die Brunnendaten konnten nicht geladen werden.</p><p><button class="link" data-reload>Noch einmal versuchen</button></p>`;
// Reste der frueheren Test-Anmeldung aus dem Browser entfernen
try { ["atfm_token","atfm_user","atfm_cs","atfm_pkce"].forEach(k => localStorage.removeItem(k)); } catch {}

const typ = f => ({n:"node",w:"way",r:"relation"}[f.id[0]]) + "/" + f.id.slice(1);
const mc = (lat, lon, z, id) => `${MC}?z=${z}&lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}&language=de${id ? "#" + id : ""}`;

// ---------- Darstellung ----------
const region = id => D.regions.find(r => r.id === id);
const nameOf = f => f.t.name || (f.t.natural === "spring" ? "Quelle" : f.e === "schacht" ? "Grundwasserbrunnen" : f.c ? "Wasserstelle auf dem Friedhof" : f.e === "hahn" ? "Wasserhahn" : noWater(f) ? "Brunnen" : "Trinkbrunnen") + (f.o ? " in " + f.o : "");
const sign = f => noWater(f) ? "⚠ Kein Trinkwasser: " : warning(f) ? "⚠ " : "";
function pct(list) { return list.length ? Math.round(100 * list.reduce((s, f) => s + known(f), 0) / (list.length * GAPS.length)) : 0; }

const sum = (list, k) => list.reduce((s, r) => s + r[k], 0);
const share = list => { const n = sum(list, "n"); return n ? Math.round(100 * sum(list, "k") / (n * GAPS.length)) : 0; };
const bar = p => `<span class="bar" title="${p} % der Angaben vorhanden"><i style="width:${p}%"></i></span>`;
// ---------- Ansichten der Uebersichtskarte ----------
// Farbe je Stufe, Obergrenze (nicht mehr enthalten), Text; die letzte Zeile gilt fuer Kreise ohne Wasserstellen
const NONE = ["#9aa7ad", 0, "keine Wasserstellen"], NONE_C = ["#9aa7ad", 0, "keine (ohne Friedhöfe)"], NODATA = ["#efe6c8", 0, "keine amtlichen Zahlen"];
const BLUE = ["#c3daf2", "#7fb0e0", "#2c73b8", "#0b3566"];
const VIEWS = {
  k: {name: "Vollständigkeit", title: "Angaben vorhanden", steps: [["#f7c9e1", 8, "unter 8 %"], ["#ee8fc0", 16, "8 bis 15 %"], ["#d6127e", 28, "16 bis 27 %"], ["#7d0a4a", 101, "ab 28 %"], NONE],
    text: "Farbe und Balken zeigen, wie vollständig die Angaben zu Flaschen, Winterbetrieb und Kosten sind."},
  e: {name: "je Einwohner", title: "Je 10.000 Einwohner", unit: "je 10.000 Einwohner", col: 1, per: 10000,
    steps: [[BLUE[0], 0.5, "unter 0,5"], [BLUE[1], 1, "0,5 bis unter 1"], [BLUE[2], 2, "1 bis unter 2"], [BLUE[3], Infinity, "ab 2"], NONE_C]},
  f: {name: "je Fläche", title: "Je 100 km²", unit: "je 100 km²", col: 0, per: 100,
    steps: [[BLUE[0], 1, "unter 1"], [BLUE[1], 3, "1 bis unter 3"], [BLUE[2], 10, "3 bis unter 10"], [BLUE[3], Infinity, "ab 10"], NONE_C]},
};
let view = "k";
// Wasserstellen je Einwohner oder Flaeche, ohne Friedhoefe; null, wenn amtliche Zahlen fehlen (Kreisreform)
function rate(list, v) {
  const w = VIEWS[v], base = list.reduce((s, r) => s + (D.numbers[r.id]?.[w.col] ?? NaN), 0);
  return base > 0 ? Math.round(100 * w.per * (sum(list, "n") - sum(list, "c")) / base) / 100 : null;
}
const num = x => x === null ? "–" : x.toLocaleString("de-DE", {minimumFractionDigits: x < 10 ? 2 : 1, maximumFractionDigits: x < 10 ? 2 : 1});
function areaColor(r) {
  const x = view === "k" ? share([r]) : rate([r], view);
  if (x === null) return NODATA[0];   // neuer Kreis nach einer Reform
  return (view === "k" ? r.n : r.n - r.c) ? VIEWS[view].steps.find(t => x < t[1])[0] : NONE[0];
}
const tip = r => `${esc(r.name)}: ` + (view === "k" ? `${fmt(r.n)} Wasserstellen, ${share([r])} % der Angaben` : rate([r], view) === null ? NODATA[2] : `${num(rate([r], view))} Wasserstellen ${VIEWS[view].unit}`);
// Rechts die Anzahl oder der Wert der Ansicht; dort ist der laengste Balken der hoechste Wert der Liste
function row(href, name, list, max) {
  const x = view === "k" ? null : rate(list, view);
  return `<a class="reg" href="#${esc(href)}"><span class="nm">${esc(name)}</span>` + (view === "k" ? `<small>${fmt(sum(list, "n"))}</small>${bar(share(list))}`
    : `<small>${x === null ? NODATA[2] : num(x)}</small><span class="bar blue"><i style="width:${max ? Math.round(100 * x / max) : 0}%"></i></span>`) + "</a>";
}
const top1 = lists => view === "k" ? 0 : Math.max(...lists.map(l => rate(l, view)));
const rowsKreis = l => { const m = top1(l.map(r => [r])); return l.map(r => row("k-" + r.id, r.name, [r], m)).join(""); };
const rowsLand = states => { const l = states.map(ofState), m = top1(l); return states.map((s, i) => row("l-" + s, l[i][0].state, l[i], m)).join(""); };
const viewText = () => VIEWS[view].text || `Farbe, Zahl und Balken zeigen, wie viele Wasserstellen ${VIEWS[view].unit} in OpenStreetMap eingetragen sind, ohne Friedhöfe. Wenige können auch heißen, dass dort noch Brunnen fehlen.`;
function setView(v) {
  view = v;
  document.querySelector(".mapkey").innerHTML = keyHtml();
  if (!sel && !kreis && !near) {
    const q = $("q")?.value;
    land ? panelLand(land) : panelHome();
    if (q) { $("q").value = q; search(q); }
  }
  update();
}

function renderFigs() {
  const all = D.regions, n = sum(all, "n");
  $("figs").innerHTML = [
    [fmt(n), "eingetragene Wasserstellen"],
    [fmt(all.filter(r => r.n).length), "Kreise und Städte"],
    [fmt(n - sum(all, "b")), "ohne Angabe zur Flaschenfüllung", "acc"],
    [fmt(sum(all, "v")), "mit allen Angaben"],
  ].map(([b, s, c]) => `<div class="${c || ""}"><b>${b}</b><span>${s}</span></div>`).join("");
  const d = new Date(D.generated);
  $("stamp").textContent = "Stand der Daten: " + d.toLocaleString("de-DE", {dateStyle:"medium", timeStyle:"short"});
}
const searchBox = `<label class="search" for="q">Ort oder Kreis suchen<input id="q" type="search" autocomplete="off" autocorrect="off" spellcheck="false" enterkeyhint="search" placeholder="z. B. Kiedrich"></label><div id="hits" aria-live="polite"></div>`;
// Schreibweisen angleichen: "Muenchen" und "Munchen" finden beide "München"
const words = s => s.normalize("NFC").toLowerCase().replace(/\bsankt\b/g, "st").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
const plain = s => s.normalize("NFD").replace(/\p{M}/gu, "").replace(/ß/g, "ss");
const long = s => plain(s.replace(/ä/g, "ae").replace(/ö/g, "oe").replace(/ü/g, "ue"));
const forms = s => { const w = words(s), a = long(w), b = plain(w); return a === b ? [a] : [a, b]; };
// Ortsliste (build/fetch.py), wird erst beim Suchen geladen: je Kreis Namen, Breiten, Laengen, Groesse
let places = null, placesLoading = null, placesFailed = false;
function loadPlaces() {
  return placesLoading ??= getJson("data/orte.json").then(d => {
    places = [];
    for (const [k, [names, lat, lon, rank]] of Object.entries(d.places))
      if (region(k)) names.split("|").forEach((n, i) => { const f = forms(n), i0 = n.indexOf(" ("); places.push({n, k, lat: lat[i], lon: lon[i], r: +rank[i], hay: " " + f.join(" ") + " ", f: i0 > 0 ? [...f, ...forms(n.slice(0, i0))] : f}); });
    placesFailed = false;
  }).catch(e => { placesLoading = null; placesFailed = true; throw e; });
}
const KIND = ["Stadt", "Stadt", "Ort", "Stadtteil", "Stadtteil", "Weiler"];
const kreisHay = {};
// Jedes Wort der Eingabe muss ein Wort im Namen oder im Kreis beginnen, mindestens eines im Namen
function findPlaces(q) {
  const qs = forms(q).map(s => s.split(" ")), out = [];
  for (const p of places) {
    let best = 9;
    for (const w of qs) {
      let inName = 0, all = true;
      for (const x of w) {
        if (p.hay.includes(" " + x)) inName++;
        else if (!(kreisHay[p.k] ??= " " + forms(region(p.k).name).join(" ")).includes(" " + x)) { all = false; break; }
      }
      if (!all || !inName) continue;
      const s = w.join(" ");
      best = Math.min(best, p.f.includes(s) ? 0 : p.f.some(f => f.startsWith(s)) ? 1 : 2);
    }
    if (best < 9) out.push([best, p]);
  }
  return out.sort(([a, p], [b, q]) => a - b || p.r - q.r || p.n.localeCompare(q.n, "de") || region(p.k).name.localeCompare(region(q.k).name, "de")).map(x => x[1]);
}
const rowPlace = p => `<a class="reg" href="#o-${p.lat}-${p.lon}"><span class="nm">${esc(p.n)}</span><small>${KIND[p.r]}</small><small class="wide">${esc(region(p.k).name)}</small></a>`;
function search(q) {
  q = q.trim();
  $("lands").hidden = !!q;
  if (!words(q)) { $("hits").innerHTML = ""; return; }
  const qs = forms(q), kr = D.regions.filter(r => { const h = " " + forms(r.name).join(" "); return qs.some(s => h.includes(" " + s)); }).sort((a, b) => a.name.localeCompare(b.name, "de"));
  if (!places && !placesFailed) loadPlaces().catch(e => console.error(e)).then(() => { const i = $("q"); if (i) search(i.value); });
  const found = places ? findPlaces(q) : [], max = 15;
  $("hits").innerHTML = (found.length ? `<h3>Orte</h3>${found.slice(0, max).map(rowPlace).join("")}${found.length > max ? `<p class="mut">${fmt(found.length - max)} weitere Treffer. Gib mehr Buchstaben oder den Kreis dazu ein, zum Beispiel „Erbach Rheingau“.</p>` : ""}` : "")
    + (kr.length ? `<h3>Kreise und Städte</h3>${rowsKreis(kr.slice(0, 8))}` : "")
    + (placesFailed ? `<p class="mut">Die Ortsliste konnte nicht geladen werden. <button class="link" data-places>Noch einmal versuchen</button></p>`
      : !places ? `<p class="mut">Orte werden geladen …</p>` : !found.length && !kr.length ? `<p class="mut">Keinen Ort mit diesem Namen gefunden. Prüfe die Schreibweise oder nimm einen Nachbarort.</p>` : "");
}
let wantFind = false;
function focusSearch() { wantFind = false; $("q").scrollIntoView({block: innerWidth > 820 ? "center" : "start"}); $("q").focus({preventScroll: true}); }
function panelHome() {
  const states = [...new Set(D.regions.map(r => r.id.slice(0, 2)))].sort((a, b) => stateName(a).localeCompare(stateName(b), "de"));
  $("panel").innerHTML = `<p style="margin-top:0"><button class="btn" data-near>Brunnen in meiner Nähe</button></p><h2 style="margin-top:0">Bundesland wählen</h2>
    <p class="mut">Tippe auf die Karte oder in die Liste. ${viewText()}</p>
    <div class="keyrow">${keyHtml()}</div>${searchBox}<div id="lands">${rowsLand(states)}</div>
    <p class="mut">Ein Brunnen fehlt ganz? <button class="link" data-new>In MapComplete eintragen</button></p>`;
  $("panel").scrollTop = 0;
  if (wantFind) focusSearch();
}
const perText = l => rate(l, "e") === null ? `<p class="mut">Je Einwohner und Fläche: ${NODATA[2]}</p>` : `<p class="mut">Eingetragen ohne Friedhöfe: ${num(rate(l, "e"))} je 10.000 Einwohner · ${num(rate(l, "f"))} je 100 km²</p>`;
function panelLand(s) {
  const l = ofState(s), n = sum(l, "n");
  $("panel").innerHTML = `<button class="back" data-go="start">← Alle Bundesländer</button><h2 style="margin-top:4px">${esc(l[0].state)}</h2>
    <p class="mut">${fmt(n)} Wasserstellen · ${share(l)} % der Angaben vorhanden · ${l.length === 1 ? "1 Stadt" : l.length + " Kreise und Städte"}</p>${perText(l)}
    ${view === "k" ? "" : `<p class="mut">${viewText()}</p>`}<div class="keyrow">${keyHtml()}</div><div>${rowsKreis(l)}</div>`;
  $("panel").scrollTop = 0;
}
function panelRegion(id) {
  const r = region(id);
  const all = D.fountains.filter(f => f.k === id), fs = all.filter(visible), hidden = all.length - fs.length;
  $("panel").innerHTML = `<button class="back" data-go="l-${esc(id.slice(0, 2))}">← ${esc(r.state)}</button><h2 style="margin-top:4px">${esc(r.name)}</h2>
    <p class="mut">${fs.length} Wasserstellen · ${pct(fs)} % der Angaben vorhanden${hidden ? ` · ${hidden} auf Friedhöfen ausgeblendet` : ""}</p>${perText([r])}
    ${all.length ? `<p class="mut">Hohle Punkte: Angaben fehlen. Braun: im Winter meist abgestellt. Grau mit ⚠: Warnung, zum Beispiel „kein Trinkwasser“.${all.some(f => f.c) ? " Auf Friedhöfen sind viele Hähne nur zum Gießen gedacht." + (hidden ? " Einblenden kannst du sie oben rechts auf der Karte." : "") : ""}</p>` : `<p>In OpenStreetMap ist hier noch keine Trinkwasserstelle eingetragen. Kennst du eine? <button class="link" data-new>In MapComplete eintragen</button></p>`}
    <ul class="list">${fs.map(f => { const g = GAPS.length - known(f);
      return `<li><button data-f="${esc(f.id)}">${sign(f)}${esc(nameOf(f))}${f.t.name && f.o ? " · " + esc(f.o) : ""}<br>${g ? `<span class="gap">${g} ${g === 1 ? "Angabe fehlt" : "Angaben fehlen"}</span>` : `<small>vollständig</small>`}</button></li>`; }).join("")}</ul>`;
  $("panel").scrollTop = 0;
}
function openF(f) {
  const r = region(f.k), miss = GAPS.filter(k => !has(f, k));
  // Nicht oeffentliche Brunnen zeigt MapComplete nicht an
  const inMc = !["private","permissive"].includes(f.t.access) && f.m !== 0;
  const t = f.t, rows = [["Kreis", esc(r?.name)]], warn = warning(f), more = links(f);
  const row = (l, v) => { if (v) rows.push([l, esc(v)]); };
  const gap = (l, v) => rows.push([l, v ? esc(v) : `<span class="miss">unbekannt</span>`]);
  row("Art", art(f));
  gap("Flaschen füllbar", t.bottle ? show("bottle", t.bottle) : has(f, "bottle") && "ja");
  gap("Im Winter", winterOff(f) ? "meist abgestellt" : t.seasonal && "in Betrieb");
  gap("Kosten", t.fee && show("fee", t.fee) + (t.charge ? ` (${t.charge})` : ""));
  if (t.access !== "yes") row("Zugang", t.access && show("access", t.access));
  if (f.c) row("Lage", "auf einem Friedhof");
  if (t.indoor === "yes") row("Lage", "im Gebäude" + (t.level === "0" ? ", Erdgeschoss" : t.level ? `, Etage ${t.level}` : ""));
  row("Rollstuhl", t.wheelchair && show("wheelchair", t.wheelchair));
  if (!warn) row("Trinkwasser laut OpenStreetMap", t.drinking_water && show("drinking_water", t.drinking_water));
  if (t.water_characteristic === "mineral") row("Wasser", "Mineralwasser");
  row("Für Hunde", t.dog && show("dog", t.dog));
  if (f.t.operator) rows.push(["Betreiber", esc(f.t.operator)]);
  if (f.t.opening_hours) rows.push(["Öffnungszeiten", esc(f.t.opening_hours)]);
  if (f.t.check_date) rows.push(["Eintrag zuletzt bestätigt", esc(f.t.check_date)]);
  $("panel").innerHTML = `<button class="back" data-go="${near && from ? near : "k-" + esc(f.k)}">← ${near && from ? esc(from.name || "In meiner Nähe") : esc(r?.name || "Übersicht")}</button>
    <h2 style="margin-top:4px">${esc(nameOf(f))}</h2>
    ${warn ? `<p class="${noWater(f) ? "stop" : "warn"}">⚠ ${warn}</p>` : ""}
    <p class="disclaimer">${warn ? "" : "In OpenStreetMap als Trinkwasserstelle eingetragen. "}Ich prüfe weder die Wasserqualität noch die Angaben. <b>Maßgeblich ist die Beschilderung vor Ort.</b> Fehlt ein Schild oder bist du unsicher, trink das Wasser nicht. <b>Nutzung auf eigene Verantwortung.</b></p>
    ${caution(f) ? `<p class="note">${caution(f)}</p>` : ""}
    ${f.t.description ? `<p>${esc(f.t.description)}</p>` : ""}
    <dl class="facts">${rows.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>
    ${t.note ? `<p class="osmnote">„${esc(t.note)}“<br><small>Hinweis aus OpenStreetMap, möglicherweise veraltet</small></p>` : ""}
    ${more ? `<p>${more}</p>` : ""}
    ${inMc ? `<p><a class="btn" href="${esc(mc(f.lat, f.lon, 18, typ(f)))}" target="_blank" rel="noopener">${miss.length ? "In MapComplete ergänzen" : "In MapComplete ansehen"}</a></p>
    <p class="note">MapComplete ist eine freie Webseite zum Bearbeiten von OpenStreetMap. Zum Eintragen brauchst du ein kostenloses OpenStreetMap-Konto. Trag bitte nur ein, was du selbst vor Ort gesehen hast. Hier erscheint es meist nach ein bis zwei Tagen.</p>` : ""}
    <p><small><a href="${OSM}/${typ(f)}" target="_blank" rel="noopener">In OpenStreetMap ansehen</a></small></p>`;
  map.setView([f.lat, f.lon], Math.max(map.getZoom(), 15));
}
// Auf dem Handy liegt das Panel unter der Karte und kann ausserhalb des Bildschirms sein
function reveal() {
  const y = $("panel").querySelector("h2").getBoundingClientRect().top;
  if (y < 0 || y > innerHeight * 0.75) $("map").scrollIntoView();
}
document.addEventListener("click", e => {
  if (e.target.closest("[data-reload]")) location.reload();
  if (e.target.closest("[data-near]")) locate();
  if (e.target.closest("[data-seasonal]")) { withSeasonal = !withSeasonal; route(); }
  if (e.target.closest("[data-places]")) { placesFailed = false; search($("q").value); }
  if (e.target.closest("[data-find]") && map) { if ($("q")) focusSearch(); else { wantFind = true; location.hash = "start"; } }
  if (e.target.closest("[data-new]") && map) { const c = map.getCenter(); open(mc(c.lat, c.lng, Math.max(map.getZoom(), 12)), "_blank", "noopener"); }
  const go = e.target.closest("[data-go]"); if (go) location.hash = go.dataset.go;
  // Bereits offener Kreis: Der Hash aendert sich nicht, deshalb selbst anzeigen
  const a = e.target.closest('a[href^="#k-"],a[href^="#l-"]'); if (a && a.hash === location.hash) route();
  const fb = e.target.closest("[data-f]"); if (fb) location.hash = fb.dataset.f;
});

// ---------- Karte ----------
function style(f) {
  const full = known(f) === GAPS.length, seas = winterOff(f);
  const c = warning(f) ? "#6b7280" : seas ? "#a8551b" : "#d6127e";
  return {radius: f === sel ? 10 : 6, color: f === sel ? "#13242e" : c, weight: f === sel ? 3 : 2, fillColor: c, fillOpacity: full ? 0.9 : 0.15};
}
const visible = f => showC || !f.c;
// Friedhoefe auf Karte und in der Kreisliste ein- oder ausblenden
function toggleC(on) {
  showC = on;
  for (const f of D.fountains) if (f.c) on ? layer.addLayer(markers[f.id]) : layer.removeLayer(markers[f.id]);
  if (sel && !visible(sel)) location.hash = "k-" + sel.k;
  else if (kreis && !sel) panelRegion(kreis);
  else if (near && from && !sel) route();
}
function paint(f) { markers[f.id]?.setStyle(style(f)); }
function initMap() {
  // Mausrad erst nach einem Klick in die Karte, sonst bleibt man beim Scrollen haengen
  map = L.map("map", {preferCanvas: true, scrollWheelZoom: false, minZoom: 5, zoomSnap: 0.5}).fitBounds(GERMANY);
  map.getContainer().addEventListener("mouseleave", () => map.scrollWheelZoom.disable());
  map.on("click", e => {
    map.scrollWheelZoom.enable();
    if (!detail()) return;   // in der Uebersicht reagieren die Kreisflaechen
    // Naechster Brunnen in Fingerbreite; nicht e.containerPoint, das setzt Leaflet auf den getroffenen Punkt
    const p = map.mouseEventToContainerPoint(e.originalEvent);
    let best = null, d = L.Browser.mobile ? 16 : 9;
    for (const f of D.fountains) {
      if (!visible(f)) continue;
      const x = map.latLngToContainerPoint([f.lat, f.lon]).distanceTo(p);
      if (x < d) { d = x; best = f; }
    }
    if (best) location.hash = best.id;
  });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'}).addTo(map);
  const box = L.control({position: "topright"});
  box.onAdd = () => {
    const d = L.DomUtil.create("div", "leaflet-bar mapopt");
    d.innerHTML = `<label><input type="checkbox" id="cem"> Friedhöfe</label>`;
    L.DomEvent.disableClickPropagation(d);
    d.querySelector("input").addEventListener("change", e => toggleC(e.target.checked));
    return d;
  };
  box.addTo(map);
  if (Object.keys(D.numbers).length) {
    const pick = L.control({position: "topright"});
    pick.onAdd = () => {
      const d = L.DomUtil.create("div", "leaflet-bar mapview");
      d.innerHTML = `<label><span>Karte zeigt</span><select id="view" aria-label="Karte zeigt">${Object.entries(VIEWS).map(([v, w]) => `<option value="${v}">${w.name}</option>`).join("")}</select></label>`;
      L.DomEvent.disableClickPropagation(d);
      const s = d.querySelector("select");
      s.value = view;   // manche Browser merken sich die letzte Auswahl
      s.addEventListener("change", () => setView(s.value));
      return d;
    };
    pick.addTo(map);
  }
  const key = L.control({position: "bottomleft"});
  key.onAdd = () => {
    const d = L.DomUtil.create("div", "leaflet-bar mapkey");
    d.innerHTML = keyHtml();
    return d;
  };
  key.addTo(map);
  // Eigener Standort ueber den Brunnen, Antippen geht hindurch
  Object.assign(map.createPane("me").style, {zIndex: 450, pointerEvents: "none"});
  layer = L.layerGroup();
  for (const r of D.regions) {
    const rings = (D.shapes[r.id] || []).map(outline);
    if (!rings.length) continue;
    // Jeder Ring einzeln; ausgeschnittene Staedte liegen als eigene Flaeche darueber
    areas[r.id] = L.polygon(rings, areaStyle(r)).bindTooltip(() => tip(r), {sticky: true})
      .on("click", () => { if (!detail()) go(r.id.startsWith(land) && land ? "k-" + r.id : "l-" + r.id.slice(0, 2)); }).addTo(map);
  }
  map.on("moveend", update);
}
const keyHtml = () => `<b>${VIEWS[view].title}</b>` + [...VIEWS[view].steps, ...(view !== "k" && D.regions.some(r => !D.numbers[r.id]) ? [NODATA] : [])].map(([c, , t]) => `<span><i style="background:${c}"></i>${t}</span>`).join("");
const GERMANY = [[47.27, 5.87], [55.06, 15.04]];
// Tausendstelgrad, erster Punkt absolut, danach Unterschiede (build/kreise.py)
function outline(flat) {
  let a = 0, b = 0; const out = [];
  for (let i = 0; i < flat.length; i += 2) out.push([(a += flat[i]) / 1000, (b += flat[i + 1]) / 1000]);
  return out;
}
// Einzelne Brunnen statt farbiger Flaechen: ab Zoom 9 oder wenn ein Kreis oder "In meiner Naehe" offen ist
const detail = () => map.getZoom() >= 9 || ((!!kreis || (near && !!from)) && map.getZoom() >= 7);
function areaStyle(r) {
  if (map && detail()) return {color: "#13242e", weight: r.id === kreis ? 3 : 1, opacity: r.id === kreis ? 0.9 : 0.35, fillOpacity: 0};
  const c = areaColor(r), other = land && !r.id.startsWith(land);
  return {color: "#fff", weight: 1, opacity: other ? 0.4 : 1, fillColor: c, fillOpacity: other ? 0.2 : 0.85};
}
// Nach jeder Bewegung: passende Ansicht zeigen und die sichtbaren Bundeslaender nachladen
function update() {
  const d = detail();
  for (const r of D.regions) areas[r.id]?.setStyle(areaStyle(r));
  document.querySelector(".mapkey").hidden = d;
  document.querySelector(".mapopt").hidden = !d;
  const pick = document.querySelector(".mapview"); if (pick) pick.hidden = d;
  if (d !== map.hasLayer(layer)) d ? layer.addTo(map) : layer.remove();
  if (!d) return;
  const view = map.getBounds(), need = new Set();
  for (const r of D.regions) if (areas[r.id] && view.intersects(areas[r.id].getBounds())) need.add(r.id.slice(0, 2));
  for (const s of need) loadLand(s).catch(e => console.error(e));
}
const go = h => { if (location.hash === "#" + h) route(); else location.hash = h; };
function fit(ids) {
  const b = L.latLngBounds([]);
  for (const i of ids) if (areas[i]) b.extend(areas[i].getBounds());
  if (b.isValid()) map.fitBounds(b, {padding: [12, 12]});
}

// ---------- In meiner Naehe ----------
// Der Standort bleibt in dieser Variable: nicht gespeichert, nicht gesendet, nicht in der Adresse
let pos = null, me = null, asked = 0, failText = "";
// Bezugspunkt der Liste: eigener Standort oder gesuchter Ort; near ist die Adresse der Liste, solange man in ihr unterwegs ist
let from = null, near = "", withSeasonal = false;
function meters(aLat, aLon, bLat, bLon) {
  const r = Math.PI / 180, h = Math.sin((bLat - aLat) * r / 2) ** 2
    + Math.cos(aLat * r) * Math.cos(bLat * r) * Math.sin((bLon - aLon) * r / 2) ** 2;
  return 12742000 * Math.asin(Math.sqrt(h));
}
const far = m => m < 995 ? Math.max(10, Math.round(m / 10) * 10) + " m" : (m / 1000).toLocaleString("de-DE", {maximumFractionDigits: m < 99500 ? 1 : 0}) + " km";
function heading(f) {
  const y = f.lat - from.lat, x = (f.lon - from.lon) * Math.cos(from.lat * Math.PI / 180);
  return ["nördlich", "nordöstlich", "östlich", "südöstlich", "südlich", "südwestlich", "westlich", "nordwestlich"][Math.round(Math.atan2(x, y) / (Math.PI / 4) + 8) % 8];
}
// Nicht vorschlagen, was OpenStreetMap als kein Trinkwasser, defekt oder nicht oeffentlich fuehrt; im Winter auch nichts Saisonales
const isWinter = () => [10, 11, 0, 1, 2].includes(new Date().getMonth());
const usable = f => visible(f) && !noWater(f) && !f.x && !broken(f) && !["private", "no"].includes(tag(f, "access"));
async function nearest(n) {
  // Bundeslaender nach Entfernung laden, bis kein weiteres mehr einen naeheren Brunnen haben kann
  const dist = {};
  for (const r of D.regions) {
    if (!r.n) continue;
    const s = r.id.slice(0, 2), b = areas[r.id]?.getBounds(), clamp = (v, a, z) => Math.min(Math.max(v, a), z);
    // 3 km Reserve: Die Umrisse sind vereinfacht
    const m = b ? meters(from.lat, from.lon, clamp(from.lat, b.getSouth(), b.getNorth()), clamp(from.lon, b.getWest(), b.getEast())) - 3000 : 0;
    dist[s] = Math.min(dist[s] ?? Infinity, m);
  }
  let best = [], left = 0;
  const rest = Object.keys(dist).sort((a, b) => dist[a] - dist[b]);
  while (rest.length && (best.length < n || dist[rest[0]] < best[n - 1].m)) {
    await loadLand(rest.shift());
    const all = D.fountains.filter(f => usable(f)).map(f => ({f, m: meters(from.lat, from.lon, f.lat, f.lon)})).sort((a, b) => a.m - b.m);
    best = (isWinter() && !withSeasonal ? all.filter(x => !winterOff(x.f)) : all).slice(0, n);
    left = isWinter() && !withSeasonal && best.length ? all.filter(x => winterOff(x.f) && x.m < best[best.length - 1].m).length : 0;
  }
  return {best, left};
}
function drawMe() {
  me?.remove();
  me = L.layerGroup([
    L.circle([from.lat, from.lon], {radius: from.acc || 0, color: "#0060d0", weight: 1, fillOpacity: 0.08, interactive: false, pane: "me"}),
    L.circleMarker([from.lat, from.lon], {radius: 8, color: "#fff", weight: 3, fillColor: from.name ? "#13242e" : "#0060d0", fillOpacity: 1, interactive: false, pane: "me"}),
  ]).addTo(map);
}
const backHome = t => `<button class="back" data-go="start">← ${t ? "Suche und Übersicht" : "Alle Bundesländer"}</button><h2 style="margin-top:4px">${esc(t || "In meiner Nähe")}</h2>`;
function panelNear({best, left}) {
  const hint = f => [winterOff(f) && "im Winter meist abgestellt", warning(f) && "⚠ " + warning(f), !warning(f) && caution(f) && "⚠ " + /<b>(.*?)\.<\/b>/.exec(caution(f))[1],
    f.t.access === "customers" && "nur für Kunden", f.t.access === "permit" && "nur mit Berechtigung", f.t.fee === "yes" && "kostet"].filter(Boolean).join(" · ");
  const place = from.name, r = place && region(from.k);
  $("panel").innerHTML = `${backHome(place)}
    ${place ? `<p class="mut">${r.name === place ? "" : esc(r.name) + ", "}${esc(r.state)} · <a href="#k-${esc(from.k)}">alle ${fmt(r.n)} im ${r.name === place ? "Stadtgebiet" : "Kreis"}</a></p><h3>Die nächsten Wasserstellen</h3>` : ""}
    <p class="disclaimer">In OpenStreetMap als Trinkwasserstellen eingetragen, von mir nicht geprüft. <b>Maßgeblich ist die Beschilderung vor Ort.</b></p>
    ${best[0].m > 50000 ? `<p class="note">Der nächste eingetragene Brunnen ist weit weg. Die Seite kennt nur Brunnen in Deutschland.</p>` : ""}
    <ol class="list">${best.map(({f, m}) => `<li><button data-f="${esc(f.id)}"><span class="near">${far(m)} ${heading(f)}</span>${esc(nameOf(f))}${f.t.name && f.o ? " · " + esc(f.o) : ""}${hint(f) ? `<br><small>${esc(hint(f))}</small>` : ""}</button></li>`).join("")}</ol>
    <p class="mut">${place ? "Entfernung von der Ortsmitte in Luftlinie." : "Entfernung in Luftlinie."}${from.acc > 500 ? ` Dein Standort ist nur auf etwa ${far(from.acc)} genau.` : ""}${left ? ` ${left === 1 ? "Ein näherer Brunnen ist" : left + " nähere Brunnen sind"} nicht dabei, weil ${left === 1 ? "er" : "sie"} im Winter meist abgestellt ${left === 1 ? "ist" : "sind"}. <button class="link" data-seasonal>Auch diese zeigen</button>` : withSeasonal && isWinter() ? ` <button class="link" data-seasonal>Im Winter abgestellte ausblenden</button>` : ""}${showC ? "" : " Friedhöfe sind ausgeblendet."}</p>
    ${place ? `<p><button class="btn" data-find>Anderen Ort suchen</button></p>` : `<p><button class="btn" data-near>Standort aktualisieren</button></p>
    <p class="mut"><small>Deine genaue Position bleibt in deinem Browser. <a href="datenschutz.html">Datenschutz</a></small></p>`}`;
  $("panel").scrollTop = 0;
}
function panelAsk(text) {
  $("panel").innerHTML = `${backHome()}<p${text ? ` class="note"` : ""}>${text || "Die Seite zeigt dir die fünf nächsten eingetragenen Wasserstellen. Dafür fragt dein Browser nach deinem Standort."}</p>
    <p><button class="btn" data-near>${text ? "Noch einmal versuchen" : "Standort verwenden"}</button></p>
    <p class="mut">Oder <button class="link" data-find>such einen Ort</button>.</p>`;
}
function locate() {
  if (!map) return;
  const mine = ++asked;   // Eine weggeklickte Frage meldet sich je nach Browser nie zurueck
  const fail = text => { pos = null; me?.remove(); failText = text; go("naehe"); };
  if (!navigator.geolocation) return fail("Dein Browser kann keinen Standort ermitteln.");
  document.querySelectorAll("[data-near]").forEach(b => { b.dataset.text ??= b.textContent; b.textContent = "Standort wird ermittelt …"; });
  const reset = () => document.querySelectorAll("[data-near][data-text]").forEach(b => { b.textContent = b.dataset.text; delete b.dataset.text; });
  navigator.geolocation.getCurrentPosition(p => {
    if (mine !== asked) return;
    reset();
    pos = {lat: p.coords.latitude, lon: p.coords.longitude, acc: p.coords.accuracy};
    go("naehe");
  }, e => {
    if (mine !== asked) return;
    reset();
    fail(e.code === 1 ? "Der Standort ist für diese Seite nicht freigegeben. Du kannst ihn in den Einstellungen deines Browsers oder Geräts erlauben."
      : "Dein Standort ließ sich gerade nicht ermitteln. Draußen oder mit eingeschaltetem WLAN klappt es oft besser.");
  }, {enableHighAccuracy: true, timeout: 15000, maximumAge: 30000});
}

// ---------- Routing ueber #l-<land>, #k-<kreis> und #<osm-id> ----------
let turn = 0;
async function route() {
  let h = "";
  try { h = decodeURIComponent(location.hash.slice(1)); } catch {}   // z. B. "#%"
  if (h === "mitmachen" || h === "regionen") return;
  const mine = ++turn, prev = sel; sel = null; if (prev) paint(prev);
  const toMap = () => $("map").scrollIntoView({behavior: "smooth"});
  const wait = () => { $("panel").textContent = "Brunnen werden geladen …"; };
  const spot = /^o-(\d{5})-(\d{4,5})$/.exec(h);
  if (!/^[nwr]\d+$/.test(h)) { near = h === "naehe" || spot ? h : ""; if (!near) { from = null; me?.remove(); } }   // von einem Brunnen geht es zurueck in die Liste
  try {
    if (near && h === near) {
      kreis = land = "";
      if (spot) {
        wait(); await loadPlaces(); if (mine !== turn) return;
        const p = places.find(p => p.lat === +spot[1] && p.lon === +spot[2]);
        if (!p) { near = ""; panelHome(); update(); return; }   // Ort inzwischen verschoben oder erfundene Adresse
        from = {lat: p.lat / 1000, lon: p.lon / 1000, name: p.n, k: p.k};
      } else from = pos;
      if (!from) { update(); panelAsk(failText); failText = ""; return $("panel").scrollIntoView({block: "nearest"}); }
      wait(); drawMe();
      const found = await nearest(5); if (mine !== turn) return;
      if (!found.best.length) return panelAsk("Kein passender Brunnen gefunden.");
      const b = L.latLngBounds([[from.lat, from.lon], ...found.best.map(x => [x.f.lat, x.f.lon])]);
      map.fitBounds(b, {padding: [30, 30], maxZoom: 16}); update();
      panelNear(found); return reveal();
    }
    if (h.startsWith("k-") && region(h.slice(2))) {
      kreis = h.slice(2); land = kreis.slice(0, 2);
      if (!loading[land]) wait();
      fit([kreis]); update(); toMap();
      await loadLand(land); if (mine !== turn) return;
      return panelRegion(kreis);
    }
    if (/^[nwr]\d+$/.test(h)) {
      // Direkter Link: Das Bundesland steht nicht in der Adresse, deshalb zur Not alle laden
      if (!byId.has(h)) { wait(); await Promise.all([...new Set(D.regions.filter(r => r.n).map(r => r.id.slice(0, 2)))].map(loadLand)); if (mine !== turn) return; }
      const f = byId.get(h);
      if (f) {
        kreis = f.k; land = f.k.slice(0, 2); sel = f;
        if (!visible(f)) { $("cem").checked = true; toggleC(true); }
        openF(f); update(); paint(f); return reveal();
      }
    }
    kreis = "";
    if (/^l-\d\d$/.test(h) && stateName(h.slice(2))) {
      land = h.slice(2); panelLand(land); fit(ofState(land).map(r => r.id)); update(); return toMap();
    }
    const back = land; land = ""; panelHome(); if (back) map.fitBounds(GERMANY); update();
  } catch (e) {
    console.error(e);
    if (mine === turn) $("panel").innerHTML = failed;
  }
}

document.addEventListener("input", e => { if (e.target.id === "q") search(e.target.value); });
// Ortsliste schon beim Antippen des Suchfelds holen; Eingabetaste oeffnet den ersten Treffer
document.addEventListener("focusin", e => { if (e.target.id === "q") loadPlaces().catch(e => console.error(e)); });
document.addEventListener("keydown", e => { if (e.target.id === "q" && e.key === "Enter") $("hits").querySelector("a")?.click(); });

(async () => {
  $("panel").textContent = "Brunnen werden geladen …";
  try {
    // Ohne die amtlichen Zahlen fehlt nur die Auswahl der Ansichten
    const [index, k, z] = await Promise.all([getJson("data/index.json"), getJson("data/kreise.json"),
      getJson("data/kreiszahlen.json").catch(e => { console.error(e); return {kreise: {}}; })]);
    if (z.stand) $("area-stamp").textContent = `Gebietsstand ${z.stand};`;
    D = {...index, shapes: k.shapes, numbers: z.kreise, fountains: []};
  } catch (e) {
    console.error(e);
    $("panel").innerHTML = failed;
    return;
  }
  renderFigs(); initMap(); panelHome(); route();
  addEventListener("hashchange", route);
})();
}
