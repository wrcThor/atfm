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
// Antippen: Angaben zum Brunnen. Nochmal antippen: als Ort speichern, damit der Edge
// ueber "Navigation > Favoriten" dorthin navigieren kann (ein Datenfeld darf das nicht selbst starten).
class FountainField extends WatchUi.DataField {
    private const DETAIL_MS = 20000;  // Details schliessen sich von selbst
    private const SAVED_MS = 10000;
    private const TAP_GAP_MS = 700;   // Doppeltippen soll nicht versehentlich speichern
    private const TEXT_FONTS = [Graphics.FONT_LARGE, Graphics.FONT_MEDIUM, Graphics.FONT_SMALL,
        Graphics.FONT_TINY, Graphics.FONT_XTINY];
    private const NUMBER_FONTS = [Graphics.FONT_NUMBER_THAI_HOT, Graphics.FONT_NUMBER_HOT,
        Graphics.FONT_NUMBER_MEDIUM, Graphics.FONT_NUMBER_MILD, Graphics.FONT_LARGE,
        Graphics.FONT_MEDIUM, Graphics.FONT_SMALL];

    private enum { MODE_MAIN, MODE_DETAIL, MODE_SAVED }

    private var _guide as FountainGuide = new FountainGuide();
    private var _showSeasonal as Boolean = false;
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

    function initialize() {
        DataField.initialize();
        loadSettings();
    }

    function loadSettings() as Void {
        _guide.alarm.radius = AlarmSettings.get().toFloat();
        _showSeasonal = AlarmSettings.showSeasonal();
        updateSeason();
    }

    // Saisonale Brunnen von November bis Maerz ausblenden (ausser sie sind eingeschaltet)
    private function updateSeason() as Void {
        var m = Gregorian.info(Time.now(), Time.FORMAT_SHORT).month as Number;
        var winter = m >= 11 || m <= 3;
        _guide.skipMask = (!_showSeasonal && winter) ? FountainFinder.F_SEASONAL : 0;
    }

    function compute(info as Activity.Info) as Void {
        _ticks++;
        if (_ticks % 600 == 0) {
            updateSeason();
        }
        var loc = info.currentLocation;
        if (loc == null) {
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
                + " tracked=" + _guide.alarm.entryCount() + " skip=" + _guide.alarm.skipIds.size()
                + " mem=" + st.usedMemory + "/" + st.totalMemory);
        }
    }

    // ---------- Antippen ----------

    function tapped() as Void {
        var now = System.getTimer();
        if (now - _modeSince < TAP_GAP_MS) {
            return;
        }
        if (currentMode() == MODE_DETAIL) {
            save();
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
        System.println("TAP mode=" + _mode);
        WatchUi.requestUpdate();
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

    private function save() as Void {
        try {
            var loc = new Position.Location({:latitude => _tapLatE5 / 100000.0d,
                :longitude => _tapLonE5 / 100000.0d, :format => :degrees});
            PersistedContent.saveWaypoint(loc, {:name => _title});
            _message = "Gespeichert";
        } catch (e) {
            _message = "Nicht gespeichert";
            System.println("SAVE failed: " + e.getErrorMessage());
        }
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
        var bg = getBackgroundColor();
        var fg = (bg == Graphics.COLOR_BLACK) ? Graphics.COLOR_WHITE : Graphics.COLOR_BLACK;
        var mode = currentMode();
        var r = _guide.alarm.radius;
        if (mode == MODE_MAIN && _hasFix && _guide.finder.found && r > 0 && _guide.finder.distance <= r) {
            bg = Graphics.COLOR_BLUE;
            fg = Graphics.COLOR_WHITE;
        }
        dc.setColor(fg, bg);
        dc.clear();
        dc.setColor(fg, Graphics.COLOR_TRANSPARENT);

        if (mode == MODE_DETAIL) {
            drawText(dc, w, h, _title, _lines, "Tippen: Ort speichern");
        } else if (mode == MODE_SAVED) {
            drawText(dc, w, h, _message, [_title, "Dorthin fahren:", "Navigation > Favoriten"] as Array<String>, "");
        } else if (!_hasFix) {
            drawMessage(dc, w, h, "kein GPS");
        } else if (!_guide.finder.found) {
            drawMessage(dc, w, h, "kein Brunnen");
        } else {
            drawMain(dc, w, h);
        }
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

    // Titel, Zeilen und Fusszeile in der groessten Schrift, in der alles Platz hat
    private function drawText(dc as Graphics.Dc, w as Number, h as Number, title as String,
            lines as Array<String>, foot as String) as Void {
        var tf = fit(dc, title, TEXT_FONTS, w - 12, h * 0.25);
        var y = dc.getFontHeight(tf);
        dc.drawText(w / 2, 0, tf, title, Graphics.TEXT_JUSTIFY_CENTER);
        var avail = h - y;
        if (foot.length() > 0) {
            var ff = fit(dc, foot, TEXT_FONTS, w - 12, h * 0.15);
            avail -= dc.getFontHeight(ff);
            dc.drawText(w / 2, y + avail, ff, foot, Graphics.TEXT_JUSTIFY_CENTER);
        }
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
        _field.tapped();
        return true;
    }
}
