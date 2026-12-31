# Änderungen am Datenfeld „Trinkbrunnen“

Welche Version auf deinem Edge ist und von wann die Brunnendaten sind, steht in den Einstellungen des Datenfelds ganz unten.

**So liest du die Version:** `2026.12.1` ist die erste Version vom Dezember 2026, also Jahr, Monat und laufende Nummer.
Bis 0.3.0 galt eine andere Zählung. Noch ist das Datenfeld eine Testversion.

## Unveröffentlicht

### Geplant (noch nicht umgesetzt)
- In der ersten Zeile der Brunnendetailsansicht ergänzen: „ – im Zweifel nicht trinken“ (hinter „Ungeprüft! Schild vor Ort beachten“). Muss **vorab getestet werden** (Simulator auf dem Mac) und nur dann in einer neuen Version eintragen.

## 2026.12.2 – 25.12.2026

### Neu
- Ganz Deutschland statt nur Rheinland-Pfalz und Hessen: rund 10.000 Brunnen.
- Neben dem Edge 1050 jetzt auch für Edge 540, 550, 840, 850, 1040, 1060, Explore 3, Explore 3 Plus und MTB. Diese Modelle sind bisher nur im Simulator getestet. Edge 540, 550 und MTB haben keinen Touchscreen, dort gibt es keine Details, keinen Favoriten und keine Navigation.
- Das Feld sucht bis 50 km weit und zeigt damit auch in dünn besetzten Gegenden den nächsten Brunnen.
- Deutlicher Hinweis in den Einstellungen und ganz oben in den Details: privates Hobbyprojekt, Wasserqualität und Angaben sind nicht geprüft, maßgeblich ist die Beschilderung vor Ort.
- Empfehlung in den Hinweisen: Wähle das Feld so groß, dass alle Details zu sehen sind.

### Geändert
- Wasserstellen auf Friedhöfen sind jetzt ab Werk ausgeblendet, wie saisonale Brunnen im Winter. Beides lässt sich in den Einstellungen einschalten. Hast du schon eine Testversion, kann deine bisherige Einstellung erhalten bleiben.
- Nach der Vorbeifahrt bleibt ein Brunnen 200 m lang sichtbar statt 100 m. So verlierst du ihn nicht, während du ihn noch suchst.
- Warnungen stehen in den Details an erster Stelle, und ein „!“ hinter dem Namen zeigt sie schon vorher an. Es bedeutet auf allen Modellen dasselbe: eingeschränkter Zugang, Kosten oder eine Warnung. Erklärt ist es in den Einstellungen und in der Anleitung.
- Das Protokoll für Tester enthält keine Koordinaten mehr.
- Brunnen, die in OpenStreetMap als nur bedingt trinkbar, unbehandelt oder „auf eigene Gefahr“ eingetragen sind, fehlen im Datenfeld. Auf atfm.de stehen sie mit Warnung.
- Auch Brunnen mit der Schreibweise `drinking_water=legal:no` sind ausgeschlossen.
- Winterpausen werden auch erkannt, wenn sie nur in den Öffnungszeiten stehen, zum Beispiel „Mar-Oct“. Dauerhaft geschlossene Brunnen und solche im Bau fehlen.
- „Geprüft“ heißt in den Details jetzt „OSM-Stand“. Gemeint war immer der Karteneintrag, nicht das Wasser.

### Daten
- Brunnendaten vom 24.12.2026: 10.054 Brunnen, 8.670 neu, 4 geändert, 1 entfallen.

## 2026.12.1 – 23.12.2026

### Neu
- Die Einstellungen zeigen Quelle und Stand der Brunnendaten.

### Geändert
- Tippen auf den Text der Details schließt sie wieder. Bisher wurde dabei gespeichert oder die Navigation gestartet.
- Die Versionsnummer beginnt mit Jahr und Monat.
- Das Protokoll für Tester ist kürzer und reicht jetzt für eine längere Fahrt.

## 0.3.0 – 23.12.2026

### Neu
- Die Versionsnummer steht in den Einstellungen des Datenfelds und am Anfang des Protokolls.

## 0.2.0 – 22.12.2026

### Neu
- Tippen auf die Details bietet „Favorit“ und „Navigation“ zur Auswahl, in kleinen Feldern nur diese Auswahl.
- Wasserstellen auf Friedhöfen sind gekennzeichnet und lassen sich ausblenden.
- Rund 170 weitere Trinkwasserstellen (jetzt 1.393).

### Geändert
- Warnradius von 1 bis 5 km in Schritten von 1 km, Voreinstellung 2 km statt 1 km. 200 m und 500 m entfallen.
- Ein Brunnen meldet sich erst wieder, wenn du dich weiter als Warnradius plus 1 km von ihm entfernt hast.
- Winterpausen und Warnhinweise werden genauso ausgewertet wie auf atfm.de.

## 0.1.0 – 22.12.2026

### Neu
- Erste Fassung auf GitHub: nächster Trinkbrunnen mit Entfernung und Richtung, Ton im Warnradius, Details und Speichern als Favorit.
- Rheinland-Pfalz und Hessen, ohne Handy, Internet und geplante Strecke.
