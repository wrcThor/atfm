#!/usr/bin/env python3
"""Filtert die Trinkbrunnen aus OpenStreetMap und erzeugt Connect-IQ-Ressourcen.

Filterregeln (abgestimmt am 2026-12-20):
  Ausschluss (nicht trinkbar):
    - drinking_water=no (auch die Schreibweise drinking_water=legal:no)
    - drinking_water:legal=no
    - Name enthält "Gießwasser"
    - außer Betrieb (out_of_order in build/regeln.py)
    - Freitext deutet auf "kein Trinkwasser" (Kennzeichen "x" aus build/fetch.py)
    - Quellen und Grundwasserbrunnen, die nur drinking_water=yes tragen (Kennzeichen "e"):
      oft nicht geprüft oder nicht zugänglich, sie stehen nur auf der Website
  Behalten mit Markierung:
    - Quellen (natural=spring/hot_spring)      -> Flag SPRING
    - im Winter abgestellt (winter_off in build/regeln.py) -> Flag SEASONAL
  Behalten, nur informativ markiert:
    - eingeschränkter Zugang (access=private/no/customers/permit) oder Warnhinweis ("Achtung") -> Flag RESTRICTED
    - (bedingt trinkbar, unbehandelt, eigene Gefahr: nur auf der Website, doubtful in build/regeln.py)
    - kostenpflichtig (fee=yes)                            -> Flag FEE
    - auf einem Friedhof (Kennzeichen "c" aus build/fetch.py) -> Flag CEMETERY
  Nahe Duplikate (<20 m) bleiben erhalten.

Ausgabe (Standard: der Ordner garmin/):
  fountains_filtered.csv        lesbare Kontrollliste
  fountains_excluded.csv        ausgeschlossene Einträge mit Grund
  resources/jsonData/d*.json      ein Zahlenfeld je Block (80 Blöcke mit etwa gleich vielen Brunnen)
  resources/jsonData/fountains.xml  Ressourcen-Deklaration
  resources/jsonData/index.json     Rechteck je Block (für die App)
  source/TileTable.mc             Blocknummer -> Ressourcen-ID für Monkey C

Blockformat: flaches Integer-Array [latE5, lonE5, flags, latE5, lonE5, flags, ...]
Namen je Block in n*.json (gleiche Reihenfolge).

Angaben für die Detailansicht je Block in i*.json (gleiche Reihenfolge wie d*.json und n*.json).

Quelle ist die nächtlich aktualisierte Datei ../site/data/fountains.json (vorher `git pull`).

Aufruf: python3 build_fountains.py [fountains.json] [ausgabeordner]
"""
import csv
import json
import math
import random
import re
import sys
from pathlib import Path

GARMIN = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else GARMIN.parent / "site" / "data" / "fountains.json"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else GARMIN

sys.path.insert(0, str(GARMIN.parent / "build"))
from regeln import doubtful, not_drinkable, out_of_order, tag, winter_off   # noqa: E402

BLOCKS = 80   # je drei Ressourcen; ueber 254 Ressourcen insgesamt baut der Compiler nicht zuverlaessig
NAME_MAX = 28
DETAIL_MAX = 60

F_SPRING, F_SEASONAL, F_RESTRICTED, F_FEE, F_CEMETERY = 1, 2, 4, 8, 16


def g(row, key):
    return (row.get(key) or "").strip()


def exclusion_reason(row):
    if not_drinkable(row):
        return not_drinkable(row)
    if "gießwasser" in g(row, "name").lower():
        return "Name Gießwasser"
    if out_of_order(row):
        return "außer Betrieb"
    if row.get("x"):
        return "Hinweis auf kein Trinkwasser"
    if doubtful(row):
        return "bedingt trinkbar, unbehandelt oder auf eigene Gefahr"
    if row.get("e") in ("quelle", "schacht") and not row.get("v"):
        return "Quelle oder Grundwasserbrunnen, nur auf der Website"
    return None


def flags_for(row):
    f = 0
    if g(row, "natural") in ("spring", "hot_spring"):
        f |= F_SPRING
    if winter_off(row):
        f |= F_SEASONAL
    if g(row, "access").lower() in ("private", "no", "customers", "permit"):
        f |= F_RESTRICTED
    if g(row, "fee").lower() == "yes":
        f |= F_FEE
    if row.get("c"):
        f |= F_CEMETERY
    # Modelle ohne Touchscreen koennen die Details nicht oeffnen: Das Zeichen "!" zeigt jede Warnung an
    if any(i.startswith("Achtung") for i in details(row)):
        f |= F_RESTRICTED
    return f


def short_name(row, flags):
    """Eigenname oder Art + Ort, z. B. "Brunnen Bodenheim"."""
    name = g(row, "name")
    if not name:
        if flags & F_SPRING:
            name = "Quelle"
        elif flags & F_CEMETERY:
            name = "Friedhof"
        elif "water_tap" in (g(row, "man_made"), g(row, "fountain")):
            name = "Wasserhahn"
        else:
            name = "Brunnen"
        place = g(row, "place").split(" (")[0]
        if place:
            name = f"{name} {place}"
    return name if len(name) <= NAME_MAX else name[: NAME_MAX - 1] + "…"


