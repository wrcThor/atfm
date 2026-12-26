"""Prueft nach dem Veroeffentlichen, ob genau dieser Stand online und vollstaendig ist.
Aufruf: python3 build/live.py COMMIT [ADRESSE]"""
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAIT = 180   # Sekunden, bis der neue Stand ueberall angekommen sein muss


def get(url):
    # Die Angabe hinter dem Fragezeichen umgeht den Zwischenspeicher von GitHub Pages
    with urllib.request.urlopen(f"{url}{'&' if '?' in url else '?'}pruefung={time.time_ns()}", timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def problems(base):
    bad, page = [], get(base)
    if 'id="map"' not in page or "Maßgeblich ist die Beschilderung vor Ort" not in page:
        bad.append("Startseite unvollständig")
    for path in sorted(set(re.findall(r'(?:src|href)="((?!https?:|#|mailto:)[^"]+)"', page)) | {"robots.txt", "sitemap.xml"}):
        try:
            get(base + path)
        except urllib.error.HTTPError as e:
            bad.append(f"{path}: Fehler {e.code}")
    if "{{" in get(base + "impressum.html"):
        bad.append("Im Impressum fehlen Angaben")
    if len(json.loads(get(base + "data/kreiszahlen.json"))["kreise"]) < 250:
        bad.append("Flächen und Einwohner der Kreise fehlen")
    want = len(json.loads((ROOT / "site/data/fountains.json").read_text(encoding="utf-8"))["fountains"])
    index = json.loads(get(base + "data/index.json"))
    have = len(json.loads(get(base + "data/fountains.json"))["fountains"])
    if have != want or sum(r["n"] for r in index["regions"]) != want:
        bad.append(f"Brunnendaten passen nicht: {have} statt {want}")
    return bad


def main(commit, base="https://atfm.de/"):
    end = time.time() + WAIT
    while True:
        try:
            now = get(base + "stand.txt").strip()
        except OSError as e:
            now = str(e)
        if now == commit:
            break
        if time.time() > end:
            raise SystemExit(f"Nach {WAIT} Sekunden ist noch ein anderer Stand online: {now[:60]}")
        time.sleep(5)
    if bad := problems(base):
        raise SystemExit("Die Seite ist online, aber fehlerhaft:\n" + "\n".join(bad))
    print("Online und vollständig:", commit[:7])


if __name__ == "__main__":
    main(*sys.argv[1:])
