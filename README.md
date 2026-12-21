# atfm.de – Alle Trinkbrunnen für morgen

Übersicht der Trinkbrunnen in Rheinland-Pfalz und Hessen, nach Kreisen gruppiert,
mit einem einfachen Weg, fehlende Angaben zu melden. Meldungen gehen nach
OpenStreetMap: ohne Anmeldung als öffentlicher Hinweis (Note), mit OSM-Konto als
Änderung unter dem eigenen Namen (Hashtag `#atfm`).

- `site/` – die statische Website (Leaflet, kein Server)
- `build/fetch.py` – holt die Daten aus den täglichen Geofabrik-Auszügen (Python-Standardbibliothek und `osmium-tool`)
- `.github/workflows/pages.yml` – aktualisiert die Daten jede Nacht und veröffentlicht per GitHub Pages

## Bearbeitungsstand (21.12.2026)

- Online unter https://atfm.de (GitHub Pages, HTTPS). Die Seite läuft im **Testbetrieb**
  (`MODE: "test"` in `site/config.js`): Meldungen werden nur angezeigt, nichts geht an OpenStreetMap.
- Daten: 1.280 Brunnen in 63 Kreisen, nächtlich aus den Geofabrik-Auszügen. Sind sie
  auffällig unvollständig, bricht das Update ab und der alte Stand bleibt online.
- Offen vor dem Echtbetrieb:
  1. Anwendung auf openstreetmap.org registrieren (OAuth 2) und `CLIENT_ID` eintragen, Anmeldung testen
  2. Projektseite im OpenStreetMap-Wiki anlegen und das Vorhaben im deutschen Community-Forum
     vorstellen, mindestens zwei Wochen vor dem Start (Organised Editing Guidelines)
  3. Mehrere Änderungen einer Person in einem Änderungssatz sammeln statt einer pro Brunnen
  4. Impressum, Datenschutzerklärung und Kontaktadresse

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

### Foto

`site/img/tropfen-*.jpg`: [„Water drop impact on a water-surface (2)“](https://commons.wikimedia.org/w/index.php?curid=29803978)
von Davide Restivo, [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/).
Verkleinert, auf der Seite beschnitten und teilweise abgedunkelt; die bearbeitete Fassung steht unter derselben Lizenz.
