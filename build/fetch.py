#!/usr/bin/env python3
"""Haelt die Trinkbrunnen in Rheinland-Pfalz und Hessen aus OpenStreetMap aktuell
und schreibt sie, nach Bundesland und Kreis gruppiert, nach site/data/fountains.json.

Quelle ist die Geofabrik (keine Overpass-API: die oeffentlichen Server sind oft
ueberlastet und nicht fuer automatische Abrufe gedacht). Normalerweise werden nur die
taeglichen Aenderungen geladen und auf einen kleinen Zwischenstand angewendet. Der
Zwischenstand merkt sich je Bundesland die Nummer der letzten verarbeiteten Aenderung;
fehlgeschlagene Tage holt deshalb der naechste Lauf nach.

Ein Gesamtdownload (rund 630 MB) findet nur statt, wenn
  - es keinen Zwischenstand gibt oder VOLL=1 gesetzt ist,
  - der letzte Gesamtdownload aelter als MAX_AGE Tage ist,
  - Aenderungen fehlen, weil die Geofabrik sie nicht mehr anbietet (etwa vier Monate),
  - ein neuer Brunnen eine Flaeche ist, deren Eckpunkte im Zwischenstand fehlen.

Braucht die Programme "osmium" (Paket osmium-tool) und "curl".

Aufruf: fetch.py [Zieldatei]        Daten aktualisieren
        fetch.py --alter            Fehler, wenn die Daten aelter als MAX_LAG Tage sind
Umgebungsvariable STAND_DIR: Ordner fuer den Zwischenstand (Vorgabe: stand/)
"""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "fountains.json"
STAND = Path(os.environ.get("STAND_DIR") or ROOT / "stand")
EXTRACTS = ["rheinland-pfalz", "hessen"]
BASE = "https://download.geofabrik.de/europe/germany"
STATES = {"06": "Hessen", "07": "Rheinland-Pfalz"}
PLACES = {"city", "town", "village", "suburb", "quarter", "hamlet"}
MAX_AGE = 365   # Tage bis zum naechsten Gesamtdownload
MAX_LAG = 3     # so viele Tage duerfen die Daten zurueckliegen, bevor der Lauf rot wird
# Wartezeiten zwischen den Versuchen in Sekunden
WAIT_FULL, WAIT_SMALL = (120, 240, 360), (20, 60, 180)

# Kreisgrenzen kommen nur aus dem Gesamtdownload, damit eine kaputte Grenze in OSM nichts anrichtet
FOUNTAINS = "nwr/amenity=drinking_water"
POINTS = [FOUNTAINS, "n/place=" + ",".join(sorted(PLACES))]
BORDERS = ["r/admin_level=6"]

# Tags, die die Seite anzeigt oder abfragt; der Rest bleibt in OSM.
KEEP = {
    "name", "description", "operator", "access", "fee", "bottle", "wheelchair",
    "seasonal", "drinking_water", "drinking_water:legal", "drinking_water:seasonal",
    "fountain", "natural", "man_made", "disused", "opening_hours", "check_date",
    "survey:date", "image", "wikimedia_commons", "addr:street", "addr:city",
    "dog", "covered", "indoor", "level", "access:conditional", "note", "charge",
    "water_characteristic", "website", "wikipedia",
}


class NeedFull(Exception):
    """Die Aenderungen reichen nicht aus, ein Gesamtdownload ist noetig."""


class Offline(Exception):
    """Eine Datei war trotz mehrerer Versuche nicht ladbar."""


def warn(text):
    print(f"::warning::{text}", flush=True)


def osmium(*args):
    return subprocess.run(["osmium", *map(str, args)], check=True, stdout=subprocess.PIPE, text=True).stdout


