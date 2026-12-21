# atfm.de – Alle Trinkbrunnen für morgen

Übersicht der Trinkbrunnen in Rheinland-Pfalz und Hessen, nach Kreisen gruppiert,
mit einem einfachen Weg, fehlende Angaben zu melden. Meldungen gehen nach
OpenStreetMap: ohne Anmeldung als öffentlicher Hinweis (Note), mit OSM-Konto als
Änderung unter dem eigenen Namen (Hashtag `#atfm`).

- `site/` – die statische Website (Leaflet, kein Server)
- `build/fetch.py` – holt die Daten aus den täglichen Geofabrik-Auszügen (Python-Standardbibliothek und `osmium-tool`)
- `.github/workflows/pages.yml` – aktualisiert die Daten jede Nacht und veröffentlicht per GitHub Pages

Kartendaten © OpenStreetMap-Mitwirkende, ODbL.
Hintergrundfoto: „Water drop impact on a water-surface (2)“ von Davide Restivo, CC BY-SA 2.0.
