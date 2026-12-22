import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

// Einstellungen: Warnradius und saisonale Brunnen im Winter ausblenden.
// Am Geraet: Aktivitaetsmenue > Datenfelder > Trinkbrunnen.
module AlarmSettings {
    const KEY = "alarmDistance";
    const KEY_SEASONAL = "hideSeasonal";
    const DEFAULT_M = 1000;
    const VALUES = [0, 200, 500, 1000, 2000];

    function get() as Number {
        var v = Application.Properties.getValue(KEY);
        return (v instanceof Number) ? v : DEFAULT_M;
    }

    function hideSeasonal() as Boolean {
        var v = Application.Properties.getValue(KEY_SEASONAL);
        return (v instanceof Boolean) ? v : true;
    }

    function label(m as Number) as String {
        if (m == 0) { return "Aus"; }
        if (m < 1000) { return m.toString() + " m"; }
        return (m / 1000).toString() + " km";
    }
}

// Hauptmenue
class SettingsMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Trinkbrunnen"});
        addItem(new WatchUi.MenuItem("Warnradius", AlarmSettings.label(AlarmSettings.get()), :radius, null));
        addItem(new WatchUi.ToggleMenuItem("Saisonale im Winter aus", "Nov. bis März",
            :seasonal, AlarmSettings.hideSeasonal(), null));
    }
}

class SettingsMenuDelegate extends WatchUi.Menu2InputDelegate {
    function initialize() {
        Menu2InputDelegate.initialize();
    }

    function onSelect(item as WatchUi.MenuItem) as Void {
        var id = item.getId();
        if (id == :radius) {
            WatchUi.pushView(new AlarmMenu(), new AlarmMenuDelegate(item), WatchUi.SLIDE_LEFT);
        } else if (id == :seasonal) {
            Application.Properties.setValue(AlarmSettings.KEY_SEASONAL, (item as WatchUi.ToggleMenuItem).isEnabled());
            Application.getApp().onSettingsChanged();
        }
    }
}

// Untermenue Warnradius
class AlarmMenu extends WatchUi.Menu2 {
    function initialize() {
        Menu2.initialize({:title => "Warnradius"});
        var cur = AlarmSettings.get();
        for (var i = 0; i < AlarmSettings.VALUES.size(); i++) {
            var m = AlarmSettings.VALUES[i];
            addItem(new WatchUi.MenuItem(AlarmSettings.label(m), m == cur ? "aktiv" : null, m, null));
        }
    }
}

class AlarmMenuDelegate extends WatchUi.Menu2InputDelegate {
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
