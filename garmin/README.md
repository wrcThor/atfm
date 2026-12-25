# Trinkbrunnen – Datenfeld für Garmin Edge

Connect-IQ-Datenfeld, das offline den nächsten Trinkbrunnen in Deutschland anzeigt und beim Annähern einen Ton gibt.
Es funktioniert auch ohne Navigation: bei spontanen Fahrten, Umwegen und Umleitungen.

**➜ [Benutzeranleitung](ANLEITUNG.md)**

Status: Testversion, auf mehreren Fahrten mit dem Edge 1050 erprobt. Die übrigen Modelle aus `manifest.xml` sind
**nur im Simulator getestet**. Was auf welchem Modell geht, steht in der [Anleitung](ANLEITUNG.md).

## Aufbau

| Datei | Aufgabe |
|---|---|
| `source/FountainField.mc` | Anzeige, Antippen, Auswahl „Favorit / Navigation“ |
| `source/FountainGuide.mc` | verbindet Suche, Alarm und Fahrtrichtung (aus den eigenen Positionen) |
| `source/FountainFinder.mc` | sucht den nächsten Brunnen in den Blöcken der Umgebung (12, bei Bedarf 25 oder 50 km) |
| `source/AlarmTracker.mc` | ein Ton je Brunnen, erkennt vorbeigefahrene Brunnen |
| `source/AlarmSettings.mc` | Einstellungsmenü auf dem Gerät |
| `source/FountainTests.mc` | Unit-Tests |
| `source/TileTable.mc`, `resources/jsonData/` | Brunnendaten in 80 Blöcken mit etwa gleich vielen Brunnen, automatisch erzeugt |
| `tools/build_fountains.py` | erzeugt die Blöcke und `source/NearestTests.mc` aus `../site/data/fountains.json` |

## Bauen

Voraussetzung: [Connect IQ SDK](https://developer.garmin.com/connect-iq/sdk/) (entwickelt mit 9.3.1) mit den Geräteprofilen aus `manifest.xml` und ein eigener Entwicklerschlüssel.

```sh
cd garmin
monkeyc -f monkey.jungle -d edge1050 -o TRINKBRUNNEN.PRG -y /pfad/zum/developer_key.der
```

Tests im Simulator:

```sh
monkeyc -f monkey.jungle -d edge1050 -o test.prg -y /pfad/zum/developer_key.der --unit-test
monkeydo test.prg edge1050 -t
```

## Brunnendaten erneuern

```sh
git pull
python3 garmin/tools/build_fountains.py
```

Danach neu bauen. Die Filterregeln stehen am Anfang des Skripts: Nicht trinkbare und stillgelegte Brunnen werden ausgelassen,
saisonale und eingeschränkt zugängliche nur gekennzeichnet.

## Fehlersuche

Liegt auf dem Edge eine leere Datei `GARMIN/Apps/LOGS/TRINKBRUNNEN.TXT`, schreibt das Datenfeld ein Protokoll hinein.
Es enthält keine Koordinaten, aber Uhrzeiten und die Kennungen der Brunnen in deiner Nähe. Daraus lässt sich ungefähr ablesen, wo du warst. Lösche die Datei nach dem Test und veröffentliche sie nicht.

## Lizenz des Programmcodes

[PolyForm Noncommercial 1.0.0](../LICENSE.md), nur für nicht kommerzielle Zwecke.

## Lizenz der Daten

Die Dateien in `resources/jsonData/` sind aus OpenStreetMap abgeleitet: © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright),
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
