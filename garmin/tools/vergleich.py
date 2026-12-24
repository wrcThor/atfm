#!/usr/bin/env python3
"""Zaehlt, was sich fuer das Datenfeld zwischen zwei Datenstaenden der Website aendert, als JSON.

Aufruf: python3 garmin/tools/vergleich.py ALT.json NEU.json
Beide Staende laufen durch die heutigen Regeln, geaenderte Regeln zaehlen also nicht als neue Daten.
Geaendert heisst: anderer Name, andere Angaben oder um mehr als 10 m verschoben. Wurde in OpenStreetMap nur
das Pruefdatum erneuert, zaehlt das nicht."""
import json
import math
import sys
from pathlib import Path

ARGS, sys.argv = sys.argv[1:], sys.argv[:1]     # build_fountains.py liest seine Argumente beim Laden
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_fountains import read_kept   # noqa: E402


def shown(k):
    return k["name"], k["flags"], [i for i in k["info"] if not i.startswith("OSM-Stand")]


def metres(a, b):
    return math.hypot(a["lat"] - b["lat"], (a["lon"] - b["lon"]) * math.cos(math.radians(a["lat"]))) * 111195


def compare(old, new):
    old, new = ({k["id"]: k for k in x} for x in (old, new))
    both = old.keys() & new.keys()
    return {"vorher": len(old), "jetzt": len(new), "neu": len(new.keys() - old.keys()), "entfallen": len(old.keys() - new.keys()),
            "geaendert": sum(shown(old[i]) != shown(new[i]) or metres(old[i], new[i]) > 10 for i in both)}


if __name__ == "__main__":
    print(json.dumps(compare(*(read_kept(Path(p))[0] for p in ARGS))))
