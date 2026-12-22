import Toybox.Lang;

// Alarmlogik "einmal pro Vorbeifahrt":
// - Ton, wenn ein Brunnen erstmals innerhalb des Warnradius liegt.
// - Liegt der letzte Ton weniger als MIN_GAP_MS zurueck (Brunnen dicht beieinander),
//   wird der Brunnen still vorgemerkt und piept auch spaeter nicht.
// - War man naeher als PASS_NEAR_M und steigt die Entfernung danach um mehr als PASS_HYST_M
//   ueber ihr Minimum, ist der Brunnen "vorbei": Er wird nicht mehr angezeigt (skipIds) und
//   nicht mehr gemeldet. (Ohne PASS_NEAR_M wuerde jede Strassenkurve, die kurz vom Brunnen
//   wegfuehrt, ihn schon aus der Ferne als vorbei markieren. Der Wert ist bewusst klein:
//   Wer den Brunnen noch sucht, soll die Anzeige nicht verlieren.)
// - Erst REARM_M ausserhalb des Warnradius wird ein Brunnen wieder vergessen (erneut scharf).
//   Der Abstand muss > 0 sein, sonst piept ein Brunnen am Rand des Radius mehrmals.
class AlarmTracker {
    static const PASS_HYST_M = 100.0;
    static const PASS_NEAR_M = 60.0;
    static const REARM_M = 1000.0;
    static const MIN_GAP_MS = 60000;
    private const MAX_ENTRIES = 40; // reicht auch fuer 5 km Radius in der Stadt

    var radius as Float = 2000.0;
    var skipIds as Array<Number> = [] as Array<Number>; // vorbeigefahrene Brunnen

    private var _ids as Array<Number> = [] as Array<Number>;
    private var _lat as Array<Number> = [] as Array<Number>;
    private var _lon as Array<Number> = [] as Array<Number>;
    private var _min as Array<Float> = [] as Array<Float>;
    private var _done as Array<Boolean> = [] as Array<Boolean>;
    private var _lastAlarm as Number or Null = null;

    function initialize() {
    }

    function entryCount() as Number {
        return _ids.size();
    }

    // Vor der Suche: Brunnen weiter weg als Radius + REARM_M vergessen.
    // Rueckgabe: true, wenn sich skipIds geaendert hat.
    function prune(latE5 as Double, lonE5 as Double, cosLat as Double) as Boolean {
        var changed = false;
        for (var i = _ids.size() - 1; i >= 0; i--) {
            if (radius <= 0 || FountainFinder.distM(latE5, lonE5, _lat[i], _lon[i], cosLat) > radius + REARM_M) {
                changed = changed || _done[i];
                removeAt(i);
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
        if (radius <= 0) {
            return false;
        }
        var i = _ids.indexOf(id);
        if (i < 0) {
            if (d > radius) {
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
            _done.add(false);
            if (_lastAlarm == null || now - (_lastAlarm as Number) >= MIN_GAP_MS) {
                _lastAlarm = now;
                return true;
            }
            return false;
        }
        if (d < _min[i]) {
            _min[i] = d;
        } else if (!_done[i] && _min[i] <= PASS_NEAR_M && d > _min[i] + PASS_HYST_M) {
            _done[i] = true;
            skipIds.add(id);
            passedNow = true;
        }
        return false;
    }

    private function removeAt(i as Number) as Void {
        _ids = removeIdx(_ids, i) as Array<Number>;
        _lat = removeIdx(_lat, i) as Array<Number>;
        _lon = removeIdx(_lon, i) as Array<Number>;
        _min = removeIdx(_min, i) as Array<Float>;
        _done = removeIdx(_done, i) as Array<Boolean>;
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
