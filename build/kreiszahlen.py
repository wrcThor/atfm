"""Schreibt Flaeche und Einwohner je Kreis nach site/data/kreiszahlen.json (Kartenansichten "je Einwohner" und "je Flaeche").

Laeuft einmal im Quartal auf GitHub (.github/workflows/kreiszahlen.yml) und holt die neueste Ausgabe selbst.
Von Hand mit einer geladenen Datei: python3 build/kreiszahlen.py AuszugGV.xlsx
Quelle: "Alle politisch selbstaendigen Gemeinden" (Quartalsausgabe), www.destatis.de, Gemeindeverzeichnis.
Vervielfaeltigung und Verbreitung mit Quellenangabe gestattet."""
import datetime as dt
import json
import re
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import fetch

SITE = Path(__file__).resolve().parent.parent / "site"
OUT = SITE / "data/kreiszahlen.json"
# Je Quartal eine feste Adresse, darin liegt immer die neueste Ausgabe dieses Quartals
URL = ("https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/Administrativ/Archiv/GVAuszugQ/"
       "AuszugGV{}QAktuell.xlsx?__blob=publicationFile")
MAX_AGE = 150   # Tage: So alt darf der neueste Gebietsstand sein, sonst fehlt eine Ausgabe
PAUSE = 30   # Sekunden zwischen zwei Abrufen, so steht es in der robots.txt von destatis.de
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def rows(book):
    z = zipfile.ZipFile(book)
    words = ["".join(t.text or "" for t in s.iter(NS + "t")) for s in ElementTree.fromstring(z.read("xl/sharedStrings.xml"))]
    for sheet in sorted(n for n in z.namelist() if n.startswith("xl/worksheets/sheet")):
        for row in ElementTree.fromstring(z.read(sheet)).iter(NS + "row"):
            out = {}
            for c in row.iter(NS + "c"):
                v = c.find(NS + "v")
                if v is not None:
                    out[re.sub(r"\d", "", c.get("r"))] = words[int(v.text)] if c.get("t") == "s" else v.text
            yield out


def districts(table):
    """Gemeinden (Satzart 60) zu Kreisen zusammenzaehlen: Gebietsstand, {Kreis: [km2, Einwohner]}, {Land: Name}"""
    stand, out, states = "", {}, {}
    for r in table:
        if m := re.match(r"Gebietsstand: ([\d.]+)", r.get("A", "")):
            stand = m[1]
        if r.get("A") == "10":
            states[r["C"]] = r.get("H", "").strip()
        if r.get("A") == "60":
            k = out.setdefault(r["C"] + r["D"] + r["E"], [0, 0])
            k[0] += float(r.get("I") or 0)
            k[1] += int(float(r.get("J") or 0))
    return stand, out, states


def check_states(states):
    """Fusion von Bundeslaendern: Namen und Schluessel stehen fest in fetch.py. Lieber anhalten und eine Mail ausloesen,
    als eine halb passende Karte zu zeigen oder alle REFORM_AGE Tage vergeblich neue Grenzen zu laden."""
    if not states:
        raise SystemExit("Keine Bundesländer in der Datei gefunden, vermutlich hat sich ihr Aufbau geändert.")
    if new := {k: name for k, name in sorted(states.items()) if fetch.STATES.get(k) != name}:
        raise SystemExit("Neues oder umbenanntes Bundesland, nichts geändert: " + ", ".join(f"{k} {name}" for k, name in new.items())
                         + ". In build/fetch.py bei STATES eintragen (alte Einträge stehen lassen), siehe BEFEHLE.md, Ablauf N.")


def day(stand):
    return stand.split(".")[::-1]


def newest():
    best = ("", {}, {})
    with tempfile.TemporaryDirectory() as tmp:
        for q in range(1, 5):
            if q > 1:
                time.sleep(PAUSE)
            book = Path(tmp) / f"{q}.xlsx"
            if not fetch.curl(URL.format(q), book):
                print(f"Quartal {q}: nicht vorhanden")
                continue
            got = districts(rows(book))
            if not got[0] or not got[1]:
                raise SystemExit(f"Die Ausgabe für Quartal {q} ist nicht lesbar, vermutlich hat sich ihr Aufbau geändert. Nichts geändert.")
            print(f"Quartal {q}: Gebietsstand {got[0]}, {len(got[1])} Kreise", flush=True)
            if day(got[0]) > day(best[0]):
                best = got
    if not best[1]:
        raise SystemExit("Keine lesbare Ausgabe gefunden, vermutlich haben sich Adresse oder Aufbau der Datei geändert.")
    check_age(best[0])
    return best


def check_age(stand, today=None):
    """Ohne das gaelte eine alte Ausgabe unbemerkt als aktuell, wenn Destatis nur fuer neue die Adresse aendert."""
    if ((today or dt.date.today()) - dt.date(*map(int, day(stand)))).days > MAX_AGE:
        raise SystemExit(f"Die neueste gefundene Ausgabe ist veraltet (Gebietsstand {stand}), vermutlich hat sich die Adresse geändert. Nichts geändert.")


def merge(found, old, want, was_gone=()):
    """Neue Zahlen und entfallene Kreise. Bricht ab, wenn die Zahlen nicht glaubhaft sind.

    Amtliche Liste und Karte (OpenStreetMap) aendern sich bei einer Kreisreform nicht am selben Tag. Deshalb stehen
    auch Kreise darin, die der Karte noch fehlen, und entfallene behalten ihre alten Zahlen, solange die Karte sie zeigt.
    An den Unterschieden erkennt fetch.py, dass es neue Grenzen holen muss."""
    new = {k: [round(a, 2), p] for k, (a, p) in found.items() if a and p}   # ohne unbewohnte Sondergebiete
    gone = [k for k in want if k not in new]
    # Verglichen wird Liste mit Liste, nicht mit der Karte: Sie kann eine Reform schon vor dem Amt kennen
    before = {k: v for k, v in old.items() if k not in was_gone}
    area, people = ([sum(v[i] for v in d.values()) for d in (new, before)] for i in (0, 1))
    if not all(0.97 < x[0] / x[1] < 1.03 for x in (area, people)):
        raise SystemExit(f"Unglaubwürdig, nichts geändert: Fläche {area[1]:.0f} -> {area[0]:.0f}, Einwohner {people[1]} -> {people[0]}")
    jump = [k for k in new if k in old and any(abs(a - b) > 0.2 * b for a, b in zip(new[k], old[k]))]
    if gone or jump or set(new) - set(want):
        print(f"Kreise geändert: entfallen {gone}, neu {sorted(set(new) - set(want))}, stark verändert {jump}")
    new.update({k: old[k] for k in gone if k in old})
    return dict(sorted(new.items())), gone


def main(book=None):
    old = json.loads(OUT.read_text(encoding="utf-8"))
    want = [r["id"] for r in json.loads((SITE / "data/fountains.json").read_text(encoding="utf-8"))["regions"]]
    stand, found, states = districts(rows(book)) if book else newest()
    check_states(states)
    if not book and day(stand) <= day(old["stand"]) and set(want) <= set(old["kreise"]):
        print("Schon aktuell:", old["stand"])
        return
    new, gone = merge(found, old["kreise"], want, old.get("entfallen", []))
    OUT.write_text(json.dumps({**old, "stand": stand, "entfallen": gone, "kreise": new}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(new)} Kreise, Gebietsstand {stand}, {sum(v[1] for k, v in new.items() if k not in gone)} Einwohner")


if __name__ == "__main__":
    main(*sys.argv[1:])
