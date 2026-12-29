# Trinkbrunnen auf dem Garmin Edge – Anleitung

> **Privates, kostenloses Hobbyprojekt ohne Gewinnerzielungsabsicht.** Die Daten stammen aus OpenStreetMap.
> Ich prüfe weder die Wasserqualität noch, ob die Angaben richtig oder aktuell sind. Ob ein eingetragener Brunnen wirklich Trinkwasser führt, kann ich nicht garantieren. **Maßgeblich ist die Beschilderung vor Ort. Nutzung auf eigene Verantwortung.**

Das Datenfeld **Trinkbrunnen** zeigt dir während der Fahrt den nächsten Trinkbrunnen: Name, Entfernung und Richtung.
Kommst du in die Nähe, gibt es einen Ton. Alles direkt auf dem Edge, **ohne Handy, ohne Internet und ohne geplante Strecke.**

| | |
|---|---|
| **Geräte** | Garmin Edge 540, 550, 840, 850, 1040, 1050, 1060, Explore 3, Explore 3 Plus und MTB |
| **Gebiet** | ganz Deutschland, rund 10.000 Brunnen |
| **Datenstand** | 23. Dezember 2026, aus OpenStreetMap |
| **Status** | Testversion |

**Was kann welches Modell?**

| Modell | Name, Pfeil, Entfernung, Ton | Antippen: Details, Favorit, Navigation | Getestet |
|---|---|---|---|
| Edge 1050 | ja | ja | auf dem Gerät und unterwegs |
| Edge 840, 850, 1040, 1060, Explore 3, Explore 3 Plus | ja | ja | nur im Simulator |
| Edge 540, 550, MTB (ohne Touchscreen) | ja | **nein** | nur im Simulator |

