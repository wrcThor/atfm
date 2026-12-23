#!/usr/bin/env python3
"""Filtert die Trinkbrunnen aus OpenStreetMap und erzeugt Connect-IQ-Ressourcen.

Filterregeln (abgestimmt am 2026-12-20):
  Ausschluss (nicht trinkbar):
    - drinking_water=no
    - drinking_water:legal=no
    - Name enthält "Gießwasser"
    - disused=yes oder operational_status kaputt/geschlossen
    - Freitext deutet auf "kein Trinkwasser" (Kennzeichen "x" aus build/fetch.py)
    - Quellen und Grundwasserbrunnen, die nur drinking_water=yes tragen (Kennzeichen "e"):
      oft nicht geprüft oder nicht zugänglich, sie stehen nur auf der Website
  Behalten mit Markierung:
    - Quellen (natural=spring/hot_spring)      -> Flag SPRING
    - im Winter abgestellt (siehe winter_off, gleiche Regel wie in site/app.js) -> Flag SEASONAL
  Behalten, nur informativ markiert:
    - eingeschränkter Zugang (access=private/no/customers/permit) -> Flag RESTRICTED
    - Wasser nur bedingt trinkbar oder unbehandelt                -> Flag RESTRICTED
    - kostenpflichtig (fee=yes)                            -> Flag FEE
    - auf einem Friedhof (Kennzeichen "c" aus build/fetch.py) -> Flag CEMETERY
  Nahe Duplikate (<20 m) bleiben erhalten.

Ausgabe (Standard: der Ordner garmin/):
  fountains_filtered.csv        lesbare Kontrollliste
  fountains_excluded.csv        ausgeschlossene Einträge mit Grund
  resources/jsonData/tile_*.json  ein Kachel-Array je 0,25°-Kachel
  resources/jsonData/fountains.xml  Ressourcen-Deklaration
  resources/jsonData/index.json     Kachel-Index (für die App)
  source/TileTable.mc             Kachelschlüssel -> Ressourcen-ID für Monkey C

Kachelformat: flaches Integer-Array [latE5, lonE5, flags, latE5, lonE5, flags, ...]
Namen pro Kachel in tile_*_names.json (gleiche Reihenfolge).

Angaben für die Detailansicht pro Kachel in tile_*_info.json (gleiche Reihenfolge).

Quelle ist die nächtlich aktualisierte Datei ../site/data/fountains.json (vorher `git pull`).

Aufruf: python3 build_fountains.py [fountains.json] [ausgabeordner]
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

GARMIN = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else GARMIN.parent / "site" / "data" / "fountains.json"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else GARMIN

# Die Website zeigt ganz Deutschland. So viele Kacheln passen nicht in den Speicher des Edge, deshalb
# bleibt das Datenfeld bei Hessen und Rheinland-Pfalz, bis die neue Aufteilung eingebaut ist.
STATES = ("06", "07")
TILE_DEG = 0.25
NAME_MAX = 28
DETAIL_MAX = 60

F_SPRING, F_SEASONAL, F_RESTRICTED, F_FEE, F_CEMETERY = 1, 2, 4, 8, 16


def g(row, key):
    return (row.get(key) or "").strip()


WINTER = re.compile(r"\bno\s*@\s*\(?\s*winter", re.I)
WINTER_HOURS = re.compile(r"\bwinter off|\bNov-Mar off|^(Apr|May)-Oct\b", re.I)


def winter_off(row):
    """Im Winter abgestellt? Gleiche Regel wie winterOff und seasonal in site/app.js."""
    return bool(g(row, "seasonal").lower() not in ("", "no")
                or WINTER.search(g(row, "access:conditional"))
                or WINTER_HOURS.search(g(row, "opening_hours"))
                or g(row, "drinking_water:seasonal") == "yes"
                or "seasonal" in g(row, "drinking_water"))


def exclusion_reason(row):
    if g(row, "drinking_water").lower() == "no":
        return "drinking_water=no"
    if g(row, "drinking_water:legal").lower() == "no":
        return "drinking_water:legal=no"
    if "gießwasser" in g(row, "name").lower():
        return "Name Gießwasser"
    if g(row, "disused").lower() == "yes":
        return "disused=yes"
    if g(row, "operational_status").lower() in ("broken", "closed", "out_of_order", "non-operational"):
        return "außer Betrieb"
    if row.get("x"):
        return "Hinweis auf kein Trinkwasser"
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
    if g(row, "drinking_water") in ("conditional", "untreated"):
        f |= F_RESTRICTED
    if g(row, "fee").lower() == "yes":
        f |= F_FEE
    if row.get("c"):
        f |= F_CEMETERY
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
    add("Achtung", {"conditional": "nur bedingt trinkbar", "untreated": "Wasser unbehandelt"}
        .get(g(row, "drinking_water"), ""), ask=False)
    if re.search(r"Heilwasser|therapeutic", g(row, "description"), re.I):
        add("Achtung", "Heilwasser, Höchstmenge beachten")
    if row.get("c"):
        # Viele Haehne auf Friedhoefen sind nur zum Giessen da
        if "yes" in (g(row, "drinking_water"), g(row, "drinking_water:legal")):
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
    add("Geprüft", g(row, "check_date") or g(row, "survey:date"), ask=False)
    add("Info", g(row, "description"), ask=False)
    if unknown:
        known.append("Unbekannt: " + ", ".join(unknown))
    return [x if len(x) <= DETAIL_MAX else x[: DETAIL_MAX - 1] + "…" for x in known]


def tile_key(lat, lon):
    return math.floor(lat / TILE_DEG), math.floor(lon / TILE_DEG)


def tile_code(ty, tx):
    """Schlüssel einer Kachel in der App: ty * 1000 + tx (gilt für 0 <= tx < 1000)."""
    assert 0 <= tx < 1000 and ty >= 0, (ty, tx)
    return ty * 1000 + tx


def write_tile_table(keys, path):
    """Erzeugt TileTable.mc: Kachelschlüssel -> Ressourcen-ID (Monkey C kennt kein loadResource per Name)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    out = ["// Automatisch erzeugt von tools/build_fountains.py – nicht von Hand ändern.",
           "import Toybox.Lang;", "", "module TileTable {", "    const TILE_DEG = %s;" % TILE_DEG, ""]
    for fn, suffix in (("data", ""), ("names", "_names"), ("infos", "_info")):
        out.append(f"    function {fn}(key as Number) as ResourceId or Null {{")
        out.append("        switch (key) {")
        for ty, tx in keys:
            out.append(f"            case {tile_code(ty, tx)}: return Rez.JsonData.tile_{ty}_{tx}{suffix};")
        out.append("        }")
        out.append("        return null;")
        out.append("    }")
        out.append("")
    out.append("}")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [{**f["t"], "x": f.get("x"), "c": f.get("c"), "e": f.get("e"), "v": f.get("v"), "id": f["id"], "lat": f["lat"], "lon": f["lon"], "place": f.get("o", "")}
            for f in json.loads(SRC.read_text(encoding="utf-8"))["fountains"] if f["k"][:2] in STATES]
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

    jd = OUT / "resources" / "jsonData"
    jd.mkdir(parents=True, exist_ok=True)
    for old in jd.glob("tile_*.json"):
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

    tiles = {}
    for k in kept:
        tiles.setdefault(tile_key(k["lat"], k["lon"]), []).append(k)

    xml = ['<resources>']
    index = []
    for (ty, tx), pts in sorted(tiles.items()):
        tid = f"tile_{ty}_{tx}".replace("-", "m")
        data = []
        for p in pts:
            data += [round(p["lat"] * 1e5), round(p["lon"] * 1e5), p["flags"]]
        (jd / f"{tid}.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
        (jd / f"{tid}_names.json").write_text(
            json.dumps([p["name"] for p in pts], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (jd / f"{tid}_info.json").write_text(
            json.dumps(["\n".join(p["info"]) for p in pts], ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        xml.append(f'    <jsonData id="{tid}_info" filename="{tid}_info.json" />')
        xml.append(f'    <jsonData id="{tid}" filename="{tid}.json" />')
        xml.append(f'    <jsonData id="{tid}_names" filename="{tid}_names.json" />')
        index += [ty, tx, len(pts)]
    (jd / "index.json").write_text(json.dumps(index, separators=(",", ":")), encoding="utf-8")
    xml.append('    <jsonData id="tileIndex" filename="index.json" />')
    xml.append('</resources>')
    (jd / "fountains.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")
    write_tile_table(sorted(tiles), OUT / "source" / "TileTable.mc")

    def cnt(bit):
        return sum(1 for k in kept if k["flags"] & bit)

    reasons = {}
    for _, r in excluded:
        reasons[r] = reasons.get(r, 0) + 1
    largest = max(len(v) for v in tiles.values())
    print(f"Eingelesen:     {len(rows)}")
    print(f"Ausgeschlossen: {len(excluded)}  {reasons}")
    print(f"Behalten:       {len(kept)}  (Quelle {cnt(F_SPRING)}, saisonal {cnt(F_SEASONAL)}, "
          f"eingeschränkt {cnt(F_RESTRICTED)}, kostenpflichtig {cnt(F_FEE)}, Friedhof {cnt(F_CEMETERY)})")
    print(f"Kacheln:        {len(tiles)} à {TILE_DEG}°, größte Kachel {largest} Punkte")
    print(f"Ausgabe:        {OUT}")


if __name__ == "__main__":
    main()
