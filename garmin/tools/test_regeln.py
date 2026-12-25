#!/usr/bin/env python3
"""Vergleicht die Regeln der Website (site/app.js) mit denen des Datenfelds: an allen echten Eintraegen und
an konstruierten Sonderfaellen. Aufruf: python3 garmin/tools/test_regeln.py (braucht node). Laeuft vor "atfm testen"."""
import collections
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.argv = sys.argv[:1]
sys.path[:0] = [str(ROOT / "garmin/tools"), str(ROOT / "build")]
import build_fountains as field   # noqa: E402
import regeln   # noqa: E402

VALUES = {
    "drinking_water": ["yes", "no", "No ", "legal:no", "conditional", "Conditional", "untreated", "yes;seasonal"],
    "drinking_water:legal": ["yes", "no", "NO"],
    "operational_status": ["broken", "Broken", "closed", "out_of_order", "under_construction", "operational"],
    "disused": ["yes", "Yes", "no"],
    "opening_hours": ["closed", "off", "24/7", "24/7; winter off", "Apr-Oct", "Mar-Oct", "Mar 15-Oct 31: 00:00-24:00", "24/7; Dec-Feb off",
                      "Mo-Fr 08:00-12:00; PH off", "Apr-Sep 09:00-20:00; Oct-Mar 09:00-19:00", "24/7; Jul off", "Nov-Mar closed", ";"],
    "access:conditional": ["no @ winter", "no @ (winter)"],
    "seasonal": ["yes", "no", "No", "summer"],
    "drinking_water:seasonal": ["yes", "Yes"],
    "description": ["Trinken auf eigene Gefahr", "drink at your own risk", "Schöner Brunnen"],
    "natural": ["spring"],
    "access": ["private", "customers"],
}
JS = """;const d=JSON.parse(require('fs').readFileSync(0));console.log(JSON.stringify(d.map(f=>({
  aus: !!warning(f), winter: winterOff(f), friedhof: unsure(f)}))))"""


def special_cases():
    for a, b in itertools.combinations(VALUES, 2):
        for x, y, c in itertools.product([None, *VALUES[a]], [None, *VALUES[b]], (0, 1)):
            f = {"id": f"{a}={x}, {b}={y}", "t": {k: v for k, v in ((a, x), (b, y)) if v is not None}}
            yield {**f, "c": 1} if c else f


def website(fountains):
    js = (ROOT / "site/app.js").read_text(encoding="utf-8")
    code = js[js.index("const GAPS"):js.index("// Nur Links zu http")] + JS
    return json.loads(subprocess.run(["node", "-e", code], input=json.dumps(fountains), capture_output=True, text=True, check=True).stdout)


def defaults():
    """Ab Werk ausgeblendet: saisonale Brunnen im Winter und Wasserstellen auf Friedhoefen, auch wenn der Edge keinen Wert liefert."""
    props = (ROOT / "garmin/resources/properties/properties.xml").read_text(encoding="utf-8")
    code = (ROOT / "garmin/source/AlarmSettings.mc").read_text(encoding="utf-8")
    for key in ("showSeasonal", "showCemetery"):
        if not re.search(rf'id="{key}" type="boolean">false<', props) or not re.search(rf"function {key}\(\).*?\? v : false;", code, re.S):
            raise SystemExit(f"{key} muss ab Werk aus sein")


def main():
    defaults()
    real = json.loads((ROOT / "site/data/fountains.json").read_text(encoding="utf-8"))["fountains"]
    every, wrong = [*real, *special_cases()], collections.defaultdict(list)
    for f, web in zip(every, website(every)):
        row = {**f["t"], "c": f.get("c"), "x": f.get("x")}   # ohne "e": Quellen stehen absichtlich nur auf der Website
        # Was auf der Website eine Warnung hat, fehlt im Datenfeld. Den Namen "Giesswasser" erkennt fetch.py schon als Hinweis x
        out, info = bool(field.exclusion_reason(row)), field.details(row)
        checks = {"Ausschluss": (web["aus"], out), "Winterpause": (web["winter"], field.winter_off(row))}
        if not out and not web["aus"]:
            checks["Friedhof"] = web["friedhof"], "Achtung: Friedhof, Trinkbarkeit unbestätigt" in info
        for name, (a, b) in checks.items():
            if a != b:
                wrong[name].append(f"{f['id']} {f['t']}: Website {a}, Datenfeld {b}")
    for name, cases in wrong.items():
        print(f"{name}: {len(cases)} Abweichungen, zum Beispiel\n  " + "\n  ".join(cases[:5]))
    if wrong:
        raise SystemExit("Website und Datenfeld bewerten Brunnen verschieden")
    print(f"Regeln gleich: {len(real)} echte Einträge, {len(every) - len(real)} Sonderfälle")


if __name__ == "__main__":
    main()
