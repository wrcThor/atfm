# Eintrag im Connect IQ-Shop

Vorlage zum Einfügen. Gilt für die Version mit den Daten für ganz Deutschland, nicht für 2026.12.1.
Höchstens 4.000 Zeichen je Beschreibung. Vor dem Einreichen prüfen: Modelle, Anzahl der Brunnen, Datenstand und „Neu in dieser Version“.

## Schritt 1: Datei hochladen

| Feld | Eintrag |
|---|---|
| File Path | `TRINKBRUNNEN-Shop-<Version>.iq`, erzeugt mit `atfm shop` |
| App Version (höchstens 20 Zeichen) | dieselbe Version, zum Beispiel `2026.12.2` |
| Beta App | nicht ankreuzen |

Erst nach der Prüfung der Datei kommt Schritt 2 mit Texten und Bildern.

## Schritt 2: Angaben im Formular

| Feld | Eintrag |
|---|---|
| Name (Deutsch) | Trinkbrunnen Deutschland |
| Name (Englisch) | Drinking Fountains Germany |
| Art | Datenfeld |
| Entwicklername | atfm.de |
| Kontaktadresse, öffentlich | kontakt@atfm.de |
| Website | https://atfm.de |
| Quelltext | https://github.com/wrcThor/atfm |
| Preis, Spenden | kostenlos, keine Zahlungen, keine Spenden |
| Beta-App | nein |
| ANT+-Profile | keine |
| Regionen | alle; prüfen, dass Deutschland und die EU nicht ausgeschlossen sind |
| Symbol | `symbol-500.png` |
| Titelbild | `titelbild-de.png`, für Englisch `titelbild-en.png` |

## Beschreibung (Deutsch)

WICHTIG: Privates, kostenloses Hobbyprojekt ohne Gewinnerzielungsabsicht. Die Daten stammen aus OpenStreetMap. Ich prüfe weder die Wasserqualität noch, ob die Angaben richtig oder aktuell sind. Ob ein eingetragener Brunnen wirklich Trinkwasser führt, kann ich nicht garantieren. Maßgeblich ist die Beschilderung vor Ort. Nutzung auf eigene Verantwortung.

Zeigt dir während der Fahrt den nächsten Trinkbrunnen: Name, Entfernung und Richtung. Kommst du in die Nähe, gibt es einen Ton. Alles direkt auf dem Edge, ohne Handy, ohne Internet und ohne geplante Strecke.

Gesucht wird immer von deiner aktuellen Position aus. Das hilft auch bei spontanen Fahrten, bei Umwegen und Umleitungen und im Funkloch.

FUNKTIONEN
• Rund 11.700 Brunnen und Wasserhähne in ganz Deutschland, die in OpenStreetMap als Trinkwasserstelle eingetragen sind
• Pfeil zum Brunnen und Entfernung in Luftlinie
• Ton und blaues Feld, sobald ein Brunnen im Warnradius liegt (1 bis 5 km, abschaltbar)
• Antippen zeigt, was bekannt ist: Flaschen füllen, Winterbetrieb, Kosten, Rollstuhl, Öffnungszeiten (nur mit Touchscreen)
• Brunnen als Favorit speichern oder direkt dorthin navigieren (nur mit Touchscreen)
• Zeichen hinter dem Namen: „!“ = eingeschränkter Zugang, Kosten oder Warnung, „*“ = saisonal
• Ab Werk ausgeblendet, aber einschaltbar: Wasserstellen auf Friedhöfen (rund 2.000) und saisonale Brunnen im Winter

SO GEHT'S
Füge das Feld auf einer Datenseite hinzu, Kategorie „Connect IQ“. Für Pfeil und Entfernung reicht ein kleines Feld.

DETAILS LESEN
Wenn du unterwegs Details zu den Trinkbrunnen lesen möchtest, wähle ein großes Feld, auf dem Edge 1050 zum Beispiel eine halbe Bildschirmseite. Je nach Garmin-Modell und Feldgröße können Texte abgeschnitten sein oder ganz fehlen, auch Warnhinweise. Fehlt ein Warnhinweis, heißt das also nicht, dass das Wasser zum Trinken geeignet ist. Maßgeblich ist die Beschilderung vor Ort. Ob du das Wasser nutzt, entscheidest du in eigener Verantwortung.
Mehr zu den einzelnen Trinkbrunnen findest du auf https://atfm.de

