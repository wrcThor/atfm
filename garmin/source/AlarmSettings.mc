import Toybox.Application;
import Toybox.Lang;
import Toybox.System;
import Toybox.WatchUi;

// Einstellungen: Warnradius, saisonale Brunnen im Winter und Wasserstellen auf Friedhoefen anzeigen.
// Am Geraet: Einstellungen der Datenseite (Zahnrad) > Connect IQ-Datenfelder > Trinkbrunnen.
module AlarmSettings {
    const KEY = "alarmDistance";
    const KEY_SEASONAL = "showSeasonal";
    const KEY_CEMETERY = "showCemetery";
    const DEFAULT_M = 2000;
    const STEP_M = 1000;
    const MAX_M = 5000;

    function get() as Number {
        var v = Application.Properties.getValue(KEY);
        if (!(v instanceof Number)) { return DEFAULT_M; }
        // 200 m und 500 m gab es frueher: nicht zu 0 = "Aus" runden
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
        return (v instanceof Boolean) ? v : false;
    }

    function label(m as Number) as String {
        if (m == 0) { return "Aus"; }
        return (m / 1000).toString() + " km";
    }
}

// Hauptmenue
class SettingsMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Trinkbrunnen"});
        addItem(new WatchUi.MenuItem("Wichtiger Hinweis", "Wasserqualität nicht geprüft", :notice, null));
        addItem(new WatchUi.MenuItem("Warnradius", AlarmSettings.label(AlarmSettings.get()), :radius, null));
        addItem(new WatchUi.ToggleMenuItem("Saisonale im Winter", "Nov. bis März",
            :seasonal, AlarmSettings.showSeasonal(), null));
        addItem(new WatchUi.ToggleMenuItem("Auf Friedhöfen", "oft nur zum Gießen",
            :cemetery, AlarmSettings.showCemetery(), null));
        addItem(new WatchUi.MenuItem("Brunnendaten",
            "OpenStreetMap, " + WatchUi.loadResource(Rez.Strings.DataDate), :data, null));
        addItem(new WatchUi.MenuItem("Version", WatchUi.loadResource(Rez.Strings.AppVersion) as String, :version, null));
    }
}

class SettingsMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId();
        if (id == :notice) {
            WatchUi.pushView(new NoticeMenu(), new WatchUi.Menu2InputDelegate(), WatchUi.SLIDE_LEFT);
        } else if (id == :radius) {
            WatchUi.pushView(new RadiusMenu(), new RadiusMenuDelegate(item), WatchUi.SLIDE_LEFT);
        } else if (id == :seasonal || id == :cemetery) {
            Application.Properties.setValue(id == :seasonal ? AlarmSettings.KEY_SEASONAL : AlarmSettings.KEY_CEMETERY,
                (item as WatchUi.ToggleMenuItem).isEnabled());
            Application.getApp().onSettingsChanged();
        }
    }
}

// Haftungshinweis als Garmin-Menue, die Zeilen sind nur zum Lesen
class NoticeMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Hinweis"});
        var rows = [["Wasserqualität", "wird nicht geprüft"], ["Angaben", "ungeprüft, evtl. veraltet"],
            ["Maßgeblich ist", "die Beschilderung vor Ort"], ["Daten", "aus OpenStreetMap"],
            ["! hinter dem Namen", "Zugang, Kosten, Warnung"],
            System.getDeviceSettings().isTouchScreen ? ["Feldgröße so wählen,", "dass alle Details passen"]
                : ["Grund für das !", "auf atfm.de nachlesen"],
            ["Privates Hobbyprojekt", "kostenlos, ohne Gewinn"]] as Array<Array<String>>;
        for (var i = 0; i < rows.size(); i++) {
            addItem(new WatchUi.MenuItem(rows[i][0], rows[i][1], i, null));
        }
    }
}

// Auswahl des Warnradius. Bewusst ein Garmin-Menue: Selbst gezeichnete Seiten werden in den
// Einstellungen eines Datenfelds auf dem Geraet nicht neu gezeichnet (im Simulator schon).
class RadiusMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Warnradius"});
        var cur = AlarmSettings.get();
        for (var m = 0; m <= AlarmSettings.MAX_M; m += AlarmSettings.STEP_M) {
            addItem(new WatchUi.MenuItem(AlarmSettings.label(m), m == cur ? "aktiv" : null, m, null));
        }
        setFocus(cur / AlarmSettings.STEP_M);
    }
}

class RadiusMenuDelegate extends WatchUi.Menu2InputDelegate {
    private var _parent as WatchUi.MenuItem;

    function initialize(parent as WatchUi.MenuItem) {
        Menu2InputDelegate.initialize();
        _parent = parent;
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var m = item.getId() as Number;
        Application.Properties.setValue(AlarmSettings.KEY, m);
        Application.getApp().onSettingsChanged();
        _parent.setSubLabel(AlarmSettings.label(m));
        WatchUi.popView(WatchUi.SLIDE_RIGHT);
    }
}
