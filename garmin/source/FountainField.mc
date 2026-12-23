import Toybox.Activity;
import Toybox.Attention;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.PersistedContent;
import Toybox.Position;
import Toybox.System;
import Toybox.Time;
import Toybox.Time.Gregorian;
import Toybox.WatchUi;

// Zeigt den naechsten Trinkbrunnen: Name, Entfernung, Richtungspfeil (Luftlinie).
// Antippen: Angaben zum Brunnen und die Auswahl "Favorit" / "Navigation"; in kleinen Feldern nur die
// Auswahl. Es zaehlt nur, ob links oder rechts getippt wird: Garmin dokumentiert nicht, ob sich die
// Koordinaten auf das Feld oder den Bildschirm beziehen, und die Hoehe waere dann nicht eindeutig.
class FountainField extends WatchUi.DataField {
    private const DETAIL_MS = 20000;  // Details schliessen sich von selbst
    private const SAVED_MS = 10000;
    private const TAP_GAP_MS = 700;   // Doppeltippen soll nicht versehentlich speichern
    private const NEAR_COLOR = 0x0060D0; // dunkler als COLOR_BLUE, in der Sonne besser lesbar
    private const TEXT_FONTS = [Graphics.FONT_LARGE, Graphics.FONT_MEDIUM, Graphics.FONT_SMALL,
        Graphics.FONT_TINY, Graphics.FONT_XTINY];
    private const NUMBER_FONTS = [Graphics.FONT_NUMBER_THAI_HOT, Graphics.FONT_NUMBER_HOT,
        Graphics.FONT_NUMBER_MEDIUM, Graphics.FONT_NUMBER_MILD, Graphics.FONT_LARGE,
        Graphics.FONT_MEDIUM, Graphics.FONT_SMALL];

    private enum { MODE_MAIN, MODE_DETAIL, MODE_SAVED }

    private var _guide as FountainGuide = new FountainGuide();
    private var _showSeasonal as Boolean = false;
    private var _showCemetery as Boolean = true;
    private var _hasFix as Boolean = false;
    private var _ticks as Number = 0;

    private var _mode as Number = MODE_MAIN;
    private var _modeSince as Number = 0;
    // Der angetippte Brunnen bleibt fest, auch wenn unterwegs ein anderer naeher kommt.
    private var _title as String = "";
    private var _lines as Array<String> = [] as Array<String>;
    private var _tapLatE5 as Number = 0;
    private var _tapLonE5 as Number = 0;
    private var _message as String = "";
    private var _note as Array<String> = [] as Array<String>;
    private var _w as Number = 480;   // Breite beim letzten Zeichnen

    function initialize() {
        DataField.initialize();
        System.println("START version=" + WatchUi.loadResource(Rez.Strings.AppVersion));
        loadSettings();
    }

    function loadSettings() as Void {
        _guide.alarm.radius = AlarmSettings.get().toFloat();
        _showSeasonal = AlarmSettings.showSeasonal();
        _showCemetery = AlarmSettings.showCemetery();
        updateSeason();
    }

    // Saisonale Brunnen von November bis Maerz ausblenden (ausser sie sind eingeschaltet)
    private function updateSeason() as Void {
        var m = Gregorian.info(Time.now(), Time.FORMAT_SHORT).month as Number;
        var winter = m >= 11 || m <= 3;
        _guide.skipMask = ((!_showSeasonal && winter) ? FountainFinder.F_SEASONAL : 0)
            | (_showCemetery ? 0 : FountainFinder.F_CEMETERY);
    }

    function compute(info as Activity.Info) as Void {
        _ticks++;
        if (_ticks % 600 == 0) {
            updateSeason();
        }
        var loc = info.currentLocation;
        // Vor dem ersten Empfang liefert der Edge die letzte bekannte Position, evtl. von einem anderen Ort
        var q = info.currentLocationAccuracy;
        if (loc == null || (q != null && (q as Number) <= Position.QUALITY_LAST_KNOWN)) {
            _hasFix = false;
            return;
        }
        var deg = loc.toDegrees();
        _hasFix = true;
        if (_guide.update(deg[0].toDouble(), deg[1].toDouble(), System.getTimer())) {
            if (Attention has :playTone) {
                Attention.playTone(Attention.TONE_ALARM);
            }
            System.println("ALARM id=" + _guide.finder.id + " dist=" + _guide.finder.distance.format("%.0f"));
        }
        if (_guide.alarm.passedNow) {
            System.println("PASSED");
        }
        if (_ticks % 10 == 0) {
            var st = System.getSystemStats();
            var hd = info.currentHeading;
            System.println("pos=" + deg[0].format("%.5f") + "," + deg[1].format("%.5f")
                + " dist=" + _guide.finder.distance.format("%.0f") + " id=" + _guide.finder.id
                + " course=" + _guide.courseE.format("%.2f") + "," + _guide.courseN.format("%.2f")
                + " ahead=" + _guide.ahead().format("%.2f") + " right=" + _guide.right().format("%.2f")
                + " rawhdg=" + (hd == null ? "-" : hd.format("%.3f"))
                + " gps=" + (q == null ? "-" : (q as Number).toString())
                + " tracked=" + _guide.alarm.entryCount() + " skip=" + _guide.alarm.skipIds.size()
                + " mem=" + st.usedMemory + "/" + st.totalMemory);
        }
    }

