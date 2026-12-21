# atfm.de – Alle Trinkbrunnen für morgen

Übersicht der Trinkbrunnen in Rheinland-Pfalz und Hessen, nach Kreisen gruppiert,
mit einem einfachen Weg, fehlende Angaben zu melden. Meldungen gehen nach
OpenStreetMap: ohne Anmeldung als öffentlicher Hinweis (Note), mit OSM-Konto als
Änderung unter dem eigenen Namen (Hashtag `#atfm`).

- `site/` – die statische Website (Leaflet, kein Server)
- `build/fetch.py` – holt die Daten aus den täglichen Geofabrik-Auszügen (Python-Standardbibliothek und `osmium-tool`)
- `.github/workflows/pages.yml` – aktualisiert die Daten jede Nacht und veröffentlicht per GitHub Pages

Das Projekt ist ein Pilot für zwei Bundesländer. Bewährt er sich, sollen weitere folgen.

## Bearbeitungsstand (21.12.2026)

- Online unter https://atfm.de (GitHub Pages, HTTPS). Die Seite läuft im **Testbetrieb**
  (`MODE: "test"` in `site/config.js`): Meldungen werden nur angezeigt, nichts geht an OpenStreetMap.
- Daten: 1.280 Brunnen in 63 Kreisen, nächtlich aus den Geofabrik-Auszügen. Sind sie
  auffällig unvollständig, bricht das Update ab und der alte Stand bleibt online.
- Offen vor dem Echtbetrieb:
  1. Rückmeldungen der Community abwarten, frühester Start 18.01.2027 (Anmeldung ist eingerichtet und getestet)
  2. Eintrag in die [Liste der Organised-Editing-Aktivitäten](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities),
     zurückgestellt, bis das Forum bestätigt, dass er nötig ist
  3. Datenschutzerklärung um den Abschnitt zu Meldungen und Anmeldung ergänzen
  4. Senden gegen den Testserver von OpenStreetMap prüfen, dann den Entwicklungshinweis entfernen
- Mehrere Änderungen einer Person im selben Kreis landen in einem gemeinsamen Änderungssatz.
- Impressum und Datenschutzerklärung sind online. Name und Anschrift setzt `build/legal.py` beim
  Veröffentlichen aus den Repository-Secrets ein, sie stehen nicht im Git-Verlauf.
- Schrift und Leaflet liegen in `site/vendor/`; von Dritten lädt die Seite nur die Kartenkacheln.

- Abstimmung mit der Community: [Vorstellung im Forum](https://community.openstreetmap.org/t/151803),
  [Projektseite im Wiki](https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/atfm.de)

## Regeln und Lizenzen (geprüft am 21.12.2026)

- **Lesen, automatisch: erlaubt.** Die Daten stehen unter der ODbL und kommen aus den täglichen
  Auszügen von Geofabrik, nicht aus der Bearbeitungs-API oder von öffentlichen Overpass-Servern.
- **Schreiben, automatisch: machen wir nicht.** Automatische Änderungen brauchen vorher Dokumentation
  und Zustimmung der Community ([Regeln](https://wiki.openstreetmap.org/wiki/Automated_Edits_code_of_conduct)),
  automatisch erzeugte Hinweise sind [unerwünscht](https://wiki.openstreetmap.org/wiki/Notes).
  Jede Meldung sendet deshalb ein Mensch einzeln ab; es gibt kein Sammelkonto und keinen Bot.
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
