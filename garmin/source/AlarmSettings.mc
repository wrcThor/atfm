import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

// Einstellungen: Warnradius, saisonale Brunnen im Winter und Wasserstellen auf Friedhoefen anzeigen.
// Am Geraet: Aktivitaetsmenue > Datenfelder > Trinkbrunnen.
module AlarmSettings {
    const KEY = "alarmDistance";
    const KEY_SEASONAL = "showSeasonal";
    const KEY_CEMETERY = "showCemetery";
    const DEFAULT_M = 2000;
    const STEP_M = 500;
    const MAX_M = 5000;

    function get() as Number {
        var v = Application.Properties.getValue(KEY);
        if (!(v instanceof Number)) { return DEFAULT_M; }
        // 200 m gab es frueher: nicht zu 0 = "Aus" runden
        return (v > 0 && v < STEP_M) ? STEP_M : snap(v);
    }

    // Auf die naechste Stufe runden
    function snap(m as Number) as Number {
        var r = (m + STEP_M / 2) / STEP_M * STEP_M;
        if (m <= 0) { return 0; }
        return r > MAX_M ? MAX_M : r;
    }

    function showSeasonal() as Boolean {
        var v = Application.Properties.getValue(KEY_SEASONAL);
        return (v instanceof Boolean) ? v : false;
    }

    function showCemetery() as Boolean {
        var v = Application.Properties.getValue(KEY_CEMETERY);
        return (v instanceof Boolean) ? v : true;
    }

    function label(m as Number) as String {
        if (m == 0) { return "Aus"; }
        return (m / 1000).toString() + (m % 1000 == 0 ? "" : ",5") + " km";
    }
}

// Hauptmenue
class SettingsMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Trinkbrunnen"});
        addItem(new WatchUi.MenuItem("Warnradius", AlarmSettings.label(AlarmSettings.get()), :radius, null));
        addItem(new WatchUi.ToggleMenuItem("Saisonale im Winter", "Nov. bis März",
            :seasonal, AlarmSettings.showSeasonal(), null));
        addItem(new WatchUi.ToggleMenuItem("Auf Friedhöfen", "oft nur zum Gießen",
            :cemetery, AlarmSettings.showCemetery(), null));
    }
}

class SettingsMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId();
        if (id == :radius) {
            var view = new RadiusView();
            WatchUi.pushView(view, new RadiusDelegate(view, item), WatchUi.SLIDE_LEFT);
        } else if (id == :seasonal || id == :cemetery) {
            Application.Properties.setValue(id == :seasonal ? AlarmSettings.KEY_SEASONAL : AlarmSettings.KEY_CEMETERY,
                (item as WatchUi.ToggleMenuItem).isEnabled());
            Application.getApp().onSettingsChanged();
        }
    }
}