    // ---------- Antippen ----------

    function tapped(x as Number, y as Number) as Void {
        var now = System.getTimer();
        if (now - _modeSince < TAP_GAP_MS) {
            return;
        }
        if (currentMode() == MODE_DETAIL) {
            if (rightHalf(x, _w, System.getDeviceSettings().screenWidth)) {
                navigate();
            } else {
                save();
            }
            _mode = MODE_SAVED;
        } else if (currentMode() == MODE_SAVED) {
            _mode = MODE_MAIN;
        } else {
            if (!_hasFix || !_guide.finder.found) {
                return;
            }
            pick();
            _mode = MODE_DETAIL;
        }
        _modeSince = now;
        System.println("TAP mode=" + _mode + " x=" + x + " y=" + y + " w=" + _w + " msg=" + _message);
        WatchUi.requestUpdate();
    }

    // Rechte Haelfte des Felds getroffen? Klappt mit Feld- und mit Bildschirmkoordinaten: Groesser als
    // die Feldbreite kann x nur sein, wenn das Feld rechts liegt und x vom Bildschirmrand aus zaehlt.
    static function rightHalf(x as Number, w as Number, screenW as Number) as Boolean {
        if (x >= w) {
            x -= screenW - w;
        }
        return x >= w / 2;
    }

    // Angezeigten Brunnen fuer die Detailansicht festhalten
    private function pick() as Void {
        var f = _guide.finder;
        _title = f.name();
        _lines = splitLines(f.info());
        _tapLatE5 = f.latE5;
        _tapLonE5 = f.lonE5;
    }

    (:debug)
    function showForTest(mode as Number) as Void {
        pick();
        _message = "Gespeichert";
        _note = [_title, "Navigation > Favoriten"] as Array<String>;
        _mode = mode;
        _modeSince = System.getTimer();
    }

    private function currentMode() as Number {
        var age = System.getTimer() - _modeSince;
        if ((_mode == MODE_DETAIL && age > DETAIL_MS) || (_mode == MODE_SAVED && age > SAVED_MS)) {
            _mode = MODE_MAIN;
            _lines = [] as Array<String>;
        }
        return _mode;
    }

    private function tapLocation() as Position.Location {
        return new Position.Location({:latitude => _tapLatE5 / 100000.0d,
            :longitude => _tapLonE5 / 100000.0d, :format => :degrees});
    }

    private function save() as Void {
        _note = [_title, "Dorthin fahren:", "Navigation > Favoriten"] as Array<String>;
        try {
            PersistedContent.saveWaypoint(tapLocation(), {:name => _title});
            _message = "Gespeichert";
        } catch (e) {
            _message = "Nicht gespeichert";
            _note = [_title] as Array<String>;
            System.println("SAVE failed: " + e.getErrorMessage());
        }
    }

    // Startet die Navigation. Ist schon eine aktiv, fragt der Edge selbst nach;
    // lehnt man ab, kommt vermutlich false zurueck.
    private function navigate() as Void {
        var ok = false;
        try {
            ok = routeTo(tapLocation(), null);
        } catch (e) {
            System.println("ROUTE failed: " + e.getErrorMessage());
        }
        _message = ok ? "Navigation" : "Nicht gestartet";
        _note = [_title, ok ? "wird gestartet" : "Oder: Favorit speichern"] as Array<String>;
    }

    static function splitLines(s as String) as Array<String> {
        var out = [] as Array<String>;
        var rest = s;
        var i = rest.find("\n");
        while (i != null) {
            out.add(rest.substring(0, i) as String);
            rest = rest.substring(i + 1, rest.length()) as String;
            i = rest.find("\n");
        }
        if (rest.length() > 0) {
            out.add(rest);
        }
        return out;
    }

    // ---------- Anzeige ----------

