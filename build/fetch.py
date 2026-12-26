#!/usr/bin/env python3
"""Haelt die Trinkbrunnen in Deutschland aus OpenStreetMap aktuell
und schreibt sie, nach Bundesland und Kreis gruppiert, nach site/data/fountains.json.

Quelle ist die Geofabrik (keine Overpass-API: die oeffentlichen Server sind oft
ueberlastet und nicht fuer automatische Abrufe gedacht). Normalerweise werden nur die
taeglichen Aenderungen geladen und auf einen kleinen Zwischenstand angewendet. Der
Zwischenstand merkt sich je Auszug die Nummer der letzten verarbeiteten Aenderung;
fehlgeschlagene Tage holt deshalb der naechste Lauf nach.

Ein Gesamtdownload (rund 4,9 GB) findet nur statt, wenn
  - es keinen Zwischenstand gibt oder VOLL=1 gesetzt ist,
  - der letzte Gesamtdownload aelter als MAX_AGE Tage ist,
  - sich laut amtlicher Liste die Kreise geaendert haben (Fusion, neue Stadt), hoechstens alle REFORM_AGE Tage,
  - Aenderungen fehlen, weil die Geofabrik sie nicht mehr anbietet (etwa vier Monate),
  - ein neuer Brunnen eine Flaeche ist, deren Eckpunkte im Zwischenstand fehlen.
Waren die Daten danach unbrauchbar, folgt der naechste ohne VOLL=1 erst nach RETRY Tagen.

Braucht die Programme "osmium" (Paket osmium-tool) und "curl".

Aufruf: fetch.py [Zieldatei]        Daten aktualisieren
        fetch.py --alter            Fehler, wenn die Daten aelter als MAX_LAG Tage sind
Umgebungsvariable STAND_DIR: Ordner fuer den Zwischenstand (Vorgabe: stand/)
"""
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kreise as borders   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "data" / "fountains.json"
STAND = Path(os.environ.get("STAND_DIR") or ROOT / "stand")
# Von Hand bestaetigte Trinkwasserstellen, deren Angaben in OSM fehlen oder unvollstaendig sind.
EXTRA = Path(os.environ.get("EXTRA_FILE") or ROOT / "build" / "ergaenzungen.json")
# "germany" oder einzelne Bundeslaender (die Tests benutzen zwei davon)
EXTRACTS = os.environ.get("EXTRACTS", "germany").split()
BASE = "https://download.geofabrik.de/europe"
STATES = {"01": "Schleswig-Holstein", "02": "Hamburg", "03": "Niedersachsen", "04": "Bremen", "05": "Nordrhein-Westfalen",
          "06": "Hessen", "07": "Rheinland-Pfalz", "08": "Baden-Württemberg", "09": "Bayern", "10": "Saarland", "11": "Berlin",
          "12": "Brandenburg", "13": "Mecklenburg-Vorpommern", "14": "Sachsen", "15": "Sachsen-Anhalt", "16": "Thüringen"}
CITY_STATES = ("02", "11")   # Hamburg und Berlin haben keine Kreise, dort gilt die Landesgrenze
# Kreisfreie Staedte nach dem Kreisschluessel
CITIES = set("""
01001 01002 01003 01004 02000 03101 03102 03103 03401 03402 03403 03404 03405 04011 04012 05111 05112 05113 05114 05116
05117 05119 05120 05122 05124 05314 05315 05316 05512 05513 05515 05711 05911 05913 05914 05915 05916 06411 06412 06413
06414 06415 06611 07111 07211 07311 07312 07313 07314 07315 07316 07317 07318 07319 07320 08111 08121 08211 08212 08221
08222 08231 08311 08421 09161 09162 09163 09261 09262 09263 09361 09362 09363 09461 09462 09463 09464 09561 09562 09563
09564 09565 09661 09662 09663 09761 09762 09763 09764 11000 12051 12052 12053 12054 13003 13004 14511 14612 14713 15001
15002 15003 16051 16052 16053 16054 16055
""".split())
# Nach Groesse, so werden Orte in der Suche der Website sortiert
PLACE_RANK = ("city", "town", "village", "suburb", "quarter", "hamlet")
PLACES = set(PLACE_RANK)
PLACES_AGE = 30   # Tage bis zur naechsten Ortsliste; jede Nacht eine neue wuerde das Repository aufblaehen
MAX_AGE = 365   # Tage bis zum naechsten Gesamtdownload
REFORM_AGE = 30   # Tage bis zum naechsten Versuch, wenn OpenStreetMap eine Kreisreform noch nicht kennt
RETRY = 3       # Tage Pause nach einem Gesamtdownload, dessen Daten unbrauchbar waren
TRIED = STAND.with_name("versuch.txt")   # Tag des letzten Gesamtdownloads, auch wenn der Lauf danach scheitert
MAX_LAG = 3     # so viele Tage duerfen die Daten zurueckliegen, bevor der Lauf rot wird
# Wartezeiten zwischen den Versuchen in Sekunden
WAIT_FULL, WAIT_SMALL = (120, 240, 360), (20, 60, 180)