Anleitung: https://github.com/wrcThor/atfm/blob/main/garmin/ANLEITUNG.md

MODELLE UND EINSCHRÄNKUNGEN
• Edge 840, 850, 1040, 1050, 1060, Explore 3, Explore 3 Plus: alle Funktionen
• Edge 540, 550, MTB (ohne Touchscreen): nur Name, Pfeil, Entfernung und Ton. Keine Details, kein Favorit, keine Navigation, keine Warnhinweise. Steht „!“ hinter dem Namen, sieh auf atfm.de nach. Nimm ein Feld in voller Breite.
• Auf echten Geräten getestet: Edge 1050 und eine eigene Fassung auf dem Edge 1000 (nicht im Shop). Alle anderen nur im Simulator. Rückmeldungen gern an kontakt@atfm.de

BITTE BEACHTEN
• Die Texte sind auf Deutsch.
• Nur Brunnen in Deutschland. Ist der nächste mehr als 50 km entfernt, zeigt das Feld keinen an.
• Ob ein Brunnen läuft, siehst du erst vor Ort. Bist du unsicher, trink das Wasser nicht. Nimm immer eine Reserve mit.
• Nicht jeder Brunnen ist erfasst. Neue Brunnen kommen mit einer neuen Version des Datenfelds.
• Bediene das Feld nicht während der Fahrt – nur im Stehen. Achte stets auf den Straßenverkehr.

BEKANNTE PROBLEME
• In schmalen Feldern werden lange Namen abgeschnitten. Dann können auch die Zeichen „*“ und „!“ dahinter fehlen. Abhilfe: das Feld breiter machen oder antippen und die Details lesen.
• Läuft der Edge etwa 25 Tage ohne Neustart, reagiert das Feld möglicherweise nicht mehr auf Antippen. Abhilfe: Edge neu starten.
• „Gespeichert“ kann auch erscheinen, wenn der Edge den Brunnen nicht übernommen hat, zum Beispiel bei voller Favoritenliste. Sieh im Zweifel unter „Favoriten“ nach.
• Bei einer Strecke mit mehreren Brunnen (z. B. A nach 5 km, B nach 10 km, C nach 20 km) wird nach der Vorbeifahrt an B wieder der zurückliegende Brunnen A angezeigt. Der in Fahrtrichtung liegende Brunnen C erscheint erst, wenn er näher ist als Brunnen A. Dies ist kein Bug sondern ein Feature: Das Datenfeld kennt die Route nicht und zeigt den nächsten Brunnen nach Luftlinie an.
• Die Entfernung zum Brunnen wird als Luftlinie angegeben. Die tatsächliche Fahrrad-Strecke kann wesentlich größer sein, zum Beispiel wenn der Brunnen am anderen Flussufer oder auf einer Insel liegt und nur über Brücken oder Fähren erreichbar ist. Die tatsächliche Entfernung zeigt die Navigation zum Brunnen.

BERECHTIGUNGEN
Position: um den nächsten Brunnen zu finden. Orte speichern: für „Favorit“. Aktivität steuern: um die Navigation zu starten. Das Feld hat keinen Internetzugriff und sendet nichts.

DATEN
Brunnendaten © OpenStreetMap-Mitwirkende, Lizenz ODbL 1.0: https://www.openstreetmap.org/copyright
Fehlt etwas? Auf https://atfm.de siehst du alle Brunnen und kannst Angaben ergänzen.

Unabhängiges Projekt, von Garmin weder betrieben noch unterstützt.

## Beschreibung (Englisch)

IMPORTANT: Private, free hobby project, not for profit. The data comes from OpenStreetMap. I check neither the water quality nor whether the information is correct or up to date. I cannot guarantee that a listed fountain really provides drinking water. The signs on site are what counts. Use at your own risk.

Shows the nearest drinking fountain while you ride: name, distance and direction. You hear a tone when you get close. It all runs on your Edge, with no phone, no internet and no planned route.

The fountains are stored on the device, and the search always starts from where you are. So it also helps on spontaneous rides, on detours and where there is no mobile coverage.

