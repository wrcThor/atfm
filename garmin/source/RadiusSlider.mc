import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.WatchUi;

// Schieberegler fuer den Warnradius: 0 (aus) bis 5 km in Stufen von 0,5 km.
// Connect IQ hat keinen fertigen Regler, deshalb selbst gezeichnet. Bedienung: ziehen,
// auf die Leiste tippen oder - / +. Jede Aenderung wird beim Loslassen gespeichert.
class RadiusView extends WatchUi.View {
    var meters as Number;
    // Groesse beim letzten Zeichnen; Vorgabe Edge 1050
    private var _w as Number = 480;
    private var _h as Number = 800;

    function initialize() {
        View.initialize();
        meters = AlarmSettings.get();
    }

    // Leiste von 12 % bis 88 % der Breite
    static function xFor(m as Number, w as Number) as Number {
        return (w * 0.12 + w * 0.76 * m / AlarmSettings.MAX_M).toNumber();
    }

    static function valueAt(x as Number, w as Number) as Number {
        return AlarmSettings.snap(((x - w * 0.12) / (w * 0.76) * AlarmSettings.MAX_M).toNumber());
    }

    // Welche Flaeche liegt an dieser Hoehe / Stelle?
    function hit(x as Number, y as Number) as Symbol or Null {
        if (y >= _h * 0.36 && y < _h * 0.56) { return :track; }
        if (y >= _h * 0.58 && y < _h * 0.74) { return x < _w / 2 ? :minus : :plus; }
        if (y >= _h * 0.80) { return :done; }
        return null;
    }

    function set(m as Number) as Void {
        meters = AlarmSettings.snap(m);
        WatchUi.requestUpdate();
    }

    function setFromX(x as Number) as Void {
        set(valueAt(x, _w));
    }

    function onUpdate(dc as Graphics.Dc) as Void {
        _w = dc.getWidth();
        _h = dc.getHeight();
        var w = _w;
        var h = _h;
        var center = Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER;
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_WHITE);
        dc.clear();
        dc.drawText(w / 2, h * 0.09, Graphics.FONT_MEDIUM, "Warnradius", center);
        dc.drawText(w / 2, h * 0.25, Graphics.FONT_LARGE, AlarmSettings.label(meters), center);

        var y = (h * 0.46).toNumber();
        var x0 = xFor(0, w);
        var x1 = xFor(AlarmSettings.MAX_M, w);
        var x = xFor(meters, w);
        dc.setColor(Graphics.COLOR_LT_GRAY, Graphics.COLOR_TRANSPARENT);
        dc.fillRoundedRectangle(x0, y - 6, x1 - x0, 12, 6);
        dc.setColor(Graphics.COLOR_BLUE, Graphics.COLOR_TRANSPARENT);
        if (x > x0) {
            dc.fillRoundedRectangle(x0, y - 6, x - x0, 12, 6);
        }
        dc.fillCircle(x, y, 26);
        dc.setColor(Graphics.COLOR_BLACK, Graphics.COLOR_TRANSPARENT);
        dc.drawText(x0, h * 0.53, Graphics.FONT_XTINY, "Aus", center);
        dc.drawText(x1, h * 0.53, Graphics.FONT_XTINY, "5 km", center);

        button(dc, w * 0.08, h * 0.59, w * 0.40, h * 0.14, "-");
        button(dc, w * 0.52, h * 0.59, w * 0.40, h * 0.14, "+");
        button(dc, w * 0.08, h * 0.82, w * 0.84, h * 0.14, "Fertig");
    }

    private function button(dc as Graphics.Dc, x as Numeric, y as Numeric, w as Numeric, h as Numeric, s as String) as Void {
        dc.setPenWidth(3);
        dc.drawRoundedRectangle(x, y, w, h, 14);
        dc.drawText(x + w / 2, y + h / 2, Graphics.FONT_MEDIUM, s,
            Graphics.TEXT_JUSTIFY_CENTER | Graphics.TEXT_JUSTIFY_VCENTER);
    }
}

class RadiusDelegate extends WatchUi.BehaviorDelegate {
    private var _view as RadiusView;
    private var _parent as WatchUi.MenuItem;
    private var _dragging as Boolean = false;

    function initialize(view as RadiusView, parent as WatchUi.MenuItem) {
        BehaviorDelegate.initialize();
        _view = view;
        _parent = parent;
    }

    function onDrag(evt as WatchUi.DragEvent) as Boolean {
        var p = evt.getCoordinates();
        var type = evt.getType();
        if (type == WatchUi.DRAG_TYPE_START) {
            _dragging = _view.hit(p[0], p[1]) == :track;
        }
        if (!_dragging) {
            return false;
        }
        _view.setFromX(p[0]);
        if (type == WatchUi.DRAG_TYPE_STOP) {
            _dragging = false;
            save();
        }
        return true;
    }

    // Waagerechtes Wischen gehoert dem Regler und soll die Seite nicht schliessen
    function onSwipe(evt as WatchUi.SwipeEvent) as Boolean {
        return true;
    }

    function onTap(evt as WatchUi.ClickEvent) as Boolean {
        var p = evt.getCoordinates();
        var target = _view.hit(p[0], p[1]);
        if (target == :done) {
            save();
            WatchUi.popView(WatchUi.SLIDE_RIGHT);
            return true;
        } else if (target == :track) {
            _view.setFromX(p[0]);
        } else if (target == :minus) {
            _view.set(_view.meters - AlarmSettings.STEP_M);
        } else if (target == :plus) {
            _view.set(_view.meters + AlarmSettings.STEP_M);
        } else {
            return true;
        }
        save();
        return true;
    }

    private function save() as Void {
        Application.Properties.setValue(AlarmSettings.KEY, _view.meters);
        Application.getApp().onSettingsChanged();
        _parent.setSubLabel(AlarmSettings.label(_view.meters));
    }
}
