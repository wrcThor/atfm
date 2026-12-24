"""Regeln fuer die Angaben aus OpenStreetMap, gemeinsam fuer teilen.py und garmin/tools/build_fountains.py.

site/app.js enthaelt dieselben Regeln in JavaScript. garmin/tools/test_regeln.py und build/test_teilen.py
vergleichen beides mit den echten Daten: Wer hier etwas aendert, muss es dort auch tun."""
import re

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
_M = "(" + "|".join(MONTHS) + ")"
RANGE = re.compile(rf"\b{_M}\b(?:\s*\d+)?(?:\s*-\s*{_M}\b)?")
OFF = re.compile(r"\b(off|closed)\b")
NOT_IN_WINTER = re.compile(r"\bno\s*@\s*\(?\s*winter", re.I)
OWN_RISK = re.compile(r"eigene gefahr|own risk", re.I)
BROKEN = ("broken", "closed", "out_of_order", "non-operational", "under_construction")


def tag(t, key):
    return (t.get(key) or "").strip().lower()


def closed_in_january(hours):
    """Oeffnungszeiten: im Januar ausdruecklich zu, oder nur fuer andere Monate angegeben."""
    rules, seasons = [r for r in re.split(r";|\|\|", hours.lower()) if r.strip()], 0
    for r in rules:
        months = [(MONTHS.index(a), MONTHS.index(b or a)) for a, b in RANGE.findall(r)]
        january = any(a == 0 or a > b for a, b in months) or "winter" in r
        if january:
            return bool(OFF.search(r))
        seasons += bool(months) and not OFF.search(r)
    # Regeln ohne Monat gelten das ganze Jahr, ausser sie nennen nur freie Tage wie "PH off"
    return seasons > 0 and all(RANGE.search(r) or OFF.search(r) for r in rules)


def winter_off(t):
    """Im Winter abgestellt?"""
    return bool(tag(t, "seasonal") not in ("", "no") or NOT_IN_WINTER.search(t.get("access:conditional") or "")
                or closed_in_january(t.get("opening_hours") or "")
                or tag(t, "drinking_water:seasonal") == "yes" or "seasonal" in tag(t, "drinking_water"))


def not_drinkable(t):
    """In OSM ausdruecklich kein Trinkwasser: der Grund oder None."""
    for key, bad in (("drinking_water", ("no", "legal:no")), ("drinking_water:legal", ("no",))):
        if tag(t, key) in bad:
            return f"{key}={tag(t, key)}"
    return None


def out_of_order(t):
    return (tag(t, "disused") == "yes" or tag(t, "opening_hours") in ("closed", "off")
            or tag(t, "operational_status") in BROKEN)


def doubtful(t):
    """Nur eingeschraenkt trinkbar: auf der Website mit Warnung, nicht im Datenfeld. Der Grund oder None."""
    if tag(t, "drinking_water") in ("untreated", "conditional"):
        return f"drinking_water={tag(t, 'drinking_water')}"
    return "auf eigene Gefahr" if OWN_RISK.search(f"{t.get('description') or ''} {t.get('note') or ''}") else None