YESNO = {"yes": "ja", "no": "nein", "limited": "eingeschränkt", "customers": "nur Kunden",
         "private": "privat", "permissive": "geduldet", "conditional": "bedingt",
         "permit": "nur mit Berechtigung", "bad": "schlecht"}


def details(row):
    """Alle bekannten Angaben als Zeilen für die Detailansicht; Unbekanntes steht gesammelt am Ende."""
    known, unknown = [], []

    def add(label, value, ask=True):
        if value:
            known.append(f"{label}: {value}")
        elif ask:
            unknown.append(label)

    def yn(key):
        v = g(row, key).lower()
        return YESNO.get(v, v)

    # Hinweise zum Wasser zuerst: Was unten nicht mehr passt, zeigt der Edge nicht an
    if re.search(r"Heilwasser|therapeutic", g(row, "description"), re.I):
        add("Achtung", "Heilwasser, Höchstmenge beachten")
    if row.get("c"):
        # Viele Haehne auf Friedhoefen sind nur zum Giessen da
        if "yes" in (tag(row, "drinking_water"), tag(row, "drinking_water:legal")):
            add("Lage", "auf einem Friedhof")
        else:
            add("Achtung", "Friedhof, Trinkbarkeit unbestätigt")
    level = g(row, "level")
    add("Lage", ", ".join((["im Gebäude"] if g(row, "indoor") == "yes" else [])
                          + ([f"Etage {level}"] if level not in ("", "0") else [])), ask=False)
    add("Flaschen füllen", yn("bottle") or ("ja" if g(row, "fountain") == "bottle_refill" else ""))
    s = g(row, "seasonal").lower()
    add("Im Winter", "abgestellt" if winter_off(row) else "in Betrieb" if s == "no" else "")
    f = yn("fee")
    add("Kosten", {"ja": "kostet", "nein": "kostenlos"}.get(f, f))
    add("Rollstuhl", yn("wheelchair"))
    a = g(row, "access").lower()
    add("Zugang", "" if a in ("", "yes", "public") else YESNO.get(a, a), ask=False)
    add("Offen", g(row, "opening_hours"), ask=False)
    addr = " ".join(x for x in (g(row, "addr:street"), g(row, "addr:city")) if x)
    add("Adresse", addr, ask=False)
    add("Betreiber", g(row, "operator"), ask=False)
    add("OSM-Stand", g(row, "check_date") or g(row, "survey:date"), ask=False)
    add("Info", g(row, "description"), ask=False)
    if unknown:
        known.append("Unbekannt: " + ", ".join(unknown))
    return [x if len(x) <= DETAIL_MAX else x[: DETAIL_MAX - 1] + "…" for x in known]


def e5(p):
    return round(p["lat"] * 1e5), round(p["lon"] * 1e5)


