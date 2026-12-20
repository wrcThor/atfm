#!/usr/bin/env python3
"""Holt alle Trinkbrunnen in Rheinland-Pfalz und Hessen aus OSM (Overpass)
und schreibt sie, nach Bundesland und Kreis gruppiert, nach site/data/fountains.json.

Aufruf: python3 fetch.py [ausgabe.json]
Gedacht fuer einen naechtlichen Lauf (z. B. GitHub Actions).
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "site" / "data" / "fountains.json"
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
STATES = {"06": "Hessen", "07": "Rheinland-Pfalz"}

QUERY = """[out:json][timeout:600];
area["ISO3166-2"~"^DE-(RP|HE)$"]["admin_level"="4"]->.st;
rel(area.st)["boundary"="administrative"]["admin_level"="6"];
map_to_area->.kreise;
foreach.kreise->.k(
  .k out tags;
  nwr["amenity"="drinking_water"](area.k);
  out tags center;
);"""

PLACES = """[out:json][timeout:300];
area["ISO3166-2"~"^DE-(RP|HE)$"]["admin_level"="4"]->.st;
node["place"~"^(city|town|village|suburb|quarter|hamlet)$"]["name"](area.st);
out qt;"""

# Tags, die die Seite anzeigt oder abfragt; der Rest bleibt in OSM.
KEEP = {
    "name", "description", "operator", "access", "fee", "bottle", "wheelchair",
    "seasonal", "drinking_water", "drinking_water:legal", "drinking_water:seasonal",
    "fountain", "natural", "man_made", "disused", "opening_hours", "check_date",
    "survey:date", "image", "wikimedia_commons", "addr:street", "addr:city",
    "dog", "covered", "indoor", "level",
}


def overpass(query):
    data = urllib.parse.urlencode({"data": query}).encode()
    last = None
    for url in ENDPOINTS:
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, data=data, headers={"User-Agent": "atfm-build/0.1"})
                with urllib.request.urlopen(req, timeout=660) as r:
                    return json.load(r)
            except Exception as e:  # naechster Versuch / naechster Server
                last = f"{url}: {e}"
                time.sleep(60)
    raise SystemExit(f"Overpass nicht erreichbar: {last}")


def main():
    elements = overpass(QUERY)["elements"]
    kreise, seen, fountains = {}, set(), []
    cur = None
    for el in elements:
        if el["type"] == "area":
            rs = el["tags"].get("de:regionalschluessel", "")
            cur = None
            if rs[:2] in STATES:
                cur = rs[:5]
                kreise[cur] = {"id": cur, "name": el["tags"].get("name", cur), "state": STATES[rs[:2]]}
            continue
        if cur is None:
            continue
        key = f"{el['type'][0]}{el['id']}"
        if key in seen:
            continue
        seen.add(key)
        lat = el.get("lat", el.get("center", {}).get("lat"))
        lon = el.get("lon", el.get("center", {}).get("lon"))
        if lat is None:
            continue
        tags = {k: v for k, v in el.get("tags", {}).items() if k in KEEP}
        fountains.append({"id": key, "lat": round(lat, 6), "lon": round(lon, 6), "k": cur, "t": tags})

    time.sleep(5)
    places = [(p["lat"], p["lon"], p["tags"]["name"]) for p in overpass(PLACES)["elements"]]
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
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "regions": regions,
        "fountains": fountains,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(fountains)} Brunnen in {len(regions)} Kreisen -> {OUT}")


if __name__ == "__main__":
    main()
