import Toybox.Lang;
import Toybox.Math;

// Verbindet Suche, Alarm und Fahrtrichtung. Ohne Anzeige und Ton, damit Tests eine
// aufgezeichnete Fahrt genau so durchspielen koennen wie das Datenfeld.
class FountainGuide {
    private const STEP_M = 12.0;    // erst nach dieser Strecke eine neue Fahrtrichtung bestimmen
    private const JUMP_M = 300.0;   // groessere Spruenge (GPS-Ausfall) nicht als Fahrtrichtung werten
    private const NEW_SHARE = 0.6;  // Gewicht der neuen Richtung, der Rest daempft GPS-Zittern

    var finder as FountainFinder = new FountainFinder();
    var alarm as AlarmTracker = new AlarmTracker();
    var skipMask as Number = 0;

    // Fahrtrichtung als Einheitsvektor aus den eigenen Positionen. currentHeading wird nicht mehr
    // benutzt: Auf einer Testfahrt war die daraus berechnete Richtung meist falsch.
    var hasCourse as Boolean = false;
    var courseE as Float = 0.0;
    var courseN as Float = 1.0;
    private var _hasAnchor as Boolean = false;
    private var _aLat as Double = 0.0d;
    private var _aLon as Double = 0.0d;

    function initialize() {
    }

    // Rueckgabe: true = Ton spielen
    function update(lat as Double, lon as Double, now as Number) as Boolean {
        var cosLat = Math.cos(Math.toRadians(lat)).toDouble();
        var latE5 = lat * 100000.0d;
        var lonE5 = lon * 100000.0d;
        updateCourse(latE5, lonE5, cosLat);

        alarm.prune(latE5, lonE5, cosLat);
        search(lat, lon);
        if (!finder.found) {
            return false;
        }
        var beep = alarm.step(finder.id, finder.latE5, finder.lonE5, finder.distance, now);
        if (alarm.passedNow) {
            search(lat, lon); // gleich den naechsten anzeigen
        }
        return beep;
    }

    private function search(lat as Double, lon as Double) as Void {
        finder.setFilter(alarm.skipIds, skipMask);
        finder.update(lat, lon);
    }

    private function updateCourse(latE5 as Double, lonE5 as Double, cosLat as Double) as Void {
        if (!_hasAnchor) {
            _hasAnchor = true;
            _aLat = latE5;
            _aLon = lonE5;
            return;
        }
        var n = (latE5 - _aLat) * 1.11195;
        var e = (lonE5 - _aLon) * cosLat * 1.11195;
        var len = Math.sqrt(n * n + e * e);
        if (len < STEP_M) {
            return;
        }
        _aLat = latE5;
        _aLon = lonE5;
        if (len > JUMP_M) {
            return;
        }
        var ce = e / len;
        var cn = n / len;
        if (hasCourse) {
            ce = NEW_SHARE * ce + (1.0 - NEW_SHARE) * courseE;
            cn = NEW_SHARE * cn + (1.0 - NEW_SHARE) * courseN;
            len = Math.sqrt(ce * ce + cn * cn);
            ce = ce / len; // NEW_SHARE > 0.5: len kann nicht 0 werden
            cn = cn / len;
        }
        courseE = ce.toFloat();
        courseN = cn.toFloat();
        hasCourse = true;
    }

    // Richtung zum Brunnen relativ zur Fahrt: 1 = geradeaus / rechts, -1 = hinten / links.
    // Ohne Fahrtrichtung ist oben Norden.
    function ahead() as Float {
        return finder.north * courseN + finder.east * courseE;
    }

    function right() as Float {
        return finder.east * courseN - finder.north * courseE;
    }
}
