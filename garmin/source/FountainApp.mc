import Toybox.Application;
import Toybox.Lang;
import Toybox.WatchUi;

class FountainApp extends Application.AppBase {
    private var _field as FountainField or Null = null;

    function initialize() {
        AppBase.initialize();
    }

    function getInitialView() {
        _field = new FountainField();
        return [_field, new FountainDelegate(_field as FountainField)];
    }

    // Einstellungen am Geraet: Einstellungen der Datenseite (Zahnrad) > Connect IQ-Datenfelder > Trinkbrunnen
    function getSettingsView() {
        return [new SettingsMenu(), new SettingsMenuDelegate()];
    }

    function onSettingsChanged() as Void {
        if (_field != null) {
            (_field as FountainField).loadSettings();
        }
        WatchUi.requestUpdate();
    }
}