def curl(url, dest, waits=WAIT_SMALL, limit=120):
    """Laedt eine Datei. False, wenn es sie auf dem Server nicht gibt; Offline nach mehreren Fehlern.

    curl probiert IPv6 und IPv4 parallel und meldet die echte Fehlerursache; jeder zweite
    Versuch laeuft nur ueber IPv4, falls IPv6 auf dem ausfuehrenden Rechner nicht geht."""
    part = dest.with_name(dest.name + ".part")
    for n in range(len(waits) + 1):
        ip = ["--ipv4"] if n % 2 else []
        r = subprocess.run(["curl", "--silent", "--show-error", "--location", *ip, "--connect-timeout", "30",
                            "--max-time", str(limit), "--output", str(part), "--write-out", "%{http_code}", url],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout == "200":
            part.rename(dest)
            return True
        if r.returncode == 0 and r.stdout == "404":
            return False
        print(f"{url}, Versuch {n + 1}{' (nur IPv4)' if ip else ''}: HTTP {r.stdout}, curl {r.returncode} "
              f"{r.stderr.strip()}", file=sys.stderr, flush=True)
        if n < len(waits):
            time.sleep(waits[n])
    raise Offline(url)


def age_days(stamp):
    """Alter eines Zeitpunkts wie 2026-12-21T21:22:51Z in Tagen."""
    then = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    return (dt.datetime.now(dt.timezone.utc) - then).total_seconds() / 86400


def read_state(path):
    """Nummer und Zeitpunkt aus einer state.txt der Geofabrik."""
    text = path.read_text(encoding="utf-8").replace("\\", "")
    seq = re.search(r"^sequenceNumber=(\d+)", text, re.M)
    ts = re.search(r"^timestamp=(\S+)", text, re.M)
    if not seq or not ts:
        raise Offline(f"{path.name} unlesbar")
    return int(seq[1]), ts[1]


def full(name, work, tmp):
    """Gesamtdownload eines Bundeslands; behaelt davon nur Brunnen, Orte und Kreisgrenzen."""
    pbf = tmp / f"{name}.osm.pbf"
    if not curl(f"{BASE}/{name}/{name}-latest.osm.pbf", pbf, WAIT_FULL, 1200):
        raise Offline(f"{name}: Auszug nicht gefunden")
    head = "header.option.osmosis_replication_"
    info = {"seq": int(osmium("fileinfo", "-g", head + "sequence_number", pbf)),
            "timestamp": osmium("fileinfo", "-g", head + "timestamp", pbf).strip(),
            "full": dt.date.today().isoformat()}
    osmium("tags-filter", pbf, *POINTS, "-o", work / f"{name}-punkte.osm.pbf", "--overwrite")
    osmium("tags-filter", pbf, *BORDERS, "-o", work / f"{name}-grenzen.osm.pbf", "--overwrite")
    print(f"{name}: Gesamtdownload, {pbf.stat().st_size / 1e6:.0f} MB, Stand {info['timestamp']}", flush=True)
    pbf.unlink()
    return info


def update(name, info, work, tmp):
    """Wendet alle Aenderungen seit dem letzten Lauf an.

    Bricht das Laden mittendrin ab, bleibt es beim letzten vollstaendigen Tag; der Rest folgt
    beim naechsten Lauf."""
    url = f"{BASE}/{name}/updates"
    if not curl(f"{url}/state.txt", tmp / "state.txt"):
        raise Offline(f"{name}: state.txt nicht gefunden")
    last, _ = read_state(tmp / "state.txt")
    points, days, start = work / f"{name}-punkte.osm.pbf", [], info["seq"]
    for n in range(start + 1, last + 1):
        part = f"{url}/{n // 1000000:03d}/{n // 1000 % 1000:03d}/{n % 1000:03d}"
        osc, txt = tmp / f"{name}-{n}.osc.gz", tmp / f"{name}-{n}.state.txt"
        try:
            if not (curl(f"{part}.state.txt", txt) and curl(f"{part}.osc.gz", osc)):
                if age_days(info["timestamp"]) > MAX_LAG:
                    raise NeedFull(f"{name}: Aenderung {n} gibt es nicht mehr")
                raise Offline("noch nicht auf dem Server")
            seq, ts = read_state(txt)
        except Offline as e:
            warn(f"{name}: Aenderung {n} nicht ladbar ({e}), der naechste Lauf holt sie nach")
            break
        if seq != n:
            raise NeedFull(f"{name}: Aenderung {n} traegt die Nummer {seq}")
        days.append(osc)
        info = {**info, "seq": n, "timestamp": ts}
    if days:
        osmium("apply-changes", points, *days, "-o", tmp / "neu.osm.pbf", "--overwrite")
        osmium("tags-filter", tmp / "neu.osm.pbf", *POINTS, "-o", points, "--overwrite")
    size = sum(d.stat().st_size for d in days)
    print(f"{name}: {info['seq'] - start} von {max(last - start, 0)} Tagesaenderungen, {size / 1e6:.1f} MB, "
          f"Stand {info['timestamp']}", flush=True)
    return info


def refresh(work, tmp):
    """Bringt den Zwischenstand in work auf den neuesten Stand."""
    try:
        state = json.loads((work / "stand.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    force, new, offline = os.environ.get("VOLL") == "1", {}, 0
    for name in EXTRACTS:
        info, reason, usable = state.get(name), "", True
        if not info or not all((work / f"{name}-{x}.osm.pbf").exists() for x in ("punkte", "grenzen")):
            info, reason, usable = None, "kein Zwischenstand", False
        else:
            age = (dt.date.today() - dt.date.fromisoformat(info["full"])).days
            if force or age >= MAX_AGE:
                reason = "angefordert" if force else f"letzter ist {age} Tage alt"
            try:
                info = update(name, info, work, tmp)
                if age >= 30 and incomplete(work / f"{name}-punkte.osm.pbf", tmp):
                    reason = reason or "Eckpunkte eines Brunnens fehlen"
            except NeedFull as e:
                reason, usable = str(e), False
            except Offline as e:
                warn(f"{name} nicht erreichbar: {e}")
                offline += 1
                reason = ""
        if reason:
            print(f"{name}: Gesamtdownload noetig ({reason})", flush=True)
            try:
                info = full(name, work, tmp)
            except Offline as e:
                if not usable:
                    raise
                warn(f"{name}: Gesamtdownload gescheitert ({e}), die Aenderungen sind trotzdem eingearbeitet")
        new[name] = info
    (work / "stand.json").write_text(json.dumps(new, indent=1), encoding="utf-8")
    if offline == len(EXTRACTS):
        raise Offline("kein Bundesland erreichbar")
    return min(i["timestamp"] for i in new.values())


def export(pbf, tmp):
    """Die Objekte einer Datei als GeoJSON."""
    seq = tmp / "export.geojsonseq"
    osmium("export", pbf, "-f", "geojsonseq", "-x", "print_record_separator=false", "-a", "type,id", "-o", seq, "--overwrite")
    with open(seq, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def incomplete(pbf, tmp):
    """Brunnen, die als Flaeche eingetragen sind, sich aber mangels Eckpunkten nicht zeichnen lassen."""
    opl = tmp / "wege.opl"
    osmium("tags-filter", "-R", pbf, "w/amenity=drinking_water", "-o", opl, "--overwrite")
    ways = {int(line.split(" ", 1)[0][1:]) for line in opl.read_text(encoding="utf-8").splitlines() if line.startswith("w")}
    return ways - {f["properties"]["@id"] for f in export(pbf, tmp) if f["properties"]["@type"] == "way"}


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


def load(work, tmp):
    kreise, shapes, raw, places = {}, {}, {}, {}
    for name in EXTRACTS:
        for ft in export(work / f"{name}-grenzen.osm.pbf", tmp) + export(work / f"{name}-punkte.osm.pbf", tmp):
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


def lag():
    """Fehler, wenn die veroeffentlichten Daten zu alt sind; GitHub benachrichtigt dann per E-Mail."""
    days = age_days(json.loads(OUT.read_text(encoding="utf-8"))["generated"])
    print(f"Daten sind {days:.1f} Tage alt")
    if days > MAX_LAG:
        raise SystemExit(f"Die Daten sind aelter als {MAX_LAG} Tage")


def main():
    # Alles entsteht in einem Arbeitsordner; der Zwischenstand wird erst ersetzt, wenn die Daten stimmen.
    with tempfile.TemporaryDirectory() as t:
        tmp, work = Path(t), Path(t) / "stand"
        if STAND.exists():
            shutil.copytree(STAND, work)
        else:
            work.mkdir()
        try:
            stamp = refresh(work, tmp)
        except Offline as e:
            raise SystemExit(f"Geofabrik nicht erreichbar: {e}")
        kreise, fountains, places = load(work, tmp)
        write(kreise, fountains, places, stamp)
        shutil.rmtree(STAND, ignore_errors=True)
        shutil.copytree(work, STAND)


def write(kreise, fountains, places, stamp):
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
        "generated": stamp,
        "regions": regions,
        "fountains": fountains,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(fountains)} Brunnen in {len(regions)} Kreisen -> {OUT}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--alter"]:
        lag()
    else:
        if len(sys.argv) > 1:
            OUT = Path(sys.argv[1])
        main()