# Kreisgrenzen kommen nur aus dem Gesamtdownload, damit eine kaputte Grenze in OSM nichts anrichtet
POINTS = ["nwr/amenity=drinking_water", "nwr/drinking_water=yes", "nwr/drinking_water:legal=yes",
          "n/place=" + ",".join(sorted(PLACES))]
FILTER = 2   # erhoehen, wenn POINTS mehr Objekte erfasst: Die gibt es erst nach einem Gesamtdownload
BORDERS = ["r/admin_level=4,6"]
# Auch Friedhoefe aendern sich selten und kommen nur aus dem Gesamtdownload
AREAS = "--geometry-types=polygon"   # osmium export ohne die einzelnen Grenzstuecke
CEMETERIES = ["wr/landuse=cemetery", "wr/amenity=grave_yard"]

# Tags, die die Seite anzeigt oder abfragt; der Rest bleibt in OSM.
KEEP = {
    "name", "description", "operator", "access", "fee", "bottle", "wheelchair",
    "seasonal", "drinking_water", "drinking_water:legal", "drinking_water:seasonal",
    "fountain", "natural", "man_made", "disused", "opening_hours", "check_date",
    "survey:date", "image", "wikimedia_commons", "addr:street", "addr:city",
    "dog", "covered", "indoor", "level", "access:conditional", "note", "charge",
    "water_characteristic", "website", "wikipedia", "operational_status",
}

# Freitexte, die auf ungeeignetes Wasser hindeuten. Der Brunnen bekommt dann das Kennzeichen "x",
# das Website und Garmin-Skript auswerten. Richtig behoben ist es erst, wenn es in OSM als Tag steht.
DOUBT = re.compile(r"gie(ß|ss)wasser|kein\s+trinkwasser|nicht\s+trinkbar|not for drinking|not drinkable|keimbelast", re.I)
DOUBT_TAGS = ("name", "description", "description:de", "note", "note:de", "fixme", "inscription")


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
                            "--speed-limit", "10000", "--speed-time", "60",   # haengende Downloads abbrechen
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


def folder(name):
    return BASE + "/germany" + ("" if name == "germany" else "/" + name)


class Grid:
    """Flaechen nach Zellen von 0,1 Grad, damit nicht jede Flaeche geprueft werden muss."""
    def __init__(self):
        self.cells = {}

    def add(self, geom, value):
        x1, y1, x2, y2 = box = bbox(geom)
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        # Kanten nach Breitenstreifen von 0,01 Grad: Kreisgrenzen haben oft mehrere tausend Punkte
        rows = {}
        for poly in polys:
            for ring in poly:
                for (ax, ay, *_), (bx, by, *_) in zip(ring, ring[1:]):
                    if ay != by:
                        lo, hi = (ay, by) if ay < by else (by, ay)
                        for r in range(math.floor(lo * 100), math.floor(hi * 100) + 1):
                            rows.setdefault(r, []).append((ax, ay, bx, by))
        for i in range(math.floor(x1 * 10), math.floor(x2 * 10) + 1):
            for j in range(math.floor(y1 * 10), math.floor(y2 * 10) + 1):
                self.cells.setdefault((i, j), []).append((box, rows, value))

    def find(self, x, y):
        for (x1, y1, x2, y2), rows, value in self.cells.get((math.floor(x * 10), math.floor(y * 10)), ()):
            if x1 <= x <= x2 and y1 <= y <= y2:
                hit = False   # gerade/ungerade ueber alle Ringe, Loecher zaehlen mit
                for ax, ay, bx, by in rows.get(math.floor(y * 100), ()):
                    if (ay > y) != (by > y) and x < (bx - ax) * (y - ay) / (by - ay) + ax:
                        hit = not hit
                if hit:
                    return value
        return None


