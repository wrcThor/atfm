"""Vereinfacht die Kreisgrenzen fuer die Uebersichtskarte und schreibt site/data/kreise.json.

fetch.py ruft das auf, wenn sich die Grenzen geaendert haben (also nach einem Gesamtdownload).
Gemeinsame Grenzstuecke werden nur einmal vereinfacht, damit zwischen Nachbarkreisen keine Luecken entstehen."""
import json

TOLERANCE = 0.002   # Grad, rund 200 m
MIN_AREA = 0.0002   # Quadratgrad, rund 1,6 km2: kleinere Inseln und Exklaven entfallen


def thin(line):
    """Douglas-Peucker ohne Rekursion."""
    keep, stack = {0, len(line) - 1}, [(0, len(line) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = line[a], line[b]
        dx, dy = (x2 - x1) * 0.64, y2 - y1
        length = (dx * dx + dy * dy) ** 0.5
        far, at = 0, None
        for i in range(a + 1, b):
            px, py = (line[i][0] - x1) * 0.64, line[i][1] - y1
            d = abs(px * dy - py * dx) / length if length else (px * px + py * py) ** 0.5
            if d > far:
                far, at = d, i
        if far > TOLERANCE:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [line[i] for i in sorted(keep)]


def area(ring):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))) / 2


def simplify(geoms):
    """{Schluessel: Geometrie} -> {Schluessel: [Ringe]}, jeder Ring als flache Liste in Tausendstelgrad
    (erster Punkt absolut, danach Unterschiede, jeweils Breite und Laenge)."""
    rings = {}
    for k, g in geoms.items():
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings[k] = [[tuple(p[:2]) for p in r] for poly in polys for r in poly]
    near = {}
    for rs in rings.values():
        for r in rs:
            for a, b in zip(r, r[1:]):
                near.setdefault(a, set()).add(b)
                near.setdefault(b, set()).add(a)
    done, out = {}, {}
    for k, rs in rings.items():
        out[k] = []
        for r in rs:
            if area(r) < MIN_AREA and len(rs) > 1:
                continue
            r = r[:-1]
            cuts = [i for i, p in enumerate(r) if len(near[p]) > 2]   # hier treffen sich mehrere Grenzen
            if len(cuts) < 2:   # Ring ohne Knoten: an zwei festen, fuer Nachbarn gleichen Punkten teilen
                cuts = sorted({r.index(min(r)), r.index(max(r)), *cuts})
            r, cuts = r[cuts[0]:] + r[:cuts[0]], [c - cuts[0] for c in cuts]
            r.append(r[0])
            line = []
            for a, b in zip(cuts, cuts[1:] + [len(r) - 1]):
                arc = r[a:b + 1]
                back = (arc[-1], arc[-2]) < (arc[0], arc[1])
                if back:
                    arc = arc[::-1]
                key = (arc[0], arc[1], arc[-1])
                if key not in done:
                    done[key] = thin(arc)
                line += (done[key][::-1] if back else done[key])[:-1]
            flat, last = [], (0, 0)
            for x, y in line:
                p = (round(y * 1000), round(x * 1000))
                if p != last:
                    flat += [p[0] - last[0], p[1] - last[1]]
                    last = p
            if len(flat) >= 6:
                out[k].append(flat)
    return out


def geometry(rings):
    """Umkehrung von simplify fuer einen Kreis: flache Ringe wieder als Polygon (alle Ringe zaehlen gerade/ungerade)."""
    out = []
    for flat in rings:
        y = x = 0
        ring = []
        for i in range(0, len(flat), 2):
            y, x = y + flat[i], x + flat[i + 1]
            ring.append((x / 1000, y / 1000))
        out.append(ring + ring[:1])
    return {"type": "Polygon", "coordinates": out}


def write(path, source, geoms):
    path.write_text(json.dumps({"attribution": "© OpenStreetMap-Mitwirkende, https://www.openstreetmap.org/copyright",
                                "license": "ODbL 1.0, https://opendatacommons.org/licenses/odbl/1-0/", "source": source,
                                "shapes": simplify(geoms)}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
