#!/usr/bin/env python3
"""Setzt Name und Anschrift in Impressum und Datenschutzerklaerung ein.

Die Angaben kommen aus den Repository-Secrets und stehen deshalb nicht im Git-Verlauf.
"""
import html
import os
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
FIELDS = {"{{NAME}}": "IMPRINT_NAME", "{{STRASSE}}": "IMPRINT_STREET", "{{ORT}}": "IMPRINT_CITY"}

for page in ("impressum.html", "datenschutz.html"):
    text = (SITE / page).read_text(encoding="utf-8")
    for mark, var in FIELDS.items():
        value = os.environ.get(var, "").strip()
        if not value or mark not in text:
            raise SystemExit(f"{page}: {var} fehlt oder Platzhalter {mark} nicht gefunden")
        text = text.replace(mark, html.escape(value))
    (SITE / page).write_text(text, encoding="utf-8")
