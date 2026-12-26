#!/usr/bin/env python3
"""Tests fuer fetch.py ohne Netz: python3 build/test_fetch.py (braucht osmium, sonst nur die Standardbibliothek).

Ein kleines Skript ersetzt curl und liefert Dateien aus einem Ordner. Jedes Bundesland besteht aus einem
quadratischen Kreis mit 20 Brunnen; n500 liegt an der Landesgrenze und steht in beiden Auszuegen."""
import datetime as dt
import gzip
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FETCH = Path(__file__).resolve().parent / "fetch.py"
LAENDER = {"rheinland-pfalz": (1000, 7, "07999"), "hessen": (2000, 8, "06999")}
CURL = """#!/bin/sh
for url; do :; done
while [ "$1" != --output ]; do shift; done
echo "$url" >> "$GEO/log"
pfad="$GEO/${url#*/europe/germany/}"
land="${url#*/europe/germany/}"; [ -e "$GEO/${land%%/*}/offline" ] && exit 6
if [ -f "$pfad" ]; then cp "$pfad" "$2"; printf 200; else printf 404; fi
"""
START = "import runpy, sys, time; time.sleep = lambda s: 0; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')"
OLD = "2020-01-01T00:00:00Z"
DW = "amenity=drinking_water"


def ago(days):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def node(i, x, y, tags=DW, v=1, ts=OLD):
    return f"n{i} v{v} dV t{ts} T{tags} x{x:.4f} y{y:.4f}"


def order(line):
    return "nwr".index(line[0]), int(line.split()[0][1:])


def world(name, broken=False, extra=()):
    """Auszug eines Bundeslands als OPL-Zeilen."""
    b, x, key = LAENDER[name]
    lines = [node(500, 7.9999, 50.5)]
    lines += [node(b + i, x + dx, 50 + dy, "name=Grenzstein") for i, (dx, dy) in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)])]
    lines += [node(b + 10 + i, x + .05 + i * .04, 50.2) for i in range(20)]
    lines += [node(b + 50 + i, x + .5 + dx, 50.5 + dy, "") for i, (dx, dy) in enumerate([(0, 0), (.001, 0), (.001, .001)])]
    # Friedhof um den ersten Brunnen (n1010 / n2010)
    lines += [node(b + 60 + i, x + .05 + dx, 50.2 + dy, "") for i, (dx, dy) in enumerate([(-.01, -.01), (.01, -.01), (.01, .01), (-.01, .01)])]
    ring = f"n{b},n{b + 1},n{b + 2},n{b + 3}" + ("" if broken else f",n{b}")
    tri = f"n{b + 50},n{b + 51},n{b + 52},n{b + 50}"
    lines += [f"w{b} v1 dV t{OLD} T N{ring}", f"w{b + 1} v1 dV t{OLD} T{DW} N{tri}", f"w{b + 2} v1 dV t{OLD} T N{tri}",
              f"w{b + 3} v1 dV t{OLD} Tlanduse=cemetery Nn{b + 60},n{b + 61},n{b + 62},n{b + 63},n{b + 60}"]
    lines += [f"r{b} v1 dV t{OLD} Ttype=boundary,boundary=administrative,admin_level=6,name={name},"
              f"de:regionalschluessel={key} Mw{b}@outer",
              f"r{b + 1} v1 dV t{OLD} Ttype=multipolygon,{DW} Mw{b + 2}@outer"]
    lines += extra
    return sorted(lines, key=order)


