"""Schreibt Flaeche und Einwohner je Kreis nach site/data/kreiszahlen.json (Kartenansichten "je Einwohner" und "je Flaeche").

Von Hand, etwa einmal im Jahr oder nach einer Kreisreform: python3 build/kreiszahlen.py AuszugGV.xlsx
Quelle: "Alle politisch selbstaendigen Gemeinden" (Quartalsausgabe), www.destatis.de, Gemeindeverzeichnis.
Vervielfaeltigung und Verbreitung mit Quellenangabe gestattet."""
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

SITE = Path(__file__).resolve().parent.parent / "site"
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
    """Gemeinden (Satzart 60) zu Kreisen zusammenzaehlen: {Schluessel: [km2, Einwohner]}"""
    stand, out = "", {}
    for r in table:
        if m := re.match(r"Gebietsstand: ([\d.]+)", r.get("A", "")):
            stand = m[1]
        if r.get("A") == "60":
            k = out.setdefault(r["C"] + r["D"] + r["E"], [0, 0])
            k[0] += float(r.get("I") or 0)
            k[1] += int(float(r.get("J") or 0))
    return stand, out


def main(book):
    stand, found = districts(rows(book))
    want = [r["id"] for r in json.loads((SITE / "data/index.json").read_text(encoding="utf-8"))["regions"]]
    if missing := [k for k in want if not all(found.get(k, [0, 0]))]:
        raise SystemExit(f"Ohne Zahlen: {missing}")
    (SITE / "data/kreiszahlen.json").write_text(json.dumps({
        "attribution": "© Daten (im Auftrag der Herausgebergemeinschaft Statistische Ämter des Bundes und der Länder), Quelle: Destatis, GV-ISys",
        "stand": stand, "einheit": ["km2", "Einwohner"],
        "kreise": {k: [round(found[k][0], 2), found[k][1]] for k in sorted(want)},
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(want)} Kreise, Gebietsstand {stand}, {sum(found[k][1] for k in want)} Einwohner")


if __name__ == "__main__":
    main(*sys.argv[1:])