    function onUpdate(dc as Graphics.Dc) as Void {
        var w = dc.getWidth();
        var h = dc.getHeight();
        _w = w;
        var bg = getBackgroundColor();
        var fg = (bg == Graphics.COLOR_BLACK) ? Graphics.COLOR_WHITE : Graphics.COLOR_BLACK;
        var mode = currentMode();
        var r = _guide.alarm.radius;
        if (mode == MODE_MAIN && _hasFix && _guide.finder.found && r > 0 && _guide.finder.distance <= r) {
            bg = NEAR_COLOR;
            fg = Graphics.COLOR_WHITE;
        }
        dc.setColor(fg, bg);
        dc.clear();
        dc.setColor(fg, Graphics.COLOR_TRANSPARENT);

        if (mode == MODE_DETAIL) {
            // Details nur, wo sie lesbar sind (ab drei Feldern untereinander in voller Breite)
            if (h >= 240 && w >= 300) {
                var bh = h >= 380 ? 110 : 80;
                drawText(dc, w, h - bh, _title, _lines);
                drawChoice(dc, h - bh, w, bh);
            } else {
                drawChoice(dc, 0, w, h);
            }
        } else if (mode == MODE_SAVED) {
            drawText(dc, w, h, _message, _note);
        } else if (!_hasFix) {
            drawMessage(dc, w, h, "kein GPS");
        } else if (!_guide.finder.found) {
            drawMessage(dc, w, h, "kein Brunnen");
        } else {
            drawMain(dc, w, h);
        }
    }

