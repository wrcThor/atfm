# Trinkbrunnen auf dem Garmin Edge – Anleitung

Das Datenfeld **Trinkbrunnen** zeigt dir während der Fahrt den nächsten Trinkbrunnen: Name, Entfernung und Richtung.
Kommst du in die Nähe, gibt es einen Ton. Alles funktioniert **ohne Handy und ohne Internet**.

| | |
|---|---|
| **Gerät** | Garmin Edge 1050 |
| **Gebiet** | Rheinland-Pfalz und Hessen, 1.230 Brunnen |
| **Datenstand** | 21. Dezember 2026, aus OpenStreetMap |
| **Status** | Testversion |

**Inhalt:** [Das Wichtigste](#das-wichtigste-in-kürze) · [Installieren](#installieren) · [Einrichten](#auf-einer-datenseite-einrichten) · [Anzeige](#die-anzeige) · [Ton](#wann-der-ton-kommt) · [Antippen](#antippen-details-und-speichern) · [Hinfahren](#zum-brunnen-navigieren) · [Einstellungen](#einstellungen) · [Probleme](#wenn-etwas-nicht-klappt) · [Grenzen](#gut-zu-wissen)

## Das Wichtigste in Kürze

1. Datei `TRINKBRUNNEN.PRG` auf den Edge in den Ordner `GARMIN/Apps` kopieren.
2. Das Feld auf einer Datenseite einfügen. Ein kleines Feld genügt; nur wenn du Details zu den Brunnen lesen möchtest, sollte es die ganze Bildschirmbreite nutzen.
3. Losfahren. Der Pfeil zeigt zum nächsten Brunnen, bei 2 km Entfernung ertönt ein Ton und das Feld wird blau.
4. Einmal tippen zeigt die Details. Noch einmal tippen speichert den Brunnen, damit du dorthin navigieren kannst.

## Installieren

> Eine fertige Datei zum Herunterladen gibt es noch nicht. Du kannst sie [selbst bauen](README.md#bauen).

**Windows**
1. Edge mit dem USB-Kabel verbinden. Er erscheint unter „Dieser PC“.
2. `TRINKBRUNNEN.PRG` in den Ordner `GARMIN/Apps` kopieren.
3. Edge auswerfen und abziehen.

**Mac**
1. Ein Programm für die MTP-Übertragung öffnen, zum Beispiel [OpenMTP](https://openmtp.ganeshrvel.com). Der Finder zeigt den Edge nicht an.
2. Edge mit dem USB-Kabel verbinden. Findet das Programm ihn nicht, beende Garmin Express vollständig.
3. `TRINKBRUNNEN.PRG` in den Ordner `GARMIN/Apps` kopieren und den Edge abziehen.

**Neue Version:** die alte Datei einfach ersetzen.
**Entfernen:** `TRINKBRUNNEN.PRG` aus `GARMIN/Apps` löschen.

## Auf einer Datenseite einrichten

1. Im Hauptmenü das Menüsymbol und dann **Aktivitätsprofile** wählen.
2. Dein Profil wählen, zum Beispiel „Rennrad“.
3. **Datenseiten > Hinzufügen > Datenseite** wählen.
4. In der Kategorie **Connect IQ** das Feld **Trinkbrunnen** auswählen, dazu deine übrigen Felder.
5. Mit den Pfeilen ein Layout wählen und bestätigen.

**Wie groß soll das Feld sein?**
- **Nur Richtung und Entfernung:** Ein kleines Feld reicht. In sehr flachen oder schmalen Feldern entfällt der Name.
- **Auch Details lesen:** Nimm die ganze Bildschirmbreite, sonst passen die Angaben beim Antippen nicht hinein. Gut geeignet sind drei Felder untereinander.

## Die Anzeige

<img src="bilder/anzeige.png" width="360" alt="Blaues Feld mit Name, Richtungspfeil und Entfernung 350 m">

*Nachgezeichnete Darstellung, auf dem Gerät weicht die Schrift leicht ab.*

- **Oben:** der Name. Hat ein Brunnen keinen, steht dort Art und Ort, zum Beispiel „Brunnen Bodenheim“.
- **Rechts:** die Entfernung in Luftlinie.
- **Links:** der Pfeil zum Brunnen.
- **Blauer Hintergrund:** Der Brunnen liegt im Warnradius.

**So liest du den Pfeil:** Er zeigt die Richtung **von dir aus gesehen**, nach oben heißt also geradeaus.
Ein Ring um den Pfeil bedeutet, dass deine Fahrtrichtung noch nicht bekannt ist. Dann ist oben Norden.
Nach etwa 12 Metern Fahrt verschwindet der Ring.

<img src="bilder/pfeil.png" width="480" alt="Fünf Pfeile: geradeaus, rechts, schräg links, hinter dir, mit Ring gilt oben gleich Norden">

**Zeichen hinter dem Namen**

| Zeichen | Bedeutung |
|---|---|
| `*` | Nur saisonal in Betrieb, im Winter meist abgestellt |
| `!` | Eingeschränkter Zugang (zum Beispiel nur für Kunden) oder kostenpflichtig, oder das Wasser ist nur bedingt trinkbar |

**Meldungen**

| Text | Bedeutung |
|---|---|
| `kein GPS` | Der Edge kennt deine Position noch nicht. Warte im Freien kurz ab. |
| `kein Brunnen` | In deiner Umgebung ist keiner gespeichert, zum Beispiel außerhalb von Rheinland-Pfalz und Hessen. |

## Wann der Ton kommt

- **Einmal pro Brunnen,** sobald er im Warnradius liegt. Voreingestellt sind 2 km.
- **Mehrere Brunnen dicht beieinander:** Zwischen zwei Tönen liegt mindestens eine Minute. Kommt in dieser Zeit ein weiterer Brunnen dazu, bleibt er stumm.
- **Vorbeigefahren:** Warst du auf 60 m heran und entfernst dich danach um mehr als 100 m, zeigt das Feld den nächsten Brunnen.
- **Auf dem Rückweg** meldet er sich wieder, wenn du zwischendurch weiter entfernt warst als der Warnradius plus 1 km, bei 2 km Warnradius also mehr als 3 km. Kehrst du früher um, bleibt er stumm und ausgeblendet.

## Antippen: Details und Speichern

**Einmal tippen** zeigt 20 Sekunden lang, was über den Brunnen bekannt ist: Flaschen füllen, Winterbetrieb, Kosten,
Rollstuhl, Zugang, Öffnungszeiten, Betreiber und letzte Prüfung. Was in OpenStreetMap fehlt, steht am Ende unter „Unbekannt“.

<img src="bilder/details.png" width="360" alt="Detailansicht mit Kosten, Rollstuhl, Betreiber und unbekannten Angaben">

**Noch einmal tippen,** solange die Details zu sehen sind, speichert den Brunnen als Ort auf dem Edge.

<img src="bilder/gespeichert.png" width="360" alt="Bestätigung: Gespeichert, Dorthin fahren: Navigation, Favoriten">

## Zum Brunnen navigieren

Ein Datenfeld darf auf dem Edge selbst keine Navigation starten. Deshalb geht es in zwei Schritten:

1. Brunnen mit zweimal Tippen speichern, siehe oben.
2. Auf dem Edge **Navigation > Favoriten** öffnen, den Brunnen wählen und mit **Los!** starten.

Gespeicherte Brunnen bleiben auf dem Edge. Löschen kannst du sie ebenfalls unter **Navigation > Favoriten**.

## Einstellungen

Auf dem Edge im Aktivitätsmenü unter **Datenfelder > Trinkbrunnen**:

| Einstellung | Auswahl | Voreinstellung |
|---|---|---|
| **Warnradius** | Aus oder 0,5 bis 5 km in Stufen von 0,5 km | 2 km |
| **Saisonale im Winter** | an oder aus | aus |

- **Warnradius einstellen:** Zieh den Regler, tippe auf die Leiste oder nutze **-** und **+**. **Fertig** führt zurück.
- **Welcher Warnradius?** 2 km passen für die meisten Touren. In der Stadt sind 0,5 oder 1 km sinnvoller, in dünn besiedelten Gegenden bis zu 5 km.
- **„Aus“** schaltet den Ton und die blaue Farbe ab. Der nächste Brunnen wird weiter angezeigt.
- **„Saisonale im Winter“** gilt von November bis März. Bei „aus“ sind saisonale Brunnen ausgeblendet, weil sie dann meist abgestellt sind. Bei „an“ werden sie trotzdem angezeigt.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Das Feld fehlt in der Liste | Prüfe, ob `TRINKBRUNNEN.PRG` direkt in `GARMIN/Apps` liegt, und starte den Edge neu. |
| Kein Ton | Töne am Edge einschalten: Menüsymbol, dann **System > Töne**. Prüfe auch, ob der Warnradius auf „Aus“ steht. |
| Der Pfeil zeigt in eine unerwartete Richtung | Er zeigt die Luftlinie, nicht den Straßenverlauf. Nach dem Abbiegen braucht er einige Meter. |
| Tippen bewirkt nichts | Details gibt es nur, wenn gerade ein Brunnen angezeigt wird. Tippe mitten auf das Feld. |
| „Nicht gespeichert“ | Der Edge hat den Ort nicht angenommen. Lösche nicht mehr benötigte Favoriten und versuche es erneut. |
| Ein bekannter Brunnen fehlt | Er ist vielleicht saisonal und ausgeblendet, nicht als trinkbar eingetragen oder fehlt noch in OpenStreetMap. |

## Gut zu wissen

- **Keine Garantie.** Ob ein Brunnen läuft und das Wasser trinkbar ist, siehst du erst vor Ort. Achte auf Schilder und nimm auf langen Touren eine Reserve mit.
- **Nicht dabei** sind Brunnen, die in OpenStreetMap als „kein Trinkwasser“, „nicht amtlich als Trinkwasser ausgewiesen“, Gießwasser, stillgelegt oder defekt eingetragen sind oder bei denen ein Hinweistext dort Zweifel am Wasser nahelegt.
- **Die Daten sind fest eingebaut.** Neue Brunnen kommen erst mit einer neuen Version des Datenfelds auf den Edge.
- **Privatsphäre:** Das Datenfeld hat keinen Internetzugriff und sendet nichts. Deine Position verlässt den Edge dadurch nicht.
- **Während der Fahrt** gilt: Straße vor Display. Details am besten im Stehen lesen.

**Angaben ergänzen:** Auf [atfm.de](https://atfm.de) siehst du, was bei welchem Brunnen fehlt, und kommst von dort direkt zum Eintragen.

---

Brunnendaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Garmin, Edge und Connect IQ sind Marken von Garmin Ltd. oder deren Tochtergesellschaften. Dieses Projekt ist unabhängig und wird von Garmin weder betrieben noch unterstützt.
