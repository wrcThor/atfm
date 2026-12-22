import Toybox.Lang;
import Toybox.Math;
import Toybox.WatchUi;

// Sucht den naechsten Brunnen. Geladen sind immer nur die Kachel der aktuellen
// Position und ihre 8 Nachbarn (Kachelformat: [latE5, lonE5, flags, ...]).
class FountainFinder {
    static const F_SPRING = 1;
    static const F_SEASONAL = 2;
    static const F_RESTRICTED = 4;
    static const F_FEE = 8;
    static const F_CEMETERY = 16;
    private const M_PER_E5 = 1.11195; // Meter je 0,00001 Grad Breite

    private var _centerKey as Number = -1;
    private var _tiles as Array<Array<Number> > = [] as Array<Array<Number> >;
    private var _keys as Array<Number> = [] as Array<Number>;

    // Ergebnis der letzten Suche
    var found as Boolean = false;
    var distance as Float = 0.0;     // Meter
    var east as Float = 0.0;         // Richtung zum Brunnen als Einheitsvektor
    var north as Float = 1.0;
    var flags as Number = 0;
    var id as Number = -1;           // eindeutig: Kachelschluessel * 1000 + Index
    var latE5 as Number = 0;         // Position des gefundenen Brunnens
    var lonE5 as Number = 0;

    // Filter: diese IDs und Brunnen mit (flags & _skipMask) != 0 ueberspringen
    private var _skipIds as Array<Number> = [] as Array<Number>;
    private var _skipMask as Number = 0;
    private var _tileKey as Number = -1;
    private var _index as Number = -1;

    private var _nameId as Number = -2;
    private var _name as String = "";

    function initialize() {
    }

    function setFilter(skipIds as Array<Number>, skipMask as Number) as Void {
        _skipIds = skipIds;
        _skipMask = skipMask;
    }

    // Entfernung in Metern (equirektangulare Naeherung, reicht fuer einige km)
    static function distM(latA as Double, lonA as Double, latBE5 as Number, lonBE5 as Number, cosLat as Double) as Float {
        var dy = latBE5 - latA;
        var dx = (lonBE5 - lonA) * cosLat;
        return (Math.sqrt(dy * dy + dx * dx) * 1.11195).toFloat();
    }

    static function keyFor(lat as Double, lon as Double) as Number {
        var ty = Math.floor(lat / TileTable.TILE_DEG).toNumber();
        var tx = Math.floor(lon / TileTable.TILE_DEG).toNumber();
        return ty * 1000 + tx;
    }

    function tileCount() as Number {
        return _tiles.size();
    }

    function update(lat as Double, lon as Double) as Void {
        var key = keyFor(lat, lon);
        if (key != _centerKey) {
            loadAround(key);
            _centerKey = key;
        }
        search(lat, lon);
    }

    private function loadAround(key as Number) as Void {
        _tiles = [] as Array<Array<Number> >;
        _keys = [] as Array<Number>;
        for (var dy = -1; dy <= 1; dy++) {
            for (var dx = -1; dx <= 1; dx++) {
                var k = key + dy * 1000 + dx;
                var res = TileTable.data(k);
                if (res != null) {
                    _tiles.add(WatchUi.loadResource(res) as Array<Number>);
                    _keys.add(k);
                }
            }
        }
    }

    private function search(lat as Double, lon as Double) as Void {
        var posLat = lat * 100000.0d; // nicht latE5 nennen: wuerde das Ergebnisfeld verdecken
        var posLon = lon * 100000.0d;
        var cosLat = Math.cos(Math.toRadians(lat));
        var best = -1.0d;
        var bestI = 0;
        var bestA = [] as Array<Number>;
        var hasSkip = _skipIds.size() > 0;
        var bestDy = 0.0d;
        var bestDx = 0.0d;
        found = false;
        for (var t = 0; t < _tiles.size(); t++) {
            var a = _tiles[t];
            for (var i = 0; i < a.size(); i += 3) {
                var dy = a[i] - posLat;
                var dx = (a[i + 1] - posLon) * cosLat;
                var d2 = dy * dy + dx * dx;
                if (best < 0 || d2 < best) {
                    if ((a[i + 2] & _skipMask) != 0) {
                        continue;
                    }
                    if (hasSkip && _skipIds.indexOf(_keys[t] * 1000 + i / 3) >= 0) {
                        continue;
                    }
                    best = d2;
                    bestI = i;
                    bestA = a;
                    bestDy = dy;
                    bestDx = dx;
                    flags = a[i + 2];
                    _tileKey = _keys[t];
                    _index = i / 3;
                    found = true;
                }
            }
        }
        if (found) {
            distance = (Math.sqrt(best) * M_PER_E5).toFloat();
            if (best > 0) {
                var len = Math.sqrt(best);
                east = (bestDx / len).toFloat();
                north = (bestDy / len).toFloat();
            }
            id = _tileKey * 1000 + _index;
            latE5 = bestA[bestI];
            lonE5 = bestA[bestI + 1];
        }
    }

    // Angaben zum gefundenen Brunnen als Zeilen; wird nur beim Antippen geladen und nicht behalten.
    function info() as String {
        var res = found ? TileTable.infos(_tileKey) : null;
        if (res == null) {
            return "";
        }
        return (WatchUi.loadResource(res as ResourceId) as Array<String>)[_index];
    }

    // Name des zuletzt gefundenen Brunnens; laedt die Namensliste nur bei Bedarf.
    function name() as String {
        if (!found) {
            return "";
        }
        if (_nameId != id) {
            var res = TileTable.names(_tileKey);
            if (res != null) {
                var names = WatchUi.loadResource(res) as Array<String>;
                _name = names[_index];
            }
            _nameId = id;
        }
        return _name;
    }
}