    // Zwei Schaltflaechen nebeneinander, moeglichst gross fuer den Finger
    private function drawChoice(dc as Graphics.Dc, y as Number, w as Number, h as Number) as Void {
        var bw = w / 2 - 6;
        dc.setColor(NEAR_COLOR, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(4, y + 4, bw, h - 8, 12);
        dc.fillRoundedRectangle(w / 2 + 2, y + 4, bw, h - 8, 12);
        dc.setColor(Graphics.COLOR_WHITE, Graphics.COLOR_TRANSPARENT);
        var right = "Navigation";
        if (dc.getTextWidthInPixels(right, TEXT_FONTS[TEXT_FONTS.size() - 1] as Graphics.FontType) > bw - 8) {
            right = "Navi"; // halbe Bildschirmbreite
        }
        // Beide in derselben Schrift
        var f = fit(dc, right.length() > 7 ? right : "Favorit", TEXT_FONTS, bw - 8, h - 12);
        var just = Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER;
        dc.drawText(4 + bw / 2, y + h / 2, f, "Favorit", just);
        dc.drawText(w / 2 + 2 + bw / 2, y + h / 2, f, right, just);
    }

    private function drawMessage(dc as Graphics.Dc, w as Number, h as Number, s as String) as Void {
        dc.drawText(w / 2, h / 2, fit(dc, s, TEXT_FONTS, w - 8, h), s,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }

    // Groesste Schrift, in der s in die Flaeche passt (sonst die kleinste)
    static function fit(dc as Graphics.Dc, s as String, fonts as Array, maxW as Numeric, maxH as Numeric) as Graphics.FontType {
        for (var i = 0; i < fonts.size(); i++) {
            var f = fonts[i] as Graphics.FontType;
            if (dc.getFontHeight(f) <= maxH && dc.getTextWidthInPixels(s, f) <= maxW) {
                return f;
            }
        }
        return fonts[fonts.size() - 1] as Graphics.FontType;
    }

    private function drawMain(dc as Graphics.Dc, w as Number, h as Number) as Void {
        var top = 0;
        // Name in voller Breite oben; faellt in flachen Feldern weg, damit die Entfernung gross bleibt
        if (h >= 120 && w >= 200) {
            var name = _guide.finder.name();
            var fl = _guide.finder.flags;
            if ((fl & FountainFinder.F_SEASONAL) != 0) { name = name + " *"; }
            if ((fl & (FountainFinder.F_RESTRICTED | FountainFinder.F_FEE)) != 0) { name = name + " !"; }
            var nf = fit(dc, name, TEXT_FONTS, w - 12, h * 0.35);
            dc.drawText(w / 2, 2, nf, name, Graphics.TEXT_JUSTIFY_CENTER);
            top = dc.getFontHeight(nf) + 2;
        }
        var bh = h - top;
        var size = (bh < w * 0.36 ? bh : w * 0.36) * 0.44;
        var cx = size + 8;
        var cy = top + bh / 2;
        drawArrow(dc, cx, cy, size);

        var m = _guide.finder.distance;
        var num;
        var unit;
        if (m < 995) {
            num = (((m + 5) / 10).toNumber() * 10).toString();
            unit = "m";
        } else {
            var km = ((m + 50) / 100).toNumber(); // Zehntel-km
            num = (km / 10).toString() + "," + (km % 10).toString();
            unit = "km";
        }
        var left = cx + size + 8;
        var uf = fit(dc, unit, TEXT_FONTS, (w - left) * 0.3, bh * 0.6);
        var uw = dc.getTextWidthInPixels(unit, uf);
        var font = fit(dc, num, NUMBER_FONTS, w - left - uw - 12, bh);
        var nw = dc.getTextWidthInPixels(num, font);
        var x = left + (w - left - nw - uw - 6) / 2;
        dc.drawText(x, cy, font, num, Graphics.TEXT_JUSTIFY_LEFT | Graphics.TEXT_JUSTIFY_VCENTER);
        // Einheit auf der Grundlinie der Zahl
        var base = cy - dc.getFontHeight(font) / 2 + Graphics.getFontAscent(font);
        dc.drawText(x + nw + 6, base - Graphics.getFontAscent(uf), uf, unit, Graphics.TEXT_JUSTIFY_LEFT);
    }

    // Titel und Zeilen in der groessten Schrift, in der alles Platz hat
    private function drawText(dc as Graphics.Dc, w as Number, h as Number, title as String,
            lines as Array<String>) as Void {
        var tf = fit(dc, title, TEXT_FONTS, w - 12, h * 0.25);
        var y = dc.getFontHeight(tf);
        dc.drawText(w / 2, 0, tf, title, Graphics.TEXT_JUSTIFY_CENTER);
        var avail = h - y;
        var font = TEXT_FONTS[TEXT_FONTS.size() - 1] as Graphics.FontType;
        var wrapped = lines;
        for (var i = 1; i < TEXT_FONTS.size(); i++) {
            font = TEXT_FONTS[i] as Graphics.FontType;
            wrapped = wrap(dc, lines, font, w - 16);
            if (wrapped.size() * dc.getFontHeight(font) <= avail) {
                break;
            }
        }
        var lh = dc.getFontHeight(font);
        for (var i = 0; i < wrapped.size() && (i + 1) * lh <= avail; i++) {
            dc.drawText(8, y + i * lh, font, wrapped[i], Graphics.TEXT_JUSTIFY_LEFT);
        }
    }

    // Zeilen an Leerzeichen umbrechen
    static function wrap(dc as Graphics.Dc, lines as Array<String>, font as Graphics.FontType, maxW as Number) as Array<String> {
        var out = [] as Array<String>;
        for (var i = 0; i < lines.size(); i++) {
            var rest = lines[i];
            var cur = "";
            while (rest.length() > 0) {
                var p = rest.find(" ");
                var word = (p == null) ? rest : rest.substring(0, p) as String;
                rest = (p == null) ? "" : rest.substring(p + 1, rest.length()) as String;
                var next = cur.length() == 0 ? word : cur + " " + word;
                if (cur.length() > 0 && dc.getTextWidthInPixels(next, font) > maxW) {
                    out.add(cur);
                    cur = "  " + word;
                } else {
                    cur = next;
                }
            }
            if (cur.length() > 0) {
                out.add(cur);
            }
        }
        return out;
    }

    // Pfeil relativ zur Fahrtrichtung; ohne Fahrtrichtung ist oben Norden (Ring als Hinweis).
    private function drawArrow(dc as Graphics.Dc, cx as Numeric, cy as Numeric, r as Numeric) as Void {
        if (!_guide.hasCourse) {
            dc.drawCircle(cx, cy, r + 2);
        }
        dc.fillPolygon(arrowPoints(cx, cy, r, _guide.right(), _guide.ahead()));
    }

    // Spitze, linke Ecke, Kerbe, rechte Ecke (Bildschirm: y nach unten)
    static function arrowPoints(cx as Numeric, cy as Numeric, r as Numeric, s as Float, c as Float) as Array {
        var pts = [[0.0, -r], [-0.65 * r, 0.8 * r], [0.0, 0.4 * r], [0.65 * r, 0.8 * r]];
        var poly = [];
        for (var i = 0; i < pts.size(); i++) {
            var px = pts[i][0];
            var py = pts[i][1];
            poly.add([cx + px * c - py * s, cy + px * s + py * c]);
        }
        return poly;
    }
}

class FountainDelegate extends WatchUi.InputDelegate {
    private var _field as FountainField;

    function initialize(field as FountainField) {
        InputDelegate.initialize();
        _field = field;
    }

    function onTap(evt as WatchUi.ClickEvent) as Boolean {
        var p = evt.getCoordinates();
        _field.tapped(p[0], p[1]);
        return true;
    }
}