Auf Modellen ohne Touchscreen kannst du auch **keine Warnhinweise lesen**. Ein `!` hinter dem Namen zeigt wie auf allen Modellen, dass es einen gibt ([Bedeutung](#was-das-ausrufezeichen-bedeutet)).
Sieh dann auf [atfm.de](https://atfm.de) nach. Wähle auf diesen Modellen ein Feld in voller Breite, sonst kann das Zeichen fehlen.
Eine eigene Fassung lief auch auf dem Edge 1000, sie ist nicht im Shop. Läuft etwas auf deinem Modell nicht? Schreib an kontakt@atfm.de.

**Inhalt:** [Vorteile](#was-ist-der-vorteil) · [Das Wichtigste](#das-wichtigste-in-kürze) · [Installieren](#installieren) · [Einrichten](#auf-einer-datenseite-einrichten) · [Anzeige](#die-anzeige) · [Ton](#wann-der-ton-kommt) · [Antippen](#antippen-favorit-oder-navigation) · [Favoriten](#gespeicherte-brunnen) · [Einstellungen](#einstellungen) · [Probleme](#wenn-etwas-nicht-klappt) · [Grenzen](#gut-zu-wissen)

## Was ist der Vorteil?

> **Direkt auf dem Edge, ohne Handy, ohne Internet und ohne geplante Strecke, mit automatischem Ton.**

Das Feld funktioniert auch, wenn keine Navigation läuft. Alle Brunnen sind auf dem Edge gespeichert, und
gesucht wird immer von deiner aktuellen Position aus. Deshalb hilft es dir auch

- bei spontanen Fahrten ohne Ziel,
- bei ungeplanten Umwegen und Umleitungen,
- im Funkloch oder ohne Handy.

Vergleichbare Datenfelder, die wir gefunden haben, brauchen unterwegs Internet oder eine vorher geplante Strecke. Handy-Apps
finden Brunnen teils auch offline, bringen sie aber nur mit einer geplanten Strecke auf den Radcomputer (Stand Dezember 2026).

## Das Wichtigste in Kürze

1. Datei `TRINKBRUNNEN.PRG` auf den Edge in den Ordner `GARMIN/Apps` kopieren.
2. Das Feld auf einer Datenseite einfügen. Ein kleines Feld genügt; nur wenn du Details zu den Brunnen lesen möchtest, sollte es die ganze Bildschirmbreite und mindestens die halbe Höhe nutzen.
3. Losfahren. Der Pfeil zeigt zum nächsten Brunnen, bei 2 km Entfernung ertönt ein Ton und das Feld wird blau.
4. Einmal tippen, dann wählen: **Favorit** speichert den Brunnen, **Navigation** führt dich hin.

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
- **Auch Details lesen (empfohlen):** Wähle das Feld so groß, dass die Details vollständig angezeigt werden, also die ganze Bildschirmbreite und mindestens die halbe Höhe. Nur dann siehst du alle Angaben und Warnungen aus OpenStreetMap. Steht unten „Privates Hobbyprojekt, Daten: OpenStreetMap“, ist alles zu sehen. Fehlt diese Zeile, nimm die ganze Bildschirmseite.
- **Abgeschnittene Texte:** Je nach Garmin-Modell und Feldgröße können Texte abgeschnitten sein oder ganz fehlen, auch Warnhinweise. Fehlt ein Warnhinweis, heißt das also nicht, dass das Wasser zum Trinken geeignet ist. Maßgeblich ist die Beschilderung vor Ort.
- **Bei drei Feldern untereinander** können die letzten Zeilen fehlen, ohne dass das Feld darauf hinweist. In noch kleineren Feldern erscheint beim Antippen nur die Auswahl „Favorit / Navigation“, ohne Angaben und Warnungen.

## Die Anzeige

<img src="bilder/anzeige.png" width="360" alt="Blaues Feld mit Name, Richtungspfeil und Entfernung 350 m">

*Nachgezeichnete Darstellung, auf dem Gerät weicht die Schrift leicht ab.*

- **Oben:** der Name. Hat ein Brunnen keinen, steht dort Art und Ort, zum Beispiel „Brunnen Bodenheim“ oder „Friedhof Bodenheim“.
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
| `!` | Achtung, zu diesem Brunnen gibt es einen Hinweis, siehe unten |

### Was das Ausrufezeichen bedeutet

Das `!` steht auf allen Modellen aus denselben Gründen hinter dem Namen:

| Grund | Was du tun solltest |
|---|---|
| **Eingeschränkter Zugang:** privat, nur für Kunden, nur mit Erlaubnis | Vorher fragen oder zum nächsten Brunnen fahren |
| **Kostenpflichtig** | Kleingeld bereithalten |
| **Heilwasser** | Die Höchstmenge auf dem Schild beachten |
| **Friedhof, Trinkbarkeit unbestätigt** (nur, wenn du Friedhöfe eingeschaltet hast) | Nur trinken, wenn das Schild vor Ort es erlaubt |

**Den Grund nachlesen:**

- **Mit Touchscreen:** Tippe das Feld an. Der Grund steht in den Details, Warnungen zum Wasser ganz oben.
- **Ohne Touchscreen (Edge 540, 550, MTB):** Suche den Brunnen auf [atfm.de](https://atfm.de). Am Edge lässt sich der Grund nicht anzeigen.

**Kein `!` heißt nicht, dass das Wasser geprüft ist.** In schmalen Feldern kann das Zeichen bei langen Namen fehlen, und nicht jeder Hinweis steht in OpenStreetMap. Maßgeblich ist die Beschilderung vor Ort. Fehlt ein Schild oder bist du unsicher, trink das Wasser nicht. Nutzung auf eigene Verantwortung.

**Meldungen**

| Text | Bedeutung |
|---|---|
| `kein GPS` | Der Edge kennt deine Position noch nicht oder hat gerade keinen Empfang. Warte im Freien kurz ab. |
| `kein Brunnen` | Im Umkreis von 50 km ist keiner gespeichert, zum Beispiel weit außerhalb von Deutschland. |

## Wann der Ton kommt

- **Einmal pro Brunnen,** sobald er im Warnradius liegt. Voreingestellt sind 2 km.
- **Mehrere Brunnen dicht beieinander:** Zwischen zwei Tönen liegt mindestens eine Minute. Kommt in dieser Zeit ein weiterer Brunnen dazu, bleibt er zunächst stumm. Der Ton wird nachgeholt, wenn du nach Ablauf der Minute näher als 500 m bist und weiter auf ihn zufährst.
- **Vorbeigefahren:** Warst du auf 60 m heran und entfernst dich danach um mehr als 200 m, zeigt das Feld den nächsten Brunnen.
- **Umgedreht?** Fährst du zu einem Brunnen zurück, erscheint er ohne Ton wieder, sobald du näher als 300 m bist.
- **Auf dem Rückweg** meldet er sich wieder mit Ton, wenn du zwischendurch weiter entfernt warst als der Warnradius plus 1 km, bei 2 km Warnradius also mehr als 3 km.

## Antippen: Favorit oder Navigation

**Einmal tippen** zeigt 20 Sekunden lang, was über den Brunnen bekannt ist: Flaschen füllen, Winterbetrieb, Kosten,
Rollstuhl, Zugang, Öffnungszeiten, Betreiber und Stand des Eintrags in OpenStreetMap („OSM-Stand“). Ganz oben stehen Warnungen, zum Beispiel „Achtung: Friedhof, Trinkbarkeit unbestätigt“, danach der Hinweis, dass nichts davon geprüft ist. Was in OpenStreetMap fehlt, steht am Ende unter „Unbekannt“.
Darunter hast du die Wahl:

- **Favorit** speichert den Brunnen als Ort auf dem Edge.
- **Navigation** führt dich direkt hin. Läuft schon eine Navigation, fragt der Edge vorher nach.

<img src="bilder/details.png" width="360" alt="Detailansicht mit den Schaltflächen Favorit und Navigation">

**In kleinen Feldern** erscheint nur die Auswahl, ohne Details:

<img src="bilder/auswahl-klein.png" width="180" alt="Kleines Feld mit den Schaltflächen Favorit und Navigation">

**Wieder schließen:** Tippe auf den Text oberhalb der Schaltflächen, oder warte 20 Sekunden. In kleinen Feldern gibt es keinen Text,
dort schließt sich die Auswahl nur von selbst. Auch in halber Bildschirmbreite ist jede Schaltfläche gut einen Zentimeter breit.

## Gespeicherte Brunnen

Zu einem gespeicherten Brunnen kommst du später über **Navigation > Favoriten**: Brunnen wählen und mit **Los!** starten.
Dort kannst du ihn auch wieder löschen.

## Einstellungen

So kommst du auf dem Edge dorthin:

1. Öffne die Einstellungen der Datenseite über das **Zahnrad**.
2. Wähle **Connect IQ-Datenfelder > Trinkbrunnen**.

| Einstellung | Auswahl | Voreinstellung |
|---|---|---|
| **Wichtiger Hinweis** | nur Anzeige: privates Hobbyprojekt, Wasserqualität und Angaben ungeprüft | – |
| **Warnradius** | Aus, 1, 2, 3, 4 oder 5 km | 2 km |
| **Saisonale im Winter** | an oder aus | aus |
| **Auf Friedhöfen** | an oder aus | aus |
| **Brunnendaten** | nur Anzeige: Quelle und Stand | – |
| **Version** | nur Anzeige: Jahr, Monat, laufende Nummer, siehe [Änderungen](AENDERUNGEN.md) | – |

- **Warnradius einstellen:** Tippe auf **Warnradius** und dann auf den gewünschten Wert. Die Auswahl gilt sofort, und du kommst zurück ins Menü.
- **Welcher Warnradius?** 2 km passen für die meisten Touren. In der Stadt ist 1 km sinnvoller, in dünn besiedelten Gegenden bis zu 5 km.
- **„Aus“** schaltet den Ton und die blaue Farbe ab. Der nächste Brunnen wird weiter angezeigt.
- **„Saisonale im Winter“** gilt von November bis März. Bei „aus“ sind saisonale Brunnen ausgeblendet, weil sie dann meist abgestellt sind. Bei „an“ werden sie trotzdem angezeigt.
- **„Auf Friedhöfen“:** Viele Wasserhähne auf Friedhöfen sind nur zum Gießen gedacht. Steht in OpenStreetMap nicht ausdrücklich, dass das Wasser trinkbar ist, weisen die Details darauf hin. Deshalb sind alle Wasserstellen auf Friedhöfen ab Werk ausgeblendet. Mit „an“ werden sie angezeigt, das sind rund 2.000 zusätzlich.

## Wenn etwas nicht klappt

| Problem | Lösung |
|---|---|
| Das Feld fehlt in der Liste | Prüfe, ob `TRINKBRUNNEN.PRG` direkt in `GARMIN/Apps` liegt, und starte den Edge neu. |
| Kein Ton | Töne am Edge einschalten: Menüsymbol, dann **System > Töne**. Prüfe auch, ob der Warnradius auf „Aus“ steht. |
| Der Pfeil zeigt in eine unerwartete Richtung | Er zeigt die Luftlinie, nicht den Straßenverlauf. Nach dem Abbiegen braucht er einige Meter. |
| Tippen bewirkt nichts | Details gibt es nur, wenn gerade ein Brunnen angezeigt wird. Tippe mitten auf das Feld. |
| „Nicht gestartet“ beim Tippen auf Navigation | Speichere den Brunnen als Favorit und starte die Navigation über **Navigation > Favoriten**. |
| „Nicht gespeichert“ | Der Edge hat den Ort nicht angenommen. Lösche nicht mehr benötigte Favoriten und versuche es erneut. |
| Ein bekannter Brunnen fehlt | Er ist vielleicht saisonal oder auf einem Friedhof und deshalb ab Werk ausgeblendet (siehe [Einstellungen](#einstellungen)), nicht als trinkbar eingetragen, eine ungeprüfte Quelle oder fehlt noch in OpenStreetMap. |

## Gut zu wissen

- **Keine Garantie.** Ob ein Brunnen läuft und ob sein Wasser zum Trinken gedacht ist, zeigt nur die Beschilderung vor Ort. Bist du unsicher, trink das Wasser nicht. Nimm auf langen Touren eine Reserve mit.
- **Haftung.** Für Schäden hafte ich nur bei Vorsatz und grober Fahrlässigkeit. Die Haftung für Schäden an Leben, Körper oder Gesundheit und zwingende gesetzliche Ansprüche bleiben unberührt.
- **Quellen und Grundwasserbrunnen**, die in OpenStreetMap nur den Zusatz „Trinkwasser: ja“ haben, stehen auf [atfm.de](https://atfm.de), aber nicht im Datenfeld. Oft wird das Wasser dort nicht geprüft, oder du kommst nicht heran.
- **Nicht dabei** sind außerdem Brunnen, die in OpenStreetMap als „kein Trinkwasser“, „nur bedingt trinkbar“, „unbehandelt“, „auf eigene Gefahr“, „nicht amtlich als Trinkwasser ausgewiesen“, Gießwasser, stillgelegt oder defekt eingetragen sind oder bei denen ein Hinweistext dort Zweifel am Wasser nahelegt.
- **Die Daten sind fest eingebaut.** Neue Brunnen kommen erst mit einer neuen Version des Datenfelds auf den Edge.
- **Privatsphäre:** Das Datenfeld hat keinen Internetzugriff und sendet nichts. Deine Position verlässt den Edge dadurch nicht.
- **Während der Fahrt** gilt: Straße vor Display. Bedienung und Einstellungen nur im Stand – nicht während der Fahrt. Achte stets auf den Straßenverkehr.

**Angaben ergänzen:** Auf [atfm.de](https://atfm.de) siehst du, was bei welchem Brunnen fehlt, und kommst von dort direkt zum Eintragen.

---

Brunnendaten © [OpenStreetMap-Mitwirkende](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
Garmin, Edge und Connect IQ sind Marken von Garmin Ltd. oder deren Tochtergesellschaften. Dieses Projekt ist unabhängig und wird von Garmin weder betrieben noch unterstützt.