class Places:
    """Findet den naechsten Ort im selben Kreis. Den Kreis eines Orts bestimmt es erst, wenn er gebraucht wird."""
    def __init__(self, places, shapes):
        self.shapes, self.cells, self.k = shapes, {}, {}
        for p in places:
            self.cells.setdefault((math.floor(p[0] * 10), math.floor(p[1] * 10)), []).append(p)

    def nearest(self, lat, lon, k):
        a, b = math.floor(lat * 10), math.floor(lon * 10)
        for r in (1, 4):   # Zellen im Umkreis: mindestens 6 km, zur Not 25 km
            near = [(111.2 * ((p[0] - lat) ** 2 + ((p[1] - lon) * 0.64) ** 2) ** 0.5, p)
                    for i in range(-r, r + 1) for j in range(-r, r + 1) for p in self.cells.get((a + i, b + j), ())]
            for km, p in sorted(near):
                if self.district(p) == k:
                    return km, p[2]
        return None, None

    def district(self, p):
        if p not in self.k:
            self.k[p] = self.shapes.find(p[1], p[0])
        return self.k[p]

    def by_district(self):
        """Orte je Kreis, nach Groesse und Name. Gleicher Name im Umkreis von 2 km zaehlt einmal."""
        out = {}
        for p in sorted((p for ps in self.cells.values() for p in ps), key=lambda p: (p[3], p[2], p[0], p[1])):
            k = self.district(p)
            if k:
                same = out.setdefault(k, {}).setdefault(p[2], [])
                if all(111.2 * ((p[0] - q[0]) ** 2 + ((p[1] - q[1]) * 0.64) ** 2) ** 0.5 > 2 for q in same):
                    same.append(p)
        return {k: sorted((p for ps in names.values() for p in ps), key=lambda p: (p[3], p[2], p[0], p[1]))
                for k, names in sorted(out.items())}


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


def selftest(tmp):
    """Bricht ab, wenn osmium die Loeschungen der Geofabrik ignoriert (Fehler in 1.17 bis 1.19.0).

    Die Geofabrik nennt beim Loeschen die alte Versionsnummer; sonst blieben geloeschte Brunnen stehen."""
    old, change = tmp / "alt.opl", tmp / "neu.opl"
    old.write_text("n1 v1 dV t2020-01-01T00:00:00Z Tamenity=drinking_water x8 y50\n", encoding="utf-8")
    change.write_text("n1 v1 dD t2020-01-01T00:00:00Z\n", encoding="utf-8")
    if osmium("apply-changes", old, change, "-f", "opl").strip():
        raise SystemExit("Dieses osmium ignoriert Loeschungen. Bitte osmium-tool 1.16 oder ab 1.19.1 verwenden.")


def full(name, work, tmp):
    """Gesamtdownload eines Bundeslands; behaelt davon nur Brunnen, Orte, Kreisgrenzen und Friedhoefe."""
    pbf = tmp / f"{name}.osm.pbf"
    url = f"{BASE}/germany-latest.osm.pbf" if name == "germany" else f"{folder(name)}/{name}-latest.osm.pbf"
    if not curl(url, pbf, WAIT_FULL, 5400):
        raise Offline(f"{name}: Auszug nicht gefunden")
    TRIED.write_text(dt.date.today().isoformat(), encoding="utf-8")
    head = "header.option.osmosis_replication_"
    info = {"seq": int(osmium("fileinfo", "-g", head + "sequence_number", pbf)),
            "timestamp": osmium("fileinfo", "-g", head + "timestamp", pbf).strip(),
            "full": dt.date.today().isoformat(), "filter": FILTER}
    osmium("tags-filter", pbf, *POINTS, "-o", work / f"{name}-punkte.osm.pbf", "--overwrite")
    osmium("tags-filter", pbf, *CEMETERIES, "-o", work / f"{name}-friedhoefe.osm.pbf", "--overwrite")
    # Klafft eine Luecke (kaputte Grenze in OSM), bleiben die bisherigen Grenzen
    old, fresh = work / f"{name}-grenzen.osm.pbf", tmp / f"{name}-grenzen.osm.pbf"
    osmium("tags-filter", pbf, *BORDERS, "-o", fresh, "--overwrite")
    try:
        lost = uncovered(old, fresh, tmp)
    except subprocess.CalledProcessError:   # noch keine alten Grenzen oder unlesbar
        lost = set()
    if lost:
        warn(f"{name}: Kreisgrenze fehlt oder ist kaputt ({', '.join(sorted(lost))}), die bisherigen Grenzen bleiben")
    else:
        shutil.copyfile(fresh, old)
    print(f"{name}: Gesamtdownload, {pbf.stat().st_size / 1e6:.0f} MB, Stand {info['timestamp']}", flush=True)
    pbf.unlink()
    return info