FEATURES
• About 11,700 fountains and taps across Germany that are listed as drinking water points in OpenStreetMap
• Arrow to the fountain and straight-line distance
• Tone and blue field as soon as a fountain is within your alert radius (1 to 5 km, can be turned off)
• Tap to see what is known: bottle filling, winter operation, cost, wheelchair access, opening hours (touchscreen only)
• Save a fountain as a favourite or navigate straight to it (touchscreen only)
• Marks after the name: "!" = restricted access, fee or warning, "*" = seasonal
• Hidden by default, can be turned on: water points in cemeteries (about 2,000) and seasonal fountains in winter

HOW TO USE
Add the field to a data screen, category "Connect IQ". A small field is enough for arrow and distance.

READING THE DETAILS
If you want to read details about the fountains while you are out, choose a large field, for example half a screen on the Edge 1050. Depending on the Garmin model and field size, text may be cut off or missing entirely, including warnings. So a missing warning does not mean that the water is fit for drinking. The signs on site are what counts. Whether you use the water is your own responsibility.
More about each fountain: https://atfm.de (in German)

Guide (in German): https://github.com/wrcThor/atfm/blob/main/garmin/ANLEITUNG.md

MODELS AND LIMITATIONS
• Edge 840, 850, 1040, 1050, 1060, Explore 3, Explore 3 Plus: all features
• Edge 540, 550, MTB (no touchscreen): name, arrow, distance and tone only. No details, no favourites, no navigation. You cannot read warnings there either: if you see "!" after the name, check atfm.de. Use a full-width field.
• Tested on real devices: Edge 1050, and a separate build on the Edge 1000 (not in the store). All other models have only been tested in the simulator. Feedback is welcome: kontakt@atfm.de

PLEASE NOTE
• All texts in the field are in German.
• Fountains in Germany only. Nothing is shown if the nearest one is more than 50 km away.
• No guarantee: only the signs on site show whether a fountain is running and whether its water is meant for drinking. If in doubt, do not drink it. Always carry spare water.
• Not every fountain is included. New ones arrive with a new version of the data field.
• Don't use the control while driving – only when stationary. Always keep an eye on the traffic.

KNOWN ISSUES
• Long names are cut off in narrow fields. The marks "*" and "!" after the name can then be missing too. Workaround: use a wider field, or tap it and read the details.
• If the Edge runs for about 25 days without a restart, the field may stop responding to taps. Workaround: restart the Edge.
• "Gespeichert" (saved) may appear even if the Edge did not store the fountain, for example because the list of favourites is full. If in doubt, check your favourites.
• On a route with several fountains (e.g. A after 5 km, B after 10 km, C after 20 km), after passing B the previous fountain A is shown again. The next fountain C in driving direction appears only when it is closer than fountain A. This is not a bug but a feature: The data field does not know the route and shows the next fountain by straight-line distance.
• The distance to a fountain is given as straight-line distance. The actual cycling distance can be substantially greater, for example if the fountain is on the other side of a river or on an island and only reachable via bridges or ferries. The actual distance is shown by the navigation to the fountain.

PERMISSIONS
Position: to find the nearest fountain. Saving locations: for "Favorit". Activity control: to start navigation. The field has no internet access and sends nothing.

DATA
Fountain data © OpenStreetMap contributors, ODbL 1.0 licence: https://www.openstreetmap.org/copyright
Something missing? See all fountains and add details at https://atfm.de (in German).

Independent project, not operated or endorsed by Garmin.

## Neu in dieser Version

**Deutsch:** Erste Version im Shop: Trinkbrunnen in ganz Deutschland, mit Ton, Details, Favorit und Navigation.

**Englisch:** First version in the store: drinking fountains across Germany, with tone, details, favourites and navigation.

## Bildschirmfotos

Echte Aufnahmen vom Edge, keine Zeichnungen. Unterwegs aufnehmen, nicht zu Hause: Name und Entfernung des nächsten Brunnens verraten sonst den Wohnort.

Am Edge einschalten: Menüsymbol, dann **System > Anzeige > Screenshot**. Danach speichert ein Druck auf die Ein-/Aus-Taste links oben das Bild (Handbuch, Seite 82).

1. Datenseite mit drei Feldern, Brunnen im Warnradius (blau)
2. Dieselbe Seite, Brunnen außerhalb des Warnradius (weiß)
3. Details mit den Schaltflächen „Favorit“ und „Navigation“
4. Einstellungen des Datenfelds

Laut Garmin-Forum darf ein Bildschirmfoto höchstens 150 KB groß sein, das Symbol höchstens 300 KB.
