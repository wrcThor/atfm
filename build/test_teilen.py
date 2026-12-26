#!/usr/bin/env python3
"""Prueft teilen.py und kreise.py gegen die echten Daten: python3 build/test_teilen.py (braucht node)."""
import json
import re
import subprocess
import unittest
from pathlib import Path

import kreise
import kreiszahlen
import regeln
import teilen

SITE = Path(__file__).resolve().parent.parent / "site"


class Teilen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        teilen.main()
        cls.all = json.loads((SITE / "data/fountains.json").read_text(encoding="utf-8"))
        cls.index = json.loads((SITE / "data/index.json").read_text(encoding="utf-8"))

    def test_nothing_lost(self):
        parts = [f for p in sorted((SITE / "data").glob("land-*.json")) for f in json.loads(p.read_text(encoding="utf-8"))["fountains"]]
        self.assertEqual(sorted(f["id"] for f in parts), sorted(f["id"] for f in self.all["fountains"]))
        self.assertEqual(sum(r["n"] for r in self.index["regions"]), len(parts))

    def test_same_rules_as_the_website(self):
        js = (SITE / "app.js").read_text(encoding="utf-8")
        head = js[js.index("const GAPS"):js.index("const art")]
        code = head + """;const d=JSON.parse(require('fs').readFileSync(0));const o={};
          for(const f of d.fountains)o[f.k]=(o[f.k]||0)+known(f);console.log(JSON.stringify(o))"""
        out = json.loads(subprocess.run(["node", "-e", code], input=json.dumps(self.all), capture_output=True, text=True, check=True).stdout)
        self.assertEqual({r["id"]: r["k"] for r in self.index["regions"] if r["n"]}, out)

    def test_opening_hours(self):
        off = ["Mar-Oct", "Apr-Sep Mo-Su,PH 00:00-24:00", "24/7; Dec-Feb off", '24/7; off "winter"', "24/7; winter off", "open; Nov-Apr: off",
               "May-Sep 00:00-24:00; Oct-Apr off", "May - Sep", "May 01-Oct 31 00:00-24:00 open; Nov 01-Apr 30 00:00-24:00 closed", "Apr-Oct; PH off"]
        on = ["", "24/7", "Mo-Fr 08:00-12:00; Su,PH off", "Apr-Sep Mo-Su 09:00-20:00; Oct-Mar Mo-Su 09:00-19:00", "Mo-Sa 06:00-22:00",
              "Mar 15-Oct 31 Mo-Su,PH 10:00-18:00, Nov 01-Mar 14 Mo-Su,PH 10:00-16:00", "24/7; Jul-Aug off", "Jun-Sep Mo-Fr 09:00-18:00; Jan-May, Oct-Dec Mo-Fr 09:00-12:00"]
        self.assertEqual([h for h in off if not regeln.closed_in_january(h)], [])
        self.assertEqual([h for h in on if regeln.closed_in_january(h)], [])

    def test_every_district_has_a_shape(self):
        shapes = json.loads((SITE / "data/kreise.json").read_text(encoding="utf-8"))["shapes"]
        self.assertEqual([r["name"] for r in self.index["regions"] if not shapes.get(r["id"])], [])


    def test_every_data_file_names_its_source(self):
        for path in (SITE / "data").glob("*.json"):
            d = json.loads(path.read_text(encoding="utf-8"))
            if path.name == "kreiszahlen.json":
                self.assertIn("Destatis", d["attribution"])
                self.assertIn("geändert", d["hinweis"])
            else:
                self.assertIn("OpenStreetMap", d["attribution"], path.name)
                self.assertIn("opendatacommons.org", d["license"], path.name)

    def test_search_engines_find_the_right_pages(self):
        page = (SITE / "index.html").read_text(encoding="utf-8")
        self.assertFalse("SHOP-ADRESSE" in page, "Adresse der Shopseite noch nicht eingesetzt")
        self.assertIn('<link rel="canonical" href="https://atfm.de/">', page)
        self.assertIn("nicht geprüft", re.search(r'<meta name="description" content="([^"]+)"', page)[1])
        robots, sitemap = ((SITE / f).read_text(encoding="utf-8") for f in ("robots.txt", "sitemap.xml"))
        self.assertIn("Sitemap: https://atfm.de/sitemap.xml", robots)
        self.assertNotIn("Disallow: /", robots)
        listed = {u.removeprefix("https://atfm.de/") or "index.html" for u in re.findall(r"<loc>([^<]+)</loc>", sitemap)}
        self.assertEqual(listed, {f.name for f in SITE.glob("*.html") if 'content="noindex"' not in f.read_text(encoding="utf-8")})

    def test_numbers_per_district(self):
        z = json.loads((SITE / "data/kreiszahlen.json").read_text(encoding="utf-8"))
        have = [r for r in self.index["regions"] if r["id"] in z["kreise"]]
        # Nach einer Kreisreform duerfen einzelne fehlen, sie heissen dann "keine amtlichen Zahlen"
        self.assertGreater(len(have), 0.8 * len(self.index["regions"]))
        self.assertTrue(all(10 < a < 20000 and 20000 < p < 10000000 for a, p in z["kreise"].values()))
        self.assertRegex(z["stand"], r"^\d\d\.\d\d\.20\d\d$")

    def test_only_plausible_numbers(self):
        old = {str(k): [100.0, 100000] for k in range(100)}
        new = {k: [100.0, 101000] for k in old}
        self.assertEqual((new, []), kreiszahlen.merge({**new, "leer": [6.2, 0]}, old, list(old)))
        for bad in ({}, {k: [100.0, 50000] for k in old}, {k: [1.0, 101000] for k in old}, {k: new[k] for k in list(new)[:90]}):
            with self.assertRaises(SystemExit):
                kreiszahlen.merge(bad, old, list(old))
        self.assertGreater(kreiszahlen.day("31.03.2027"), kreiszahlen.day("30.09.2026"))

    def test_district_reform(self):
        old = {"a": [100.0, 100000], "b": [50.0, 60000], "c": [80.0, 90000]}
        # a und b werden d, von c trennt sich die Stadt e
        found = {"d": [150.0, 160000], "c": [70.0, 40000], "e": [10.0, 50000]}
        new, gone = kreiszahlen.merge(found, old, list(old))
        self.assertEqual((["a", "b"], {**found, "a": old["a"], "b": old["b"]}), (gone, new))      # die Karte zeigt noch a und b
        self.assertEqual((found, []), kreiszahlen.merge(found, new, ["c", "d", "e"], gone))       # die Karte kennt die Reform
        self.assertEqual((found, []), kreiszahlen.merge(found, old, ["c", "d", "e"]))             # die Karte kannte sie zuerst

    def test_outdated_list_is_an_error(self):
        day = kreiszahlen.dt.date
        kreiszahlen.check_age("31.12.2026", day(2027, 3, 10))
        kreiszahlen.check_age("31.03.2027", day(2027, 3, 10))       # erscheint vor dem Stichtag
        with self.assertRaises(SystemExit):
            kreiszahlen.check_age("30.09.2026", day(2027, 3, 10))

    def test_grey_means_what_the_legend_says(self):
        js = (SITE / "app.js").read_text(encoding="utf-8")
        part = js[js.index("const sum = "):js.index("const bar = ")] + js[js.index("const NONE = "):js.index("const top1 = ")] + js[js.index("const perText = "):js.index("function panelLand")]
        code = """const GAPS=[1,2,3],esc=s=>s,fmt=String,bar=()=>"";let D={numbers:{a:[100,10000],b:[100,10000],c:[100,10000]},regions:[]};""" + part + """
          const r=(id,n,c)=>({id,name:id,n,c,k:0}), out=v=>{view=v;return [r("a",0,0),r("b",5,5),r("c",9,4),r("neu",9,0)].map(areaColor)};
          console.log(JSON.stringify([out("k"),out("e"),out("f"),NONE[0],NODATA[0],tip(r("neu",9,0)),row("x","Land",[r("a",5,0),r("neu",9,0)],1)+perText([r("neu",9,0)]),row("x","Land",[r("a",5,0)],1)+perText([r("a",5,0)])]))"""
        k, e, f, none, nodata, tip, gap, whole = json.loads(subprocess.run(["node", "-e", code], capture_output=True, text=True, check=True).stdout)
        self.assertEqual([c == none for c in k], [True, False, False, False])
        for colors in (e, f):
            self.assertEqual([c == none for c in colors], [True, True, False, False])
            self.assertEqual([c == nodata for c in colors], [False, False, False, True])
        self.assertIn("keine amtlichen Zahlen", tip)
        self.assertEqual((gap.count("keine amtlichen Zahlen"), whole.count("keine amtlichen Zahlen")), (2, 0))   # Land in Liste und Ansicht

    def test_merged_states_stop_the_update(self):
        now = dict(kreiszahlen.fetch.STATES)
        kreiszahlen.check_states(now)
        rest = {k: v for k, v in now.items() if k not in ("07", "10")}
        kreiszahlen.check_states(rest)                                       # ein alter Eintrag darf in fetch.py stehen bleiben
        for bad in ({**rest, "99": "Neuland"}, {**rest, "07": "Neuland"}, {}):
            with self.assertRaises(SystemExit):
                kreiszahlen.check_states(bad)

    def test_municipalities_add_up(self):
        t = [{"A": "Gebietsstand: 30.09.2026 (3. Quartal)"}, {"A": "10", "C": "06", "H": "Hessen"}, {"A": "40", "C": "06", "D": "4", "E": "15"},
             {"A": "60", "C": "06", "D": "4", "E": "15", "I": "1.5", "J": "10"}, {"A": "60", "C": "06", "D": "4", "E": "15", "I": "2", "J": "5"}]
        self.assertEqual(("30.09.2026", {"06415": [3.5, 15]}, {"06": "Hessen"}), kreiszahlen.districts(t))


class Shapes(unittest.TestCase):
    def test_neighbours_share_the_border(self):
        edge = [(1, y / 100 + (.001 if y % 2 else 0)) for y in range(101)]
        left = {"type": "Polygon", "coordinates": [[(0, 0), *edge, (0, 1.001), (0, 0)]]}
        right = {"type": "Polygon", "coordinates": [[(2, 0), (2, 1), *edge[::-1], (2, 0)]]}
        out = kreise.simplify({"a": left, "b": right})

        def points(flat):
            a = b = 0
            for i in range(0, len(flat), 2):
                a, b = a + flat[i], b + flat[i + 1]
                yield a, b
        a, b = (set(points(out[k][0])) for k in "ab")
        self.assertEqual({p for p in a if p[1] == 1000}, {p for p in b if p[1] == 1000})
        self.assertLess(len(a), 10)


if __name__ == "__main__":
    unittest.main()