def update(name, info, work, tmp):
    """Wendet alle Aenderungen seit dem letzten Lauf an.

    Bricht das Laden mittendrin ab, bleibt es beim letzten vollstaendigen Tag; der Rest folgt
    beim naechsten Lauf."""
    url = f"{folder(name)}/updates"
    if not curl(f"{url}/state.txt", tmp / "state.txt"):
        raise Offline(f"{name}: state.txt nicht gefunden")
    last, _ = read_state(tmp / "state.txt")
    if last < info["seq"] and age_days(info["timestamp"]) > MAX_LAG:
        raise NeedFull(f"{name}: Nummerierung beginnt neu ({last} statt {info['seq']})")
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


def failed(state):
    """Tag eines Gesamtdownloads der letzten RETRY Tage, aus dem kein Zwischenstand wurde, sonst None.
    Ohne diese Pause wuerde jeder Lauf alles laden, bis zum Beispiel eine kaputte Grenze in OSM repariert ist."""
    try:
        day = dt.date.fromisoformat(TRIED.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None
    if (dt.date.today() - day).days >= RETRY or any(i.get("full") == day.isoformat() for i in state.values()):
        return None
    return day


def refresh(work, tmp):
    """Bringt den Zwischenstand in work auf den neuesten Stand."""
    try:
        state = json.loads((work / "stand.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}
    force, new, offline = os.environ.get("VOLL") == "1", {}, 0
    if force:
        state = {}   # Aenderungen gar nicht erst anwenden, sie koennen selbst das Problem sein
    pause = None if force else failed(state)
    for name in EXTRACTS:
        info, reason, usable = state.get(name), "", True
        if not info or not all((work / f"{name}-{x}.osm.pbf").exists() for x in ("punkte", "grenzen")):
            info, reason, usable = None, "angefordert" if force else "kein Zwischenstand", False
        else:
            age = (dt.date.today() - dt.date.fromisoformat(info["full"])).days
            if age >= MAX_AGE:
                reason = f"letzter ist {age} Tage alt"
            elif not (work / f"{name}-friedhoefe.osm.pbf").exists():
                reason = "Friedhoefe fehlen"   # klappt es nicht, gibt es die Tagesaenderungen trotzdem
            elif info.get("filter") != FILTER:
                reason = "Auswahl erweitert"
            elif age >= REFORM_AGE and (keys := reform()):
                reason = f"Kreise haben sich geaendert: {', '.join(sorted(keys))}"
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
        if reason and pause:
            text = (f"{name}: Gesamtdownload noetig ({reason}), aber der vom {pause:%d.%m.%Y} brachte keine brauchbaren Daten. "
                    f"Naechster Versuch ab {pause + dt.timedelta(days=RETRY):%d.%m.%Y}, sofort mit der Eingabe \"voll\"")
            if not usable:
                raise SystemExit(text)
            warn(text)
        elif reason:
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
        raise Offline("kein Auszug erreichbar")
    return min(i["timestamp"] for i in new.values())


def export(pbf, tmp, *only):
    """Die Objekte einer Datei als GeoJSON, auf Wunsch nur Flaechen."""
    seq = tmp / "export.geojsonseq"
    osmium("export", pbf, "-f", "geojsonseq", "-x", "print_record_separator=false", "-a", "type,id", *only, "-o", seq, "--overwrite")
    with open(seq, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]   # ohne Treffer steht nur eine Leerzeile darin


def incomplete(pbf, tmp):
    """Brunnen, die als Flaeche eingetragen sind, sich aber mangels Eckpunkten nicht zeichnen lassen."""
    opl = tmp / "wege.opl"
    osmium("tags-filter", "-R", pbf, "w/amenity=drinking_water,fountain", "w/natural=spring", "w/man_made=water_tap,water_well",
           "-o", opl, "--overwrite")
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


def district(ft):
    """Schluessel des Kreises, wenn das Objekt eine geschlossene Kreisgrenze ist, sonst None."""
    p, rs = ft["properties"], ft["properties"].get("de:regionalschluessel", "")
    if ft["geometry"]["type"] in ("Polygon", "MultiPolygon") and p.get("boundary") == "administrative" and rs[:2] in STATES \
            and p.get("admin_level") == ("4" if rs[:2] in CITY_STATES else "6"):
        return (rs + "000")[:5]
    return None


def districts(pbf, tmp):
    return {district(ft) for ft in export(pbf, tmp, AREAS)} - {None}


def covered(geom, grid):
    """Anteil einer Flaeche, der in den Flaechen von grid liegt, an bis zu 400 Punkten geprueft."""
    own, (x1, y1, x2, y2) = Grid(), bbox(geom)
    own.add(geom, True)
    spots = [(x1 + (x2 - x1) * (i + .5) / 20, y1 + (y2 - y1) * (j + .5) / 20) for i in range(20) for j in range(20)]
    spots = [s for s in spots if own.find(*s)]
    return sum(bool(grid.find(*s)) for s in spots) / len(spots) if spots else 0


def uncovered(old, fresh, tmp):
    """Verschwundene Kreise, deren Flaeche jetzt niemandem gehoert: Dort ist die Grenze kaputt.
    Nach einer Fusion oder mit neuem Schluessel liegt die Flaeche dagegen in einem anderen Kreis."""
    before = {district(ft): ft["geometry"] for ft in export(old, tmp, AREAS)}
    grid, now = Grid(), set()
    for ft in export(fresh, tmp, AREAS):
        if k := district(ft):
            grid.add(ft["geometry"], k)
            now.add(k)
    holes = set()
    for k in set(before) - now - {None}:
        if covered(before[k], grid) < 0.97:
            holes.add(k)
    return holes


def reform():
    """Schluessel, bei denen sich amtliche Liste (kreiszahlen.py) und Karte unterscheiden."""
    try:
        z = json.loads(OUT.with_name("kreiszahlen.json").read_text(encoding="utf-8"))
        have = {r["id"] for r in json.loads(OUT.read_text(encoding="utf-8"))["regions"]}
    except (OSError, ValueError):
        return set()
    gone = set(z.get("entfallen", []))
    return (set(z["kreise"]) - gone - have) | (gone & have)


def kind(p):
    """Art einer Trinkwasserstelle, die nicht als amenity=drinking_water eingetragen ist, sonst None.

    Nicht dabei: Campingplaetze, Toiletten, Wasserwerke sowie alles, was nicht oeffentlich oder ausser Betrieb ist."""
    if "yes" not in (p.get("drinking_water"), p.get("drinking_water:legal")) \
            or p.get("access") in ("private", "no", "customers", "permit") \
            or p.get("tourism") in ("camp_site", "caravan_site", "camp_pitch") \
            or p.get("man_made") in ("reservoir_covered", "water_works", "water_tower", "storage_tank", "pumping_station", "water_tank") \
            or "yes" in (p.get("disused"), p.get("abandoned")) \
            or p.get("operational_status") in ("broken", "closed", "out_of_order", "non-operational"):
        return None
    if p.get("natural") in ("spring", "hot_spring"):
        return "quelle"
    if p.get("man_made") in ("water_tap", "water_well"):
        return {"water_tap": "hahn", "water_well": "schacht"}[p["man_made"]]
    if p.get("amenity") == "fountain" or p.get("man_made") == "drinking_fountain":
        return "brunnen"
    return None


def metres(a, b):
    return 111200 * ((a[1] - b[1]) ** 2 + ((a[0] - b[0]) * 0.64) ** 2) ** 0.5


def merge(raw, more):
    """Nimmt weitere Trinkwasserstellen auf, die nicht schon als Trinkbrunnen oder doppelt eingetragen sind."""
    def cell(v):   # rund 220 x 140 m, die Nachbarzellen reichen also fuer 30 m
        return math.floor(v[0] * 500), math.floor(v[1] * 500)

    near, new = {}, {}
    for v in raw.values():
        near.setdefault(cell(v), []).append((v, 30))
    for key, v in sorted(more.items(), key=lambda i: (-len(i[1][2]), i[0])):
        a, b = cell(v)
        if all(metres(v, o) > d for i in (-1, 0, 1) for j in (-1, 0, 1) for o, d in near.get((a + i, b + j), ())):
            new[key] = v
            near.setdefault((a, b), []).append((v, 20))
    return {**raw, **new}


def load(work, tmp):
    kreise, shapes, raw, more, places, cemeteries = {}, Grid(), {}, {}, {}, Grid()
    for name in EXTRACTS:
        for ft in export(work / f"{name}-grenzen.osm.pbf", tmp, AREAS) + export(work / f"{name}-punkte.osm.pbf", tmp):
            p, g = ft["properties"], ft["geometry"]
            k = district(ft)
            if k:
                if k not in kreise:
                    shapes.add(g, k)
                kreise[k] = {"id": k, "name": p.get("name", k), "state": STATES[k[:2]]}
            if p.get("amenity") == "drinking_water":
                x1, y1, x2, y2 = bbox(g)
                raw[f"{p['@type'][0]}{p['@id']}"] = ((x1 + x2) / 2, (y1 + y2) / 2, p)
            elif kind(p):
                x1, y1, x2, y2 = bbox(g)
                more[f"{p['@type'][0]}{p['@id']}"] = ((x1 + x2) / 2, (y1 + y2) / 2, p)
            if g["type"] == "Point" and p.get("place") in PLACES and p.get("name"):
                places[p["@id"]] = (g["coordinates"][1], g["coordinates"][0], p["name"],
                                    PLACE_RANK.index(p["place"]))

        if not (work / f"{name}-friedhoefe.osm.pbf").exists():
            continue
        for ft in export(work / f"{name}-friedhoefe.osm.pbf", tmp, AREAS):
            if ft["geometry"]["type"] in ("Polygon", "MultiPolygon"):
                cemeteries.add(ft["geometry"], True)

    # Von Hand bestaetigt: OSM hat Vorrang, die Ergaenzung fuellt nur Luecken
    extra = {e["id"]: e for e in json.loads(EXTRA.read_text(encoding="utf-8"))} if EXTRA.exists() else {}
    in_osm = set(raw) | set(more)
    for key, e in extra.items():
        x, y, p = raw.get(key) or more.pop(key, None) or (e["lon"], e["lat"], {})
        raw[key] = (x, y, {**e["tags"], **p})
    raw = merge(raw, more)

    fountains = []
    for key, (x, y, p) in raw.items():
        k = shapes.find(x, y)
        if k:
            f = {"id": key, "lat": round(y, 6), "lon": round(x, 6), "k": k,
                 "t": {t: v for t, v in p.items() if t in KEEP}}
            if any(DOUBT.search(p.get(t, "")) for t in DOUBT_TAGS):
                f["x"] = 1
            if cemeteries.find(x, y):
                f["c"] = 1   # liegt auf einem Friedhof; oft nur ein Hahn fuer Giesskannen
            if key in extra:
                f["v"] = extra[key]["vor_ort"]   # von Hand ergaenzt, Datum der Bestaetigung
            if p.get("amenity") != "drinking_water":
                f["e"] = kind(p)
            # MapComplete zeigt nur amenity=drinking_water und drinking_water=yes
            if key in extra and key not in in_osm or f.get("e") and p.get("drinking_water") != "yes":
                f["m"] = 0
            fountains.append(f)
    return kreise, fountains, Places(places.values(), shapes)


def check(kreise, fountains, grid):
    """Bricht ab, statt auffaellig unvollstaendige Daten zu veroeffentlichen."""
    if not OUT.exists():
        return
    old = json.loads(OUT.read_text(encoding="utf-8"))
    # Ein Kreis darf wegfallen (Fusion), wenn seine Brunnen jetzt in einem anderen liegen
    have, gone = {f["id"] for f in fountains}, {}
    for f in old["fountains"]:
        if f["k"] not in kreise:
            gone.setdefault(f["k"], []).append(f["id"] in have)
    holes = [k for k, there in gone.items() if there.count(False) > max(1, 0.1 * len(there))]
    # Kreise mit keinem oder einem Brunnen faellt das nicht auf, dort zaehlt der bisherige (vereinfachte) Umriss
    try:
        shapes = json.loads(OUT.with_name("kreise.json").read_text(encoding="utf-8"))["shapes"]
    except (OSError, ValueError):
        shapes = {}
    holes += [k for k, rings in shapes.items() if k not in kreise and k not in holes and covered(borders.geometry(rings), grid) < 0.9]
    if holes or len(kreise) < 0.5 * len(old["regions"]) or len(fountains) < 0.9 * len(old["fountains"]):
        raise SystemExit(f"Daten wirken unvollstaendig: {len(fountains)} Brunnen in {len(kreise)} Kreisen, "
                         f"bisher {len(old['fountains'])} in {len(old['regions'])}" + (f", Luecke bei {', '.join(sorted(holes))}" if holes else ""))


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
        selftest(tmp)
        try:
            stamp = refresh(work, tmp)
        except Offline as e:
            raise SystemExit(f"Geofabrik nicht erreichbar: {e}")
        kreise, fountains, places = load(work, tmp)
        changed = OUT.exists() and {r["id"] for r in json.loads(OUT.read_text(encoding="utf-8"))["regions"]} != set(kreise)
        write(kreise, fountains, places, stamp)
        write_places(places, stamp, changed)
        shapes(work, tmp)
        shutil.rmtree(STAND, ignore_errors=True)
        shutil.copytree(work, STAND)


def shapes(work, tmp):
    """Umrisse der Kreise fuer die Uebersichtskarte, nur wenn sich die Grenzen geaendert haben."""
    dest, digest = OUT.with_name("kreise.json"), hashlib.sha256()
    files = [work / f"{name}-grenzen.osm.pbf" for name in EXTRACTS]
    for f in files:
        digest.update(f.read_bytes())
    if dest.exists() and json.loads(dest.read_text(encoding="utf-8"))["source"] == digest.hexdigest():
        return
    geoms = {district(ft): ft["geometry"] for f in files for ft in export(f, tmp, AREAS)}
    geoms.pop(None, None)
    borders.write(dest, digest.hexdigest(), geoms)
    print(f"Umrisse von {len(geoms)} Kreisen -> {dest}")


def write_places(places, stamp, now=False):
    """Ortsliste fuer die Suche: je Kreis die Namen, mit | getrennt, dazu Breite, Laenge (Tausendstelgrad) und Groesse."""
    dest = OUT.with_name("orte.json")
    if not now and dest.exists() and age_days(json.loads(dest.read_text(encoding="utf-8"))["generated"]) < PLACES_AGE:
        return
    out = {k: ["|".join(p[2].replace("|", "/") for p in ps),
               [round(p[0] * 1000) for p in ps], [round(p[1] * 1000) for p in ps], "".join(str(p[3]) for p in ps)]
           for k, ps in places.by_district().items()}
    dest.write_text(json.dumps({
        "attribution": "© OpenStreetMap-Mitwirkende, https://www.openstreetmap.org/copyright",
        "license": "ODbL 1.0, https://opendatacommons.org/licenses/odbl/1-0/",
        "generated": stamp, "places": out}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{sum(len(v[3]) for v in out.values())} Orte -> {dest}")


def write(kreise, fountains, places, stamp):
    check(kreise, fountains, places.shapes)
    for f in fountains:
        km, best = places.nearest(f["lat"], f["lon"], f["k"])
        # Kreisfreie Stadt: weit draussen lieber der Stadtname, z. B. Flughafen Frankfurt
        if f["k"] in CITIES and (not best or km > 3):
            f["o"] = kreise[f["k"]]["name"]
        elif best:
            f["o"] = best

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
