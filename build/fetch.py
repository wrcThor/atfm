#!/usr/bin/env python3
"""Holt alle Trinkbrunnen in Rheinland-Pfalz und Hessen aus OpenStreetMap
und schreibt sie, nach Bundesland und Kreis gruppiert, nach site/data/fountains.json.

Quelle sind die taeglichen Geofabrik-Auszuege (keine Overpass-API: die oeffentlichen
Server sind oft ueberlastet und nicht fuer automatische Abrufe gedacht).
Braucht das Programm "osmium" (Paket osmium-tool).

Aufruf: fetch.py [Zieldatei]   Umgebungsvariable PBF_DIR: Ordner fuer die Auszuege
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "site" / "data" / "fountains.json"
EXTRACTS = ["rheinland-pfalz", "hessen"]
URL = "https://download.geofabrik.de/europe/germany/{0}/{0}-latest.osm.pbf"
STATES = {"06": "Hessen", "07": "Rheinland-Pfalz"}
PLACES = {"city", "town", "village", "suburb", "quarter", "hamlet"}

# Tags, die die Seite anzeigt oder abfragt; der Rest bleibt in OSM.
KEEP = {
    "name", "description", "operator", "access", "fee", "bottle", "wheelchair",
    "seasonal", "drinking_water", "drinking_water:legal", "drinking_water:seasonal",
    "fountain", "natural", "man_made", "disused", "opening_hours", "check_date",
    "survey:date", "image", "wikimedia_commons", "addr:street", "addr:city",
    "dog", "covered", "indoor", "level", "access:conditional", "note", "charge",
    "water_characteristic", "website", "wikipedia",
}


def download(name, folder):
    """Laedt einen Auszug mit curl: Es probiert IPv6 und IPv4 parallel und meldet die echte Fehlerursache."""
    dest = folder / f"{name}.osm.pbf"
    if dest.exists():
        return dest
    part = dest.with_suffix(".part")
    for attempt in range(4):
        # Im zweiten Durchgang nur IPv4, falls IPv6 auf dem Server nicht geht
        ip = ["--ipv4"] if attempt % 2 else []
        r = subprocess.run(["curl", "--fail", "--silent", "--show-error", "--location", *ip,
                            "--connect-timeout", "30", "--max-time", "1200",
                            "--retry", "2", "--retry-delay", "30", "--retry-all-errors",
                            "--user-agent", "atfm-build/0.3 (+https://atfm.de)",
                            "--output", str(part), URL.format(name)], capture_output=True, text=True)
        if r.returncode == 0 and part.stat().st_size > 100_000:
            part.rename(dest)
            return dest
        print(f"{name}, Versuch {attempt + 1}{' (nur IPv4)' if ip else ''}: curl {r.returncode} {r.stderr.strip()}", file=sys.stderr)
        if attempt < 3:
            time.sleep(120 * (attempt + 1))
    raise SystemExit(f"Geofabrik-Auszug {name} nicht ladbar")

def features(name, folder):
    """Trinkbrunnen, Orte und Kreisgrenzen eines Auszugs als GeoJSON-Objekte."""
    pbf = download(name, folder)
    small = folder / f"{name}-filtered.osm.pbf"
    seq = folder / f"{name}.geojsonseq"
    subprocess.run(["osmium", "tags-filter", str(pbf), "nwr/amenity=drinking_water",
                    "n/place=" + ",".join(sorted(PLACES)), "r/admin_level=6",
                    "-o", str(small), "--overwrite"], check=True)
    subprocess.run(["osmium", "export", str(small), "-f", "geojsonseq", "-x", "print_record_separator=false",
                    "-a", "type,id", "-o", str(seq), "--overwrite"], check=True)
    with open(seq, encoding="utf-8") as f:
        for line in f:
            yield json.loads(line)


def points(coords):
    if isinstance(coords[0], (int, float)):
        yield coords
    else:
        for c in coords:
            yield from points(c)


def bbox(geom):
    xs, ys = zip(*((p[0], p[1]) for p in points(geom["coordinates"])))
    return min(xs), min(ys), max(xs), max(ys)


def inside(x, y, geom):
    """Punkt in (Multi-)Polygon, gerade/ungerade ueber alle Ringe (Loecher zaehlen mit)."""
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    hit = False
    for poly in polys:
        for ring in poly:
            for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                    hit = not hit
    return hit


def load(folder):
    kreise, shapes, raw, places = {}, {}, {}, {}
    for name in EXTRACTS:
        for ft in features(name, folder):
            p, g = ft["properties"], ft["geometry"]
            rs = p.get("de:regionalschluessel", "")
            if g["type"] in ("Polygon", "MultiPolygon") and p.get("admin_level") == "6" \
                    and p.get("boundary") == "administrative" and rs[:2] in STATES:
                kreise[rs[:5]] = {"id": rs[:5], "name": p.get("name", rs[:5]), "state": STATES[rs[:2]]}
                shapes[rs[:5]] = (bbox(g), g)
            if p.get("amenity") == "drinking_water":
                x1, y1, x2, y2 = bbox(g)
                raw[f"{p['@type'][0]}{p['@id']}"] = ((x1 + x2) / 2, (y1 + y2) / 2, p)
            if g["type"] == "Point" and p.get("place") in PLACES and p.get("name"):
                places[p["@id"]] = (g["coordinates"][1], g["coordinates"][0], p["name"])
    fountains = []
    for key, (x, y, p) in raw.items():
        k = next((k for k, ((x1, y1, x2, y2), g) in shapes.items()
                  if x1 <= x <= x2 and y1 <= y <= y2 and inside(x, y, g)), None)
        if k:
            fountains.append({"id": key, "lat": round(y, 6), "lon": round(x, 6), "k": k,
                              "t": {t: v for t, v in p.items() if t in KEEP}})
    return kreise, fountains, list(places.values())


def check(kreise, fountains):
    """Bricht ab, statt auffaellig unvollstaendige Daten zu veroeffentlichen."""
    if not OUT.exists():
        return
    old = json.loads(OUT.read_text(encoding="utf-8"))
    if len(kreise) < len(old["regions"]) or len(fountains) < 0.9 * len(old["fountains"]):
        raise SystemExit(f"Daten wirken unvollstaendig: {len(fountains)} Brunnen in {len(kreise)} Kreisen, "
                         f"bisher {len(old['fountains'])} in {len(old['regions'])}")


def main():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(os.environ.get("PBF_DIR") or tmp)
        kreise, fountains, places = load(folder)
    check(kreise, fountains)
    grid = {}
    for p in places:
        grid.setdefault((int(p[0] * 20), int(p[1] * 20)), []).append(p)
    for f in fountains:
        gy, gx = int(f["lat"] * 20), int(f["lon"] * 20)
        best, bd = None, 9e9
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                for p in grid.get((gy + dy, gx + dx), ()):
                    d = (p[0] - f["lat"]) ** 2 + ((p[1] - f["lon"]) * 0.64) ** 2
                    if d < bd:
                        best, bd = p, d
        if best:
            f["o"] = best[2]

    counts = {}
    for f in fountains:
        counts[f["k"]] = counts.get(f["k"], 0) + 1
    regions = sorted(
        ({**k, "n": counts.get(k["id"], 0)} for k in kreise.values()),
        key=lambda r: (r["state"], r["name"]),
    )
    fountains.sort(key=lambda f: (f["k"], f.get("o", "~"), f["t"].get("name", "~"), f["id"]))
    out = {
        "attribution": "© OpenStreetMap-Mitwirkende, https://www.openstreetmap.org/copyright",
        "license": "ODbL 1.0, https://opendatacommons.org/licenses/odbl/1-0/",
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "regions": regions,
        "fountains": fountains,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(fountains)} Brunnen in {len(regions)} Kreisen -> {OUT}")


if __name__ == "__main__":
    main()
