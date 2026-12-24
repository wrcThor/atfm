import Toybox.Lang;

// Alarmlogik "einmal pro Vorbeifahrt":
// - Ton, wenn ein Brunnen erstmals innerhalb des Warnradius liegt.
// - Zwischen zwei Toenen liegen mindestens MIN_GAP_MS. Kommt in dieser Zeit ein weiterer
//   Brunnen dazu, bleibt er zunaechst stumm. Der Ton wird nachgeholt, sobald die Sperrzeit um
//   ist, der Brunnen hoechstens LATE_M entfernt ist und noch naeher kommt.
// - War man naeher als PASS_NEAR_M und steigt die Entfernung danach um mehr als PASS_HYST_M
//   ueber ihr Minimum, ist der Brunnen "vorbei": Er wird nicht mehr angezeigt (skipIds) und
//   nicht mehr gemeldet. (Ohne PASS_NEAR_M wuerde jede Strassenkurve, die kurz vom Brunnen
//   wegfuehrt, ihn schon aus der Ferne als vorbei markieren. Der Wert ist bewusst klein:
//   Wer den Brunnen noch sucht, soll die Anzeige nicht verlieren.)
// - Wer umdreht, sieht ihn wieder (ohne Ton), sobald er naeher als BACK_NEAR_M ist und die
//   Entfernung seit dem Umdrehen um mehr als BACK_M gesunken ist.
// - Mit Ton meldet er sich erst wieder, wenn man weiter weg war als Warnradius + REARM_M und dann
//   mehr als AGAIN_M zurueckgefahren ist. Wer einfach weiterfaehrt, bekommt keinen Pfeil nach hinten.
class AlarmTracker {
    static const PASS_HYST_M = 200.0; // Testfahrt 24.12.2026: 100 m waren zu knapp, wenn man den Brunnen noch sucht
    static const PASS_NEAR_M = 60.0;
    static const REARM_M = 1000.0;
    static const AGAIN_M = 200.0;
    static const BACK_NEAR_M = 300.0;
    static const BACK_M = 50.0;
    static const LATE_M = 500.0;
    static const OFF_RADIUS_M = 500.0; // Warnradius "Aus": Vorbeifahrt trotzdem erkennen
    static const MIN_GAP_MS = 60000;
    private const MAX_ENTRIES = 40; // reicht auch fuer 5 km Radius in der Stadt

    var radius as Float = 2000.0; // 0 = kein Ton
    var skipIds as Array<Number> = [] as Array<Number>; // vorbeigefahrene Brunnen

    private var _ids as Array<Number> = [] as Array<Number>;
    private var _lat as Array<Number> = [] as Array<Number>;
    private var _lon as Array<Number> = [] as Array<Number>;
    private var _min as Array<Float> = [] as Array<Float>;     // kleinste Entfernung bisher
    private var _max as Array<Float> = [] as Array<Float>;     // groesste Entfernung seit der Vorbeifahrt
    private var _done as Array<Boolean> = [] as Array<Boolean>; // vorbei, wird nicht angezeigt
    private var _quiet as Array<Boolean> = [] as Array<Boolean>; // hat schon gepiept oder soll es nicht mehr
    private var _lastAlarm as Number or Null = null;

    function initialize() {
    }

    function entryCount() as Number {
        return _ids.size();
    }

    private function watchRadius() as Float {
        return radius > 0 ? radius : OFF_RADIUS_M;
    }

    // Vor der Suche: weit entfernte Brunnen vergessen, vorbeigefahrene beim Umkehren wieder freigeben.
    // Rueckgabe: true, wenn sich skipIds geaendert hat.
    function prune(latE5 as Double, lonE5 as Double, cosLat as Double) as Boolean {
        var changed = false;
        var far = watchRadius() + REARM_M;
        for (var i = _ids.size() - 1; i >= 0; i--) {
            var d = FountainFinder.distM(latE5, lonE5, _lat[i], _lon[i], cosLat);
            if (!_done[i]) {
                if (d > far) {
                    removeAt(i);
                }
                continue;
            }
            if (d > _max[i]) {
                _max[i] = d;
            } else if (_max[i] > far && _max[i] - d > AGAIN_M) {
                removeAt(i);
                changed = true;
            } else if (d <= BACK_NEAR_M && _max[i] - d > BACK_M) {
                _done[i] = false;
                _min[i] = d;
                changed = true;
            }
        }
        if (changed) {
            rebuildSkip();
        }
        return changed;
    }

    // Nach der Suche mit dem naechsten (nicht uebersprungenen) Brunnen.
    // Rueckgabe: true = Ton spielen. passedNow: Brunnen wurde gerade als vorbei markiert.
    var passedNow as Boolean = false;

    function step(id as Number, latE5 as Number, lonE5 as Number, d as Float, now as Number) as Boolean {
        passedNow = false;
        var i = _ids.indexOf(id);
        if (i < 0) {
            if (d > watchRadius()) {
                return false;
            }
            if (_ids.size() >= MAX_ENTRIES) {
                removeAt(0);
                rebuildSkip();
            }
            _ids.add(id);
            _lat.add(latE5);
            _lon.add(lonE5);
            _min.add(d);
            _max.add(0.0);
            _done.add(false);
            _quiet.add(false);
            return tone(_ids.size() - 1, now);
        }
        if (d < _min[i]) {
            _min[i] = d;
            return !_quiet[i] && d <= LATE_M && tone(i, now);
        }
        // _max > 0: schon einmal vorbeigefahren und umgekehrt, dann gilt der groessere Abstand
        var near = _max[i] > 0 ? BACK_NEAR_M : PASS_NEAR_M;
        if (!_done[i] && _min[i] <= near && d > _min[i] + PASS_HYST_M) {
            _done[i] = true;
            _max[i] = d;
            _quiet[i] = true;
            skipIds.add(id);
            passedNow = true;
        }
        return false;
    }

    private function tone(i as Number, now as Number) as Boolean {
        if (radius <= 0 || (_lastAlarm != null && now - (_lastAlarm as Number) < MIN_GAP_MS)) {
            return false;
        }
        _lastAlarm = now;
        _quiet[i] = true;
        return true;
    }

    private function removeAt(i as Number) as Void {
        _ids = removeIdx(_ids, i) as Array<Number>;
        _lat = removeIdx(_lat, i) as Array<Number>;
        _lon = removeIdx(_lon, i) as Array<Number>;
        _min = removeIdx(_min, i) as Array<Float>;
        _max = removeIdx(_max, i) as Array<Float>;
        _done = removeIdx(_done, i) as Array<Boolean>;
        _quiet = removeIdx(_quiet, i) as Array<Boolean>;
    }

    private function removeIdx(a as Array, i as Number) as Array {
        return a.slice(0, i).addAll(a.slice(i + 1, null));
    }

    private function rebuildSkip() as Void {
        skipIds = [] as Array<Number>;
        for (var i = 0; i < _ids.size(); i++) {
            if (_done[i]) {
                skipIds.add(_ids[i]);
            }
        }
    }
}
