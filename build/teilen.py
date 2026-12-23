#!/usr/bin/env python3
"""Teilt site/data/fountains.json fuer die Website auf, damit das Handy nicht alles laden muss.

  index.json      Kreise mit Kennzahlen (Anzahl, Vollstaendigkeit) und Stand der Daten
  land-07.json    die Brunnen eines Bundeslands
Laeuft vor jeder Veroeffentlichung; die Dateien stehen nicht in git. Die Regeln fuer known()
muessen zu site/app.js passen, build/test_teilen.py vergleicht beides."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "site" / "data"


def winter_off(t):
    return bool(re.search(r"\bno\s*@\s*\(?\s*winter", t.get("access:conditional", ""), re.I)
                or re.search(r"\bwinter off|\bNov-Mar off|^(Apr|May)-Oct\b", t.get("opening_hours", ""), re.I)
                or t.get("drinking_water:seasonal") == "yes" or "seasonal" in t.get("drinking_water", ""))


def known(t):
    """Vorhandene Angaben: Flaschen, Winterbetrieb, Kosten."""
    return (bool(t.get("bottle")) or t.get("fountain") == "bottle_refill",
            bool(t.get("seasonal")) or winter_off(t), bool(t.get("fee")))


def main(data=DATA):
    d = json.loads((data / "fountains.json").read_text(encoding="utf-8"))
    regions = {r["id"]: {**r, "n": 0, "k": 0, "b": 0, "v": 0, "c": 0} for r in d["regions"]}
    states = {}
    for f in d["fountains"]:
        r, have = regions[f["k"]], known(f["t"])
        r["n"] += 1
        r["k"] += sum(have)          # vorhandene Angaben
        r["b"] += have[0]            # mit Angabe zu Flaschen
        r["v"] += all(have)          # vollstaendig
        r["c"] += "c" in f           # auf Friedhoefen
        states.setdefault(f["k"][:2], []).append(f)
    head = {k: d[k] for k in ("attribution", "license", "generated")}

    def put(name, content):
        (data / name).write_text(json.dumps({**head, **content}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for old in data.glob("land-*.json"):
        old.unlink()
    for s, fs in states.items():
        put(f"land-{s}.json", {"fountains": fs})
    put("index.json", {"regions": list(regions.values())})
    print(f"{len(d['fountains'])} Brunnen auf {len(states)} Dateien verteilt")


if __name__ == "__main__":
    main()