def split(points):
    """Teilt die Brunnen in BLOCKS Rechtecke mit etwa gleich vielen Punkten: immer das groesste Stueck
    quer zur laengeren Seite halbieren. Der Edge laedt nur die Bloecke in der Umgebung."""
    blocks = [sorted(points, key=lambda p: (e5(p), p["id"]))]
    while len(blocks) < BLOCKS:
        blocks.sort(key=len)
        b = blocks.pop()
        la, lo = zip(*map(e5, b))
        axis = 0 if max(la) - min(la) > (max(lo) - min(lo)) * 0.63 else 1
        b.sort(key=lambda p: (e5(p)[axis], p["id"]))
        blocks += [b[:len(b) // 2], b[len(b) // 2:]]
    return sorted(blocks, key=lambda b: (min(e5(p)[0] for p in b), min(e5(p)[1] for p in b)))


def write_blocks(blocks, jd, table):
    def put(name, content):
        (jd / name).write_text(json.dumps(content, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    index, xml = [], ["<resources>"]
    for i, b in enumerate(blocks):
        put(f"d{i}.json", [v for p in b for v in (*e5(p), p["flags"])])
        put(f"n{i}.json", [p["name"] for p in b])
        put(f"i{i}.json", ["\n".join(p["info"]) for p in b])
        xml += [f'    <jsonData id="{t}{i}" filename="{t}{i}.json" />' for t in "dni"]
        la, lo = zip(*map(e5, b))
        index += [min(la), min(lo), max(la), max(lo)]
    put("index.json", index)   # Rechteck je Block: Sued, West, Nord, Ost
    xml += ['    <jsonData id="blockIndex" filename="index.json" />', "</resources>"]
    (jd / "fountains.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    o = ["// Automatisch erzeugt von tools/build_fountains.py – nicht von Hand ändern.", "import Toybox.Lang;", "", "module TileTable {"]
    for fn, t in (("data", "d"), ("names", "n"), ("infos", "i")):
        o += [f"    function {fn}(key as Number) as ResourceId or Null {{", "        switch (key) {"]
        o += [f"            case {i}: return Rez.JsonData.{t}{i};" for i in range(len(blocks))]
        o += ["        }", "        return null;", "    }", ""]
    o[-1] = "}"
    table.write_text("\n".join(o) + "\n", encoding="utf-8")


def write_nearest_tests(points, dest):
    """60 zufaellige Orte mit dem naechsten Brunnen aus einer vollstaendigen Suche, als Gegenprobe fuer die Blocksuche."""
    rnd, pts, spots = random.Random(7), [e5(p) for p in points], []
    while len(spots) < 60:
        p, wide = rnd.choice(pts), len(spots) % 3 == 0
        la, lo = p[0] / 1e5 + rnd.gauss(0, .3 if wide else .06), p[1] / 1e5 + rnd.gauss(0, .45 if wide else .09)
        if 47.3 < la < 55 and 6 < lo < 15:
            cos = math.cos(math.radians(la))
            spots.append(f"[{la:.5f}d, {lo:.5f}d, {min(math.hypot(a - la * 1e5, (b - lo * 1e5) * cos) for a, b in pts) * 1.11195:.0f}]")
    dest.write_text("""// Automatisch erzeugt von tools/build_fountains.py – nicht von Hand ändern.
import Toybox.Lang;
import Toybox.Test;

// Breite, Länge und Entfernung in Metern zum nächsten Brunnen, in Python durch vollständige Suche bestimmt
(:test)
function testNearestLikeFullSearch(logger as Test.Logger) as Boolean {
    var t = [""" + ",\n        ".join(spots) + """];
    var f = new FountainFinder();
    var bad = 0;
    for (var i = 0; i < t.size(); i++) {
        f.update(t[i][0] as Double, t[i][1] as Double);
        var d = f.found ? f.distance.toNumber() : -1;
        var want = t[i][2] as Number;
        if ((want <= 48000 && (d - want).abs() > 3 + want / 1000) || (want > 50000 && d >= 0)) {
            bad++;
            logger.debug("falsch " + t[i] + " -> " + d);
        }
    }
    logger.debug("geprueft=" + t.size() + " falsch=" + bad);
    return bad == 0;
}
""", encoding="utf-8")


def read_kept(src):
    """Alle Eintraege der Website, getrennt in Brunnen fuer das Datenfeld und Ausgeschlossene."""
    rows = [{**f["t"], "x": f.get("x"), "c": f.get("c"), "e": f.get("e"), "v": f.get("v"), "id": f["id"], "lat": f["lat"], "lon": f["lon"], "place": f.get("o", "")}
            for f in json.loads(src.read_text(encoding="utf-8"))["fountains"]]
    kept, excluded = [], []
    for row in rows:
        reason = exclusion_reason(row)
        if reason:
            excluded.append((row, reason))
            continue
        fl = flags_for(row)
        kept.append({
            "id": g(row, "id"),
            "lat": float(row["lat"]),
            "lon": float(row["lon"]),
            "flags": fl,
            "name": short_name(row, fl),
            "info": details(row),
        })
    return kept, excluded


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    kept, excluded = read_kept(SRC)

    jd = OUT / "resources" / "jsonData"
    jd.mkdir(parents=True, exist_ok=True)
    for old in jd.glob("*.json"):
        old.unlink()

    with (OUT / "fountains_filtered.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "lat", "lon", "name", "spring", "seasonal", "restricted", "fee"])
        for k in kept:
            fl = k["flags"]
            w.writerow([k["id"], k["lat"], k["lon"], k["name"],
                        int(bool(fl & F_SPRING)), int(bool(fl & F_SEASONAL)),
                        int(bool(fl & F_RESTRICTED)), int(bool(fl & F_FEE))])
    with (OUT / "fountains_excluded.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "lat", "lon", "name", "grund"])
        for row, reason in excluded:
            w.writerow([g(row, "id"), row["lat"], row["lon"], g(row, "name"), reason])

    blocks = split(kept)
    write_blocks(blocks, jd, OUT / "source" / "TileTable.mc")
    write_nearest_tests(kept, OUT / "source" / "NearestTests.mc")

    def cnt(bit):
        return sum(1 for k in kept if k["flags"] & bit)

    reasons = {}
    for _, r in excluded:
        reasons[r] = reasons.get(r, 0) + 1
    print(f"Eingelesen:     {len(kept) + len(excluded)}")
    print(f"Ausgeschlossen: {len(excluded)}  {reasons}")
    print(f"Behalten:       {len(kept)}  (Quelle {cnt(F_SPRING)}, saisonal {cnt(F_SEASONAL)}, "
          f"eingeschränkt {cnt(F_RESTRICTED)}, kostenpflichtig {cnt(F_FEE)}, Friedhof {cnt(F_CEMETERY)})")
    print(f"Blöcke:         {len(blocks)} mit {min(map(len, blocks))} bis {max(map(len, blocks))} Brunnen")
    print(f"Ausgabe:        {OUT}")


if __name__ == "__main__":
    main()
