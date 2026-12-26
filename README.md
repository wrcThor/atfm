# atfm.de – Alle Trinkbrunnen für morgen

> **Privates, kostenloses Hobbyprojekt ohne Gewinnerzielungsabsicht.** Die Daten stammen aus OpenStreetMap.
> Ich prüfe weder die Wasserqualität noch, ob die Angaben richtig oder aktuell sind. Ob ein eingetragener Brunnen wirklich Trinkwasser führt, kann ich nicht garantieren. **Maßgeblich ist die Beschilderung vor Ort.** Nutzung auf eigene Verantwortung.

Übersicht der in OpenStreetMap eingetragenen Trinkwasserstellen in Deutschland, nach Bundesländern und Kreisen gruppiert. Sie zeigt,
wo Angaben fehlen, und verlinkt zum Ergänzen auf den jeweiligen Brunnen in
[MapComplete](https://mapcomplete.org/drinking_water.html). atfm.de selbst sendet nichts an OpenStreetMap.

- `site/` – die statische Website (Leaflet, kein Server)
- `build/fetch.py` – hält die Daten mit den täglichen Änderungen der Geofabrik aktuell (Python-Standardbibliothek, `osmium-tool`, `curl`)
- `build/kreiszahlen.py` – Fläche und Einwohner je Kreis (`site/data/kreiszahlen.json`), GitHub erneuert sie einmal im Quartal (`.github/workflows/kreiszahlen.yml`), Quelle siehe [Daten](#daten)
- `build/kreise.py` – vereinfacht die Kreisgrenzen für die Übersichtskarte (`site/data/kreise.json`)
- `build/teilen.py` – teilt die Daten vor jeder Veröffentlichung je Bundesland auf, damit das Handy wenig laden muss.
  Vor dem Öffnen der Seite auf dem eigenen Rechner einmal ausführen
- `build/test_fetch.py`, `build/test_teilen.py` – Tests, ohne Netz, laufen vor jeder Veröffentlichung
- `build/live.py` – prüft danach, ob der neue Stand online und vollständig ist
- `garmin/` – Datenfeld für Garmin-Edge-Radcomputer, das die Brunnen offline anzeigt ([Anleitung](garmin/ANLEITUNG.md))
- `.github/workflows/pruefung.yml` – testet Pull Requests, veröffentlicht nichts
- `.github/workflows/pages.yml` – aktualisiert die Daten jede Nacht und veröffentlicht per GitHub Pages

Die Website zeigt ganz Deutschland. Das Datenfeld ebenso.

## Bearbeitungsstand (23.12.2026)

- Online unter https://atfm.de (GitHub Pages, HTTPS). Eigene Meldungen und die OSM-Anmeldung sind nach
  Rückmeldungen aus dem Forum entfallen.
- Als Lücke zählen `bottle`, `seasonal` und `fee`, weil MapComplete diese bei Trinkbrunnen abfragt.
- Daten: rund 11.700 Trinkwasserstellen in 396 von 401 Kreisen, nächtlich aktualisiert. Sind sie
  auffällig unvollständig, bricht das Update ab und der alte Stand bleibt online.
- Offen: weitere Rückmeldungen im Forum abwarten.
- Impressum und Datenschutzerklärung sind online. Name und Anschrift setzt `build/legal.py` beim
  Veröffentlichen aus den Repository-Secrets ein, sie stehen nicht im Git-Verlauf.
- Schrift und Leaflet liegen in `site/vendor/`; von Dritten lädt die Seite nur die Kartenkacheln.

- Abstimmung mit der Community: [Vorstellung im Forum](https://community.openstreetmap.org/t/151803),
  [Projektseite im Wiki](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/atfm.de)

- Enthalten sind alle `amenity=drinking_water` sowie Quellen, Wasserhähne, Grundwasserbrunnen und `amenity=fountain` mit
  `drinking_water=yes` (Kennzeichen `e`), soweit sie öffentlich sind und nicht direkt neben einem vorhandenen Eintrag liegen.
  Camping- und Wohnmobilplätze, Toiletten und Wasserwerke sind nicht dabei.
- Alle Einträge stammen aus OpenStreetMap. `build/ergaenzungen.json` (eigene Ergänzungen) ist zurzeit leer.
  Angaben aus OSM haben Vorrang.

### So laufen die Aktualisierungen

- **Jede Nacht nur die Änderungen** (rund 6 MB) statt des kompletten Auszugs (rund 4,9 GB).
- **Nachholen:** Der Zwischenstand am Release `datenstand` merkt sich die letzte verarbeitete
  Änderung. Fällt ein Lauf aus, arbeitet der nächste alle fehlenden Tage nach. Morgens gibt es einen zweiten Versuch.
- **Gesamtdownload:** einmal im Jahr, außerdem automatisch, wenn der Zwischenstand fehlt, die Geofabrik
  die nötigen Änderungen nicht mehr anbietet (nach etwa vier Monaten) oder sich laut amtlicher Liste die Kreise geändert haben. Von Hand: Actions → „Run workflow“ → Gesamtdownload.
- **Kreisgrenzen und Friedhöfe** ändern sich nur mit dem Gesamtdownload. Brunnen auf Friedhöfen bekommen das Kennzeichen `c`,
  weil dort viele Hähne nur zum Gießen da sind; auf der Karte und im Datenfeld sind sie deshalb erst einmal ausgeblendet und lassen sich einschalten.
- **Warnung:** Sind die Daten älter als drei Tage, schlägt der Lauf fehl und GitHub verschickt eine E-Mail.

## Regeln und Lizenzen (geprüft am 21.12.2026)

### Programmcode und Anleitungen

[PolyForm Noncommercial 1.0.0](LICENSE.md): Nutzen, ändern und weitergeben ist für nicht kommerzielle Zwecke erlaubt.
Jede kommerzielle Nutzung braucht eine eigene Erlaubnis, Anfragen an kontakt@atfm.de. Das ist keine Open-Source-Lizenz
im engeren Sinn. Sie gilt nicht für die Daten, die Schrift, Leaflet und das Foto; dafür gelten die Lizenzen weiter unten.

### OpenStreetMap

- **Lesen, automatisch: erlaubt.** Die Daten stehen unter der ODbL und kommen aus den täglichen
  Auszügen von Geofabrik, nicht aus der Bearbeitungs-API oder von öffentlichen Overpass-Servern.
- **Schreiben: macht atfm.de nicht.** Bearbeitet wird in MapComplete, mit eigenem OSM-Konto.
- **Kartenkacheln** von tile.openstreetmap.org nach der
  [Nutzungsrichtlinie](https://operations.osmfoundation.org/policies/tiles/): Quellenangabe auf der Karte,
  kein Vorabladen, Referer wird mitgesendet. Es gibt keine Verfügbarkeitsgarantie.
- **Marke:** OpenStreetMap ist eine Marke der OpenStreetMap Foundation; dieses Projekt ist unabhängig.

### Daten

**Aus OpenStreetMap abgeleitet:** © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright),
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/), bezogen über die [Geofabrik](https://download.geofabrik.de/).
Das gilt für
- `site/data/fountains.json` (Brunnen) und die daraus erzeugten Dateien `index.json` und `land-*.json`,
- `site/data/orte.json` (Orte für die Suche),
- `site/data/kreise.json` (Kreisgrenzen, vereinfacht),
- `garmin/resources/jsonData/` (Brunnen im Datenfeld, Auswahl),
- den Zwischenstand am Release `datenstand`.

**Fläche und Einwohner der Kreise** (`site/data/kreiszahlen.json`), nicht unter ODbL: © Daten (im Auftrag der Herausgebergemeinschaft
Statistische Ämter des Bundes und der Länder), Quelle: Statistisches Bundesamt (Destatis),
[Gemeindeverzeichnis GV-ISys](https://www.destatis.de/DE/Themen/Laender-Regionen/Regionales/Gemeindeverzeichnis/_inhalt.html),
Gebietsstand siehe Datei. Vervielfältigung und Verbreitung mit Quellenangabe gestattet.
**Daten geändert:** Gemeinden zu Kreisen zusammengezählt; die Werte je Einwohner und je Fläche auf atfm.de sind eigene Berechnungen.

### Schrift und Software

[Overpass](https://github.com/RedHatOfficial/Overpass) (SIL Open Font License 1.1) und
[Leaflet](https://leafletjs.com) 1.9.4 (BSD-2-Clause), Lizenztexte in `site/vendor/`.

### Foto

`site/img/tropfen-*.jpg`: [„Water drop impact on a water-surface (2)“](https://commons.wikimedia.org/w/index.php?curid=29803978)
von Davide Restivo, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).
Verkleinert, auf der Seite beschnitten und teilweise abgedunkelt; die bearbeitete Fassung steht unter derselben Lizenz.