class Fetch(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.dir = Path(t.name)
        self.geo, self.stand, self.out = self.dir / "geo", self.dir / "stand", self.dir / "out.json"
        (self.dir / "bin").mkdir()
        (self.dir / "bin/curl").write_text(CURL)
        (self.dir / "bin/curl").chmod(0o755)
        for name in LAENDER:
            self.extract(name, 100, ago(2))
        self.run_fetch()
        self.assertEqual(len(self.ids()), 45)   # 2 x (20 Knoten + 1 Weg + 1 Relation) + n500

    def extract(self, name, seq, ts, lines=None, **kw):
        d = self.geo / name
        (d / "updates").mkdir(parents=True, exist_ok=True)
        (self.dir / "x.opl").write_text("\n".join(sorted(lines, key=order) if lines else world(name, **kw)) + "\n")
        head = "--output-header=osmosis_replication_"
        subprocess.run(["osmium", "cat", self.dir / "x.opl", f"{head}sequence_number={seq}", f"{head}timestamp={ts}",
                        "-o", d / f"{name}-latest.osm.pbf", "--overwrite"], check=True)
        self.state(d / "updates/state.txt", seq, ts)

    def state(self, path, seq, ts):
        path.write_text(f"timestamp={ts}\nsequenceNumber={seq}\n".replace(":", "\\:"))

    def day(self, name, seq, xml, ts=None):
        """Tagesaenderung wie bei der Geofabrik."""
        d = self.geo / name / "updates/000/000"
        d.mkdir(parents=True, exist_ok=True)
        with gzip.open(d / f"{seq}.osc.gz", "wt") as f:
            f.write(f"<osmChange version='0.6'>{xml}</osmChange>")
        for path in (d / f"{seq}.state.txt", self.geo / name / "updates/state.txt"):
            self.state(path, seq, ts or ago(1))

    def run_fetch(self, ok=True, **env):
        (self.geo / "log").write_text("")
        r = subprocess.run([sys.executable, "-c", START, FETCH, self.out], capture_output=True, text=True,
                           env={**os.environ, "PATH": f"{self.dir / 'bin'}:{os.environ['PATH']}",
                                "GEO": str(self.geo), "STAND_DIR": str(self.stand), "VOLL": "", "EXTRACTS": "rheinland-pfalz hessen",
                                "EXTRA_FILE": str(self.dir / "extra.json"), **env})
        self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def ids(self):
        return {f["id"] for f in json.loads(self.out.read_text())["fountains"]}

    def downloads(self):
        return (self.geo / "log").read_text().count("latest.osm.pbf")

    def full_date(self, date):
        s = json.loads((self.stand / "stand.json").read_text())
        for i in s.values():
            i["full"] = date
        (self.stand / "stand.json").write_text(json.dumps(s))
        self.tried(date)

    def tried(self, date):
        (self.dir / "versuch.txt").write_text(date)

    @staticmethod
    def xml(action, i, v=1, ts=OLD, kind="node", body=""):
        pos = ' lat="50.2" lon="7.05"' if kind == "node" else ""
        return (f'<{action}><{kind} id="{i}" version="{v}" timestamp="{ts}"{pos}>{body}'
                f'<tag k="amenity" v="drinking_water"/></{kind}></{action}>')

    def test_nothing_new(self):
        before = self.out.read_bytes()
        self.run_fetch()
        self.assertEqual(self.out.read_bytes(), before)
        self.assertEqual(self.downloads(), 0)

    def test_place_list(self):
        # Orte je Kreis nach Groesse; Doppelte in der Naehe einmal, ausserhalb der Kreise keine; neu erst nach 30 Tagen
        orte = [node(9001, 8.30, 50.30, "place=village,name=Erbach"), node(9002, 8.31, 50.30, "place=hamlet,name=Erbach"),
                node(9003, 8.70, 50.70, "place=suburb,name=Erbach"), node(9004, 8.50, 50.50, "place=town,name=Zell"),
                node(9005, 9.50, 50.50, "place=town,name=Fremd"), node(9006, 8.40, 50.40, "place=locality,name=Feld")]
        dest = self.out.with_name("orte.json")
        self.assertEqual(json.loads(dest.read_text())["places"], {})
        self.extract("hessen", 100, ago(2), extra=orte)
        self.run_fetch(VOLL="1")
        self.assertEqual(json.loads(dest.read_text())["places"], {})
        d = json.loads(dest.read_text())
        dest.write_text(json.dumps({**d, "generated": ago(31)}))
        self.run_fetch()
        self.assertEqual(json.loads(dest.read_text())["places"],
                         {"06999": ["Zell|Erbach|Erbach", [50500, 50300, 50700], [8500, 8300, 8700], "123"]})

    def test_cemetery(self):
        self.day("hessen", 101, self.xml("create", 2900).replace('lon="7.05"', 'lon="8.055"') + self.xml("create", 2901).replace('lon="7.05"', 'lon="8.07"'))
        self.run_fetch()
        marked = {f["id"] for f in json.loads(self.out.read_text())["fountains"] if f.get("c")}
        self.assertEqual(marked, {"n1010", "n2010", "n2900"})

    def test_state_without_cemeteries_loads_everything_once(self):
        for f in self.stand.glob("*-friedhoefe.osm.pbf"):
            f.unlink()
        self.run_fetch()
        self.assertEqual(self.downloads(), 2)
        self.run_fetch()
        self.assertEqual(self.downloads(), 0)

    def test_confirmed_additions(self):
        tags = {"amenity": "drinking_water", "name": "Von Hand"}
        (self.dir / "extra.json").write_text(json.dumps([
            {"id": "n9000", "lat": 50.3, "lon": 7.3, "vor_ort": "2026-12-22", "tags": tags},
            {"id": "n1010", "lat": 50.3, "lon": 7.3, "vor_ort": "2026-12-22", "tags": tags}]))   # steht schon in OSM
        self.day("rheinland-pfalz", 101, self.xml("modify", 1010, 2, ago(1), body='<tag k="fee" v="no"/>'))
        self.run_fetch()
        f = {f["id"]: f for f in json.loads(self.out.read_text())["fountains"]}
        self.assertEqual(len(f), 46)
        self.assertEqual((f["n9000"]["v"], f["n9000"]["t"]["name"], f["n9000"]["k"]), ("2026-12-22", "Von Hand", "07999"))
        self.assertEqual(f["n9000"]["m"], 0)   # MapComplete kennt ihn nicht
        self.assertEqual((f["n1010"]["lat"], f["n1010"]["t"]), (50.2, {"name": "Von Hand", "fee": "no"}))   # OSM hat Vorrang
        self.assertNotIn("m", f["n1010"])

    def test_other_drinking_water(self):
        yes, more = "drinking_water=yes", {
            3000: ("quelle", "natural=spring", .30), 3001: ("hahn", "man_made=water_tap", .32),
            3002: ("schacht", "man_made=water_well", .34), 3003: ("brunnen", "amenity=fountain", .36),
            3004: (None, "amenity=toilets", .38), 3005: (None, "tourism=camp_site", .40),
            3006: (None, "man_made=water_tap,access=private", .42), 3007: (None, "man_made=reservoir_covered", .44),
            3008: (None, "amenity=fountain", .3601)}   # 7 m neben 3003
        extra = [node(i, 7 + dx, 50.6, f"{yes},{t}") for i, (_, t, dx) in more.items()]
        extra += [node(3009, 7.0502, 50.2, f"{yes},man_made=water_tap"),     # 14 m neben dem Trinkbrunnen n1010
                  node(3010, 7.5, 50.7, "amenity=fountain"),                 # Zierbrunnen
                  node(3011, 7.5, 50.8, "natural=spring,drinking_water:legal=yes")]
        s = json.loads((self.stand / "stand.json").read_text())
        for i in s.values():
            i["filter"] = 1   # Zwischenstand mit der frueheren, engeren Auswahl
        (self.stand / "stand.json").write_text(json.dumps(s))
        self.extract("rheinland-pfalz", 100, ago(2), extra=extra)
        self.assertIn("Auswahl erweitert", self.run_fetch())
        f = {f["id"]: f for f in json.loads(self.out.read_text())["fountains"]}
        self.assertEqual({i: x["e"] for i, x in f.items() if "e" in x},
                         {**{f"n{i}": e for i, (e, _, _) in more.items() if e}, "n3011": "quelle"})
        self.assertEqual((f["n3011"].get("m"), f["n3000"].get("m")), (0, None))
        self.run_fetch()
        self.assertEqual(self.downloads(), 0)

    def test_missing_cemeteries_do_not_block_daily_changes(self):
        for name in LAENDER:
            (self.stand / f"{name}-friedhoefe.osm.pbf").unlink()
            (self.geo / name / f"{name}-latest.osm.pbf").unlink()   # Gesamtdownload klappt nicht
        self.day("hessen", 101, self.xml("create", 2900))
        self.assertIn("Friedhoefe fehlen", self.run_fetch())
        self.assertIn("n2900", self.ids())

    def test_deleted_node_way_relation(self):
        self.day("rheinland-pfalz", 101, self.xml("delete", 1010) + self.xml("delete", 1001, kind="way")
                 + self.xml("delete", 1001, kind="relation"))
        before = self.ids()
        self.run_fetch()
        self.assertEqual(before - self.ids(), {"n1010", "w1001", "r1001"})

    def test_delete_and_create_over_several_days(self):
        x, new = self.xml, ago(1)
        self.day("rheinland-pfalz", 101, x("delete", 1010) + x("delete", 1011) + x("create", 1900, ts=new) + x("delete", 1012))
        self.day("rheinland-pfalz", 102, x("create", 1010) + x("create", 1011, 3, new) + x("delete", 1900, ts=new))
        before = self.ids()
        self.run_fetch()
        self.assertEqual(before - self.ids(), {"n1012"})
        self.assertEqual(self.ids() - before, set())

    def test_border_fountain(self):
        self.day("rheinland-pfalz", 101, self.xml("delete", 500))
        self.run_fetch()
        self.assertIn("n500", self.ids())       # Hessen kennt ihn noch
        self.day("hessen", 101, self.xml("delete", 500))
        self.run_fetch()
        self.assertNotIn("n500", self.ids())

    def test_broken_border_keeps_the_old_one(self):
        self.full_date("2020-01-01")
        self.extract("hessen", 101, ago(1), broken=True, extra=[node(2900, 8.5, 50.7)])
        self.day("hessen", 101, "")
        self.assertIn("06999", self.run_fetch())
        self.assertIn("n2900", self.ids())
        self.assertEqual(self.downloads(), 2)
        self.run_fetch()
        self.assertEqual(self.downloads(), 0)

    def test_merged_districts(self):
        numbers, one = self.out.with_name("kreiszahlen.json"), {"EXTRACTS": "rheinland-pfalz"}

        def regions():
            return {r["id"] for r in json.loads(self.out.read_text())["regions"]}

        def month_later():
            self.full_date((dt.date.today() - dt.timedelta(days=31)).isoformat())
        # Beide Kreise in einem Auszug, wie bei "germany"
        before = world("rheinland-pfalz") + [x for x in world("hessen") if not x.startswith("n500 ")]
        self.extract("rheinland-pfalz", 101, ago(1), lines=before)
        self.run_fetch(VOLL="1", **one)
        self.assertEqual((regions(), len(self.ids())), ({"07999", "06999"}, 45))
        # Fusion: Der erste Kreis reicht bis zum Ostrand des zweiten und bekommt einen neuen Schluessel
        east = {"n1001": "x9.0000", "n1002": "x9.0000"}
        merged = [" ".join([*x.split()[:-2], east[x.split()[0]], x.split()[-1]]) if x.split()[0] in east else x
                  for x in before if not x.startswith("r2000 ")]
        merged = [x.replace("07999", "07998") for x in merged]
        numbers.write_text(json.dumps({"kreise": {k: [1, 1] for k in ("06999", "07998", "07999")}, "entfallen": ["06999", "07999"]}))
        self.run_fetch(**one)
        self.assertEqual(self.downloads(), 0)          # der letzte Gesamtdownload ist noch frisch
        # Kennt OpenStreetMap die Fusion noch nicht oder ist die neue Grenze kaputt, bleibt alles beim Alten
        month_later()
        self.assertIn("Kreise haben sich geaendert", self.run_fetch(**one))
        self.assertEqual((self.downloads(), regions()), (1, {"07999", "06999"}))
        month_later()
        self.extract("rheinland-pfalz", 101, ago(1), lines=[x for x in merged if not x.startswith("r1000 ")])
        self.assertIn("Kreisgrenze fehlt oder ist kaputt", self.run_fetch(**one))
        self.assertEqual((regions(), len(self.ids())), ({"07999", "06999"}, 45))
        month_later()
        self.extract("rheinland-pfalz", 101, ago(1), lines=merged)
        self.run_fetch(**one)
        self.assertEqual((regions(), len(self.ids())), ({"07998"}, 45))
        self.assertEqual({f["k"] for f in json.loads(self.out.read_text())["fountains"]}, {"07998"})
        self.assertEqual(len(json.loads(self.out.with_name("kreise.json").read_text())["shapes"]), 1)
        month_later()
        self.run_fetch(**one)
        self.assertEqual(self.downloads(), 0)          # Liste und Karte passen wieder zusammen

    def test_empty_district_with_a_broken_border(self):
        # Ohne Zwischenstand gibt es keine alten Grenzen, und ohne Brunnen faellt der Kreis nicht auf: Der Umriss verraet ihn
        d = json.loads(self.out.read_text())
        self.out.write_text(json.dumps({**d, "fountains": [f for f in d["fountains"] if f["k"] != "06999"]}))
        shutil.rmtree(self.stand)
        self.tried("2020-01-01")
        self.extract("hessen", 101, ago(1), broken=True)
        self.assertIn("Luecke bei 06999", self.run_fetch(ok=False))
        self.assertEqual(self.downloads(), 2)
        # Der naechste Lauf laedt nicht gleich wieder alles, erst nach der Pause oder auf Wunsch
        self.extract("hessen", 101, ago(1))
        self.assertIn("brachte keine brauchbaren Daten", self.run_fetch(ok=False))
        self.assertEqual(self.downloads(), 0)
        self.tried((dt.date.today() - dt.timedelta(days=3)).isoformat())
        self.run_fetch()
        self.assertEqual(self.downloads(), 2)

    def test_daily_changes_continue_after_a_failed_full_download(self):
        self.full_date("2020-01-01")
        self.extract("hessen", 101, ago(1), lines=[x for x in world("hessen") if not x.startswith("n20")
                                                   or int(x.split()[0][1:]) not in range(2010, 2030)])
        self.day("hessen", 101, self.xml("create", 2900))
        self.assertIn("unvollstaendig", self.run_fetch(ok=False))
        self.assertEqual(self.downloads(), 2)
        self.assertIn("brachte keine brauchbaren Daten", self.run_fetch())
        self.assertEqual((self.downloads(), len(self.ids())), (0, 46))
        self.run_fetch(VOLL="1", ok=False)
        self.assertEqual(self.downloads(), 2)

    def test_sequence_restart(self):
        s = json.loads((self.stand / "stand.json").read_text())
        s["hessen"].update(seq=5000, timestamp=ago(5))
        (self.stand / "stand.json").write_text(json.dumps(s))
        self.run_fetch()
        self.assertEqual(self.downloads(), 1)
        self.assertEqual(json.loads((self.stand / "stand.json").read_text())["hessen"]["seq"], 100)

    def test_manual_full_download_repairs_damaged_state(self):
        for f in self.stand.glob("*.pbf"):
            f.write_bytes(f.read_bytes()[:100])
        self.day("hessen", 101, self.xml("delete", 2010))
        self.extract("hessen", 101, ago(1))
        self.run_fetch(VOLL="1")
        self.assertEqual((self.downloads(), len(self.ids())), (2, 45))

    def test_offline(self):
        (self.geo / "hessen/offline").touch()
        self.day("rheinland-pfalz", 101, self.xml("create", 1900))
        self.run_fetch()
        self.assertIn("n1900", self.ids())
        (self.geo / "rheinland-pfalz/offline").touch()
        self.run_fetch(ok=False)

    def test_implausible_data_is_not_published(self):
        before = self.out.read_bytes(), (self.stand / "stand.json").read_bytes()
        self.day("hessen", 101, "".join(self.xml("modify", 2010 + i, 2, ago(1)).replace("drinking_water", "bench") for i in range(9)))
        self.assertIn("unvollstaendig", self.run_fetch(ok=False))
        self.assertEqual((self.out.read_bytes(), (self.stand / "stand.json").read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
