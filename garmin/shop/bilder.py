"""Zeichnet Symbol (500 x 500) und Titelbilder (1440 x 720) für den Connect IQ-Shop.

Aufruf: python3 garmin/shop/bilder.py [Datei …]   (braucht Firefox und Pillow; schreibt die PNG-Dateien neben dieses Skript)
Alles selbst gezeichnet, Schrift: Overpass (SIL Open Font License 1.1).
"""
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[1] / "site/vendor/fonts/overpass-latin.woff2"
BLUE, INK, LAND, WATER, ROUTE = "#0060d0", "#13242e", "#f1f2e2", "#bfe3ee", "#d6127e"
HEADING, BEARING = 70, 105  # Fahrtrichtung und Richtung zum Brunnen, Grad ab Norden


def drop(cx, cy, r, fill, extra=""):
    """Tropfen mit Rundung r um (cx, cy), Spitze 2,1 r darueber."""
    return (f'<path d="M{cx} {cy - 2.1 * r} C{cx - .32 * r} {cy - 1.45 * r} {cx - r} {cy - .75 * r} {cx - r} {cy} '
            f'A{r} {r} 0 0 0 {cx + r} {cy} C{cx + r} {cy - .75 * r} {cx + .32 * r} {cy - 1.45 * r} {cx} {cy - 2.1 * r}Z" '
            f'fill="{fill}" {extra}/>')


def arrow(cx, cy, r, deg, fill):
    """Derselbe Pfeil wie im Datenfeld (FountainField.arrowPoints)."""
    s, c = math.sin(math.radians(deg)), math.cos(math.radians(deg))
    pts = [(0, -r), (-.65 * r, .8 * r), (0, .4 * r), (.65 * r, .8 * r)]
    return f'<polygon fill="{fill}" points="' + " ".join(
        f"{cx + x * c - y * s:.1f},{cy + x * s + y * c:.1f}" for x, y in pts) + '"/>'


def text(x, y, size, s, fill=INK, weight=800, anchor="start"):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


def icon():
    return f'<rect width="500" height="500" fill="{BLUE}"/>' + drop(250, 318, 142, "#fff") + arrow(247, 318, 88, 35, BLUE)


def screen(x, y, speed, dist, dec):
    """Datenseite mit drei Feldern, das mittlere ist unser Datenfeld im Warnradius."""
    w, h = 372, 206
    top = y + h
    size = w * .36 * .44
    out = [f'<rect x="{x - 14}" y="{y - 14}" width="{w + 28}" height="{3 * h + 28}" rx="26" fill="{INK}"/>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{3 * h}" fill="#fff"/>',
           f'<rect x="{x}" y="{top}" width="{w}" height="{h}" fill="{BLUE}"/>']
    for ty, label, value, unit in ((y, speed, f"24{dec}6", "km/h"), (y + 2 * h, dist, f"41{dec}8", "km")):
        out += [text(x + w / 2, ty + 46, 25, label, "#4a5d68", 600, "middle"),
                f'<text x="{x + w / 2}" y="{ty + 146}" text-anchor="middle" font-weight="700" fill="{INK}" font-size="94">{value}'
                f'<tspan font-size="30" dx="8">{unit}</tspan></text>']
    out += [text(x + w / 2, top + 46, 34, "Brunnen Bodenheim", "#fff", 700, "middle"),
            arrow(x + size + 22, top + 126, size, BEARING - HEADING, "#fff"),
            f'<text x="{x + 158}" y="{top + 162}" font-weight="700" fill="#fff" font-size="104">1,2<tspan font-size="42" dx="8">km</tspan></text>']
    return "".join(out)


def hero(lines, sub, speed, dist, dec, note):
    rx, ry, d = 540, 495, 117  # 1,2 km sind 117 Pixel, der Warnradius von 2 km also 195
    b = math.radians(BEARING)
    fx, fy = rx + d * math.sin(b), ry - d * math.cos(b)
    road = 'fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round"'
    out = [f'<rect width="1440" height="720" fill="{LAND}"/>',
           f'<path d="M1010 -20 C930 120 1040 230 930 330 S 760 610 830 740" fill="none" stroke="{WATER}" stroke-width="58"/>',
           f'<path d="M-20 430 C180 400 250 590 420 740" {road}/>', f'<path d="M250 740 C330 600 640 650 990 590" {road}/>',
           f'<path d="M690 -20 C720 160 640 330 {rx} {ry}" {road}/>', f'<path d="M{rx} {ry} Q{fx - 40:.0f} {fy - 10:.0f} 700 740" {road}/>',
           f'<circle cx="{rx}" cy="{ry}" r="195" fill="{BLUE}" fill-opacity=".10" stroke="{BLUE}" stroke-opacity=".55" stroke-width="3" stroke-dasharray="4 10" stroke-linecap="round"/>',
           f'<path d="M-20 668 C140 668 330 584 {rx} {ry} S 820 470 1000 350" fill="none" stroke="{ROUTE}" stroke-width="13"/>']
    for x, y, r in ((96, 560, 15), (905, 655, 15)):
        out.append(drop(x, y, r, "#6f9fd8", 'stroke="#fff" stroke-width="4"'))
    out.append(drop(round(fx, 1), round(fy - 6, 1), 26, BLUE, 'stroke="#fff" stroke-width="6"'))
    out += [f'<circle cx="{rx}" cy="{ry}" r="29" fill="#fff" stroke="{INK}" stroke-width="4"/>', arrow(rx, ry, 19, HEADING, INK)]
    out += [text(64, 118 + i * 82, 80, s) for i, s in enumerate(lines)]
    out.append(text(66, 118 + len(lines) * 82 - 18, 31, sub, weight=600))
    out += [screen(1010, 51, speed, dist, dec), text(28, 702, 15, note, "#4a5d68", 600)]
    return "".join(out)


def render(name, w, h, body):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        prof = Path(t, "prof")
        prof.mkdir()
        shutil.copy(FONT, Path(t, "f.woff2"))
        Path(t, "p.html").write_text(
            '<!DOCTYPE html><meta charset="utf-8"><style>@font-face{font-family:O;font-weight:400 800;src:url(f.woff2)}'
            'body{margin:0}svg{display:block;font-family:O}</style>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}">{body}</svg>', encoding="utf-8")
        subprocess.run(["firefox", "--headless", "--no-remote", "--profile", str(prof), "--window-size", f"{w},{h}",
                        "--screenshot", str(HERE / name), f"file://{t}/p.html"],
                       check=True, timeout=55, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Image.open(HERE / name).convert("RGB").save(HERE / name, optimize=True)  # ohne Transparenz


PICTURES = {
    "symbol-500.png": (500, 500, icon()),
    "titelbild-de.png": (1440, 720, hero(
        ["Der nächste", "Trinkbrunnen"], "Ohne Handy, ohne Internet, ohne geplante Strecke",
        "Geschwindigkeit", "Distanz", ",", "Beispieldarstellung. Brunnendaten © OpenStreetMap-Mitwirkende")),
    "titelbild-en.png": (1440, 720, hero(
        ["The nearest", "drinking fountain"], "No phone, no internet, no planned route",
        "Speed", "Distance", ".", "Illustration. Fountain data © OpenStreetMap contributors")),
}

if __name__ == "__main__":
    for name in sys.argv[1:] or PICTURES:
        render(name, *PICTURES[name])
