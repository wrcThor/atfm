# atfm.de – Alle Trinkbrunnen für morgen

Übersicht der Trinkbrunnen in Rheinland-Pfalz und Hessen, nach Kreisen gruppiert. Sie zeigt,
wo Angaben fehlen, und verlinkt zum Ergänzen auf den jeweiligen Brunnen in
[MapComplete](https://mapcomplete.org/drinking_water.html). atfm.de selbst sendet nichts an OpenStreetMap.

- `site/` – die statische Website (Leaflet, kein Server)
- `build/fetch.py` – hält die Daten mit den täglichen Änderungen der Geofabrik aktuell (Python-Standardbibliothek, `osmium-tool`, `curl`)
- `build/test_fetch.py` – Tests dafür, ohne Netz: `python3 build/test_fetch.py`
- `garmin/` – Datenfeld für den Garmin Edge 1050, das die Brunnen offline anzeigt ([Anleitung](garmin/ANLEITUNG.md))
- `.github/workflows/pages.yml` – aktualisiert die Daten jede Nacht und veröffentlicht per GitHub Pages

Das Projekt ist ein Pilot für zwei Bundesländer. Bewährt er sich, sollen weitere folgen.

## Bearbeitungsstand (21.12.2026)

- Online unter https://atfm.de (GitHub Pages, HTTPS). Eigene Meldungen und die OSM-Anmeldung sind nach
  Rückmeldungen aus dem Forum entfallen.
- Als Lücke zählen `bottle`, `seasonal` und `fee`, weil MapComplete diese bei Trinkbrunnen abfragt.
- Daten: 1.735 Trinkwasserstellen in 62 von 63 Kreisen, nächtlich aktualisiert. Sind sie
  auffällig unvollständig, bricht das Update ab und der alte Stand bleibt online.
- Offen: weitere Rückmeldungen im Forum abwarten, später Ausweitung auf weitere Bundesländer.
- Impressum und Datenschutzerklärung sind online. Name und Anschrift setzt `build/legal.py` beim
  Veröffentlichen aus den Repository-Secrets ein, sie stehen nicht im Git-Verlauf.
- Schrift und Leaflet liegen in `site/vendor/`; von Dritten lädt die Seite nur die Kartenkacheln.

- Abstimmung mit der Community: [Vorstellung im Forum](https://community.openstreetmap.org/t/151803),
  [Projektseite im Wiki](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/atfm.de)

- Enthalten sind alle `amenity=drinking_water` sowie Quellen, Wasserhähne, Grundwasserbrunnen und `amenity=fountain` mit
  `drinking_water=yes` (Kennzeichen `e`), soweit sie öffentlich sind und nicht direkt neben einem vorhandenen Eintrag liegen.
  Camping- und Wohnmobilplätze, Toiletten und Wasserwerke sind nicht dabei.
- Vor Ort bestätigte Brunnen, deren Angaben in OSM fehlen, ergänzt `build/ergaenzungen.json` (ebenfalls ODbL 1.0).
  Angaben aus OSM haben Vorrang.

### So laufen die Aktualisierungen

- **Jede Nacht nur die Änderungen** (rund 2 MB für beide Bundesländer) statt der kompletten Auszüge (rund 630 MB).
- **Nachholen:** Der Zwischenstand am Release `datenstand` merkt sich je Bundesland die letzte verarbeitete
  Änderung. Fällt ein Lauf aus, arbeitet der nächste alle fehlenden Tage nach. Morgens gibt es einen zweiten Versuch.
- **Gesamtdownload:** einmal im Jahr, außerdem automatisch, wenn der Zwischenstand fehlt oder die Geofabrik
  die nötigen Änderungen nicht mehr anbietet (nach etwa vier Monaten). Von Hand: Actions → „Run workflow“ → Gesamtdownload.
- **Kreisgrenzen und Friedhöfe** ändern sich nur mit dem Gesamtdownload. Brunnen auf Friedhöfen bekommen das Kennzeichen `c`,
  weil dort viele Hähne nur zum Gießen da sind; auf der Karte lassen sie sich ausblenden.
- **Warnung:** Sind die Daten älter als drei Tage, schlägt der Lauf fehl und GitHub verschickt eine E-Mail.

## Regeln und Lizenzen (geprüft am 21.12.2026)

- **Lesen, automatisch: erlaubt.** Die Daten stehen unter der ODbL und kommen aus den täglichen
  Auszügen von Geofabrik, nicht aus der Bearbeitungs-API oder von öffentlichen Overpass-Servern.
- **Schreiben: macht atfm.de nicht.** Bearbeitet wird in MapComplete, mit eigenem OSM-Konto.
- **Kartenkacheln** von tile.openstreetmap.org nach der
  [Nutzungsrichtlinie](https://operations.osmfoundation.org/policies/tiles/): Quellenangabe auf der Karte,
  kein Vorabladen, Referer wird mitgesendet. Es gibt keine Verfügbarkeitsgarantie.
- **Marke:** OpenStreetMap ist eine Marke der OpenStreetMap Foundation; dieses Projekt ist unabhängig.

### Daten

`site/data/fountains.json` ist eine aus OpenStreetMap abgeleitete Datenbank:
© [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright),
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

### Schrift und Software

[Overpass](https://github.com/RedHatOfficial/Overpass) (SIL Open Font License 1.1) und
[Leaflet](https://leafletjs.com) 1.9.4 (BSD-2-Clause), Lizenztexte in `site/vendor/`.

### Foto

`site/img/tropfen-*.jpg`: [„Water drop impact on a water-surface (2)“](https://commons.wikimedia.org/w/index.php?curid=29803978)
von Davide Restivo, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).
Verkleinert, auf der Seite beschnitten und teilweise abgedunkelt; die bearbeitete Fassung steht unter derselben Lizenz.
