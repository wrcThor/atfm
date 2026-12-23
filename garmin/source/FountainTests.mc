import Toybox.Activity;
import Toybox.Application;
import Toybox.Graphics;
import Toybox.Lang;
import Toybox.Math;
import Toybox.Position;
import Toybox.System;
import Toybox.Test;
import Toybox.WatchUi;

// Aufruf: monkeyc ... --unit-test, dann monkeydo <prg> edge1050 -t
(:test)
function testFindsFountainAtItsOwnPosition(logger as Test.Logger) as Boolean {
    // erster Eintrag von tile_195_32: 48.98099, 8.20273
    var f = new FountainFinder();
    f.update(48.98099d, 8.20273d);
    logger.debug("dist=" + f.distance + " id=" + f.id + " name=" + f.name());
    return f.found && f.distance < 2.0 && f.id / 1000 == 195032
        && (f.latE5 - 4898099).abs() <= 1 && (f.lonE5 - 820273).abs() <= 1;
}

(:test)
function testDistanceAndBearing(logger as Test.Logger) as Boolean {
    // 1 km suedlich des Brunnens: Abstand <= 1000 m, und falls es derselbe ist, Richtung Norden
    var f = new FountainFinder();
    f.update(48.97200d, 8.20273d);
    logger.debug("dist=" + f.distance + " north=" + f.north + " id=" + f.id);
    if (!f.found || f.distance > 1001.0) {
        return false;
    }
    if ((f.latE5 - 4898099).abs() <= 1) {
        return f.distance > 990.0 && f.north > 0.999;
    }
    return true;
}

(:test)
function testNoDataOutsideRegion(logger as Test.Logger) as Boolean {
    var f = new FountainFinder();
    f.update(52.52d, 13.40d); // Berlin
    return !f.found && f.tileCount() == 0;
}

(:test)
function testMemoryForDensestArea(logger as Test.Logger) as Boolean {
    // Frankfurt (dichte Gegend): 9 Kacheln laden, Speicher protokollieren
    var before = System.getSystemStats().usedMemory;
    var f = new FountainFinder();
    f.update(50.11d, 8.68d);
    var used = System.getSystemStats().usedMemory - before;
    logger.debug("tiles=" + f.tileCount() + " bytes=" + used + " dist=" + f.distance + " name=" + f.name());
    return f.found && used < 65536;
}

(:test)
function testAlarmOncePerPass(logger as Test.Logger) as Boolean {
    var t = new AlarmTracker();
    t.radius = 1000.0;
    var id = 7;
    // Anfahrt: erst ausserhalb, dann Eintritt in den Radius -> genau ein Ton
    if (t.step(id, 0, 0, 1500.0, 0)) { return false; }
    if (!t.step(id, 0, 0, 990.0, 1000)) { return false; }
    if (t.step(id, 0, 0, 500.0, 2000)) { return false; }
    if (t.step(id, 0, 0, 20.0, 3000)) { return false; }
    // Entfernung steigt um 90 m: noch nicht vorbei; um 110 m: vorbei
    t.step(id, 0, 0, 110.0, 4000);
    if (t.passedNow || t.skipIds.size() != 0) { return false; }
    t.step(id, 0, 0, 130.0, 5000);
    logger.debug("skip=" + t.skipIds);
    return t.passedNow && t.skipIds.size() == 1 && t.skipIds[0] == id;
}

(:test)
function testNearbyFountainsDoNotBeepTwice(logger as Test.Logger) as Boolean {
    var t = new AlarmTracker();
    t.radius = 1000.0;
    if (!t.step(1, 0, 0, 900.0, 0)) { return false; }
    // zweiter Brunnen 30 s spaeter im Radius: still vorgemerkt
    if (t.step(2, 0, 0, 800.0, 30000)) { return false; }
    // auch nach Ablauf der Sperrzeit kein Ton fuer Brunnen 2
    if (t.step(2, 0, 0, 700.0, 90000)) { return false; }
    // dritter Brunnen nach Sperrzeit: Ton
    return t.step(3, 0, 0, 950.0, 100000);
}

(:test)
function testRearmBeyondRadiusPlusMargin(logger as Test.Logger) as Boolean {
    // 2 km Radius: erneut scharf ab 3 km (nicht erst ab 4 km)
    var t = new AlarmTracker();
    t.radius = 2000.0;
    // Brunnen bei (0,0); Position in E5-Einheiten (1 E5 ~ 1,11 m), cosLat = 1
    t.step(5, 0, 0, 900.0, 0);
    t.step(5, 0, 0, 10.0, 1000);
    t.step(5, 0, 0, 120.0, 2000);
    if (t.skipIds.size() != 1) { return false; }
    t.prune(2600.0d, 0.0d, 1.0d);  // ~2,9 km und zurueck: noch gemerkt
    t.prune(2400.0d, 0.0d, 1.0d);
    if (t.entryCount() != 1) { return false; }
    t.prune(2800.0d, 0.0d, 1.0d);  // ~3,1 km, faehrt weiter weg: bleibt ausgeblendet
    if (t.entryCount() != 1 || t.skipIds.size() != 1) { return false; }
    var changed = t.prune(2600.0d, 0.0d, 1.0d); // > 200 m zurueckgefahren: wieder scharf
    if (!changed || t.entryCount() != 0 || t.skipIds.size() != 0) { return false; }
    // erneute Anfahrt piept wieder
    return t.step(5, 0, 0, 900.0, 200000);
}

(:test)
function testAlarmOff(logger as Test.Logger) as Boolean {
    var t = new AlarmTracker();
    t.radius = 0.0;
    // Kein Ton, aber die Vorbeifahrt wird erkannt
    if (t.step(1, 0, 0, 10.0, 0) || t.step(1, 0, 0, 120.0, 90000)) { return false; }
    return t.passedNow && t.skipIds.size() == 1;
}

(:test)
function testFinderSkipsPassedAndSeasonal(logger as Test.Logger) as Boolean {
    var f = new FountainFinder();
    f.update(50.11d, 8.68d);
    var first = f.id;
    f.setFilter([first], 0);
    f.update(50.11d, 8.68d);
    if (!f.found || f.id == first) { return false; }
    // direkt an einem saisonalen Brunnen (Kachel 196_32): ohne Maske gefunden, mit Maske nicht
    var g = new FountainFinder();
    g.update(49.18837d, 8.11928d);
    var seasonal = g.id;
    if (g.distance > 2.0 || (g.flags & FountainFinder.F_SEASONAL) == 0) { return false; }
    g.setFilter([], FountainFinder.F_SEASONAL);
    g.update(49.18837d, 8.11928d);
    logger.debug("first=" + first + " seasonal=" + seasonal + " masked=" + g.id + " flags=" + g.flags);
    return g.found && g.id != seasonal && (g.flags & FountainFinder.F_SEASONAL) == 0;
}

(:test)
function testNotPassedWhenRoadTurnsAwayFarOut(logger as Test.Logger) as Boolean {
    // Strasse fuehrt bei 766 m kurz weg vom Brunnen: darf nicht als vorbei gelten
    var t = new AlarmTracker();
    t.radius = 1000.0;
    t.step(9, 0, 0, 990.0, 0);
    t.step(9, 0, 0, 766.0, 1000);
    t.step(9, 0, 0, 950.0, 2000);
    if (t.passedNow || t.skipIds.size() != 0) { return false; }
    // spaeter echte Vorbeifahrt
    t.step(9, 0, 0, 6.0, 3000);
    t.step(9, 0, 0, 120.0, 4000);
    return t.passedNow && t.skipIds.size() == 1;
}

(:test)
function testArrowDirections(logger as Test.Logger) as Boolean {
    // Fahrt nach Osten; Brunnen im Norden muss links liegen, Pfeilspitze zeigt nach links
    var g = new FountainGuide();
    g.courseE = 1.0;
    g.courseN = 0.0;
    g.finder.east = 0.0;
    g.finder.north = 1.0;
    var tip = (FountainField.arrowPoints(0, 0, 10, g.right(), g.ahead()) as Array)[0] as Array;
    logger.debug("right=" + g.right() + " ahead=" + g.ahead() + " tip=" + tip);
    return g.right() < -0.99 && g.ahead().abs() < 0.01 && (tip[0] as Float) < -9.9 && (tip[1] as Float).abs() < 0.1;
}

(:test)
function testDetailLines(logger as Test.Logger) as Boolean {
    var f = new FountainFinder();
    f.update(49.92898d, 8.30390d); // Brunnen B in Bodenheim
    var before = System.getSystemStats().usedMemory;
    var lines = FountainField.splitLines(f.info());
    logger.debug(f.name() + ": " + lines + " bytes=" + (System.getSystemStats().usedMemory - before));
    return f.name().find("Bodenheim") != null && lines.size() >= 4 && lines[0].find("\n") == null;
}

(:test)
function testFontsFitField(logger as Test.Logger) as Boolean {
    // 3 Felder untereinander: 480 x 265
    var ref = Graphics.createBufferedBitmap({:width => 480, :height => 265});
    var dc = (ref.get() as Graphics.BufferedBitmap).getDc();
    var fonts = [Graphics.FONT_XTINY, Graphics.FONT_TINY, Graphics.FONT_SMALL, Graphics.FONT_MEDIUM, Graphics.FONT_LARGE,
        Graphics.FONT_NUMBER_MILD, Graphics.FONT_NUMBER_MEDIUM, Graphics.FONT_NUMBER_HOT, Graphics.FONT_NUMBER_THAI_HOT];
    for (var i = 0; i < fonts.size(); i++) {
        logger.debug("font " + i + " h=" + dc.getFontHeight(fonts[i]) + " asc=" + Graphics.getFontAscent(fonts[i])
            + " w(1,4)=" + dc.getTextWidthInPixels("1,4", fonts[i]) + " w(name)=" + dc.getTextWidthInPixels("Brunnen Bodenheim", fonts[i]));
    }
    // "Navigation" muss auch in die Schaltflaeche eines halb breiten Felds passen (239 / 2 - 6 - 8)
    var nav = dc.getTextWidthInPixels("Navigation", Graphics.FONT_XTINY);
    logger.debug("w(Navigation)=" + nav);
    return nav <= 105 && dc.getTextWidthInPixels("Brunnen Bodenheim", Graphics.FONT_XTINY) < 468;
}

(:test)
function testFieldDrawsAllViews(logger as Test.Logger) as Boolean {
    // Alle Ansichten in den Feldgroessen des Edge 1050 zeichnen
    var sizes = [[480, 800], [480, 399], [480, 265], [480, 159], [239, 159], [239, 100]];
    var f = new FountainField();
    var info = new Activity.Info();
    info.currentLocation = new Position.Location({:latitude => 49.9275d, :longitude => 8.3039d, :format => :degrees});
    for (var i = 0; i < sizes.size(); i++) {
        var ref = Graphics.createBufferedBitmap({:width => sizes[i][0], :height => sizes[i][1]});
        var dc = (ref.get() as Graphics.BufferedBitmap).getDc();
        f.compute(info);
        f.onUpdate(dc);
        f.showForTest(1);
        f.onUpdate(dc);
        f.showForTest(2);
        f.onUpdate(dc);
        f.showForTest(0);
    }
    return true;
}

(:test)
function testRadiusSteps(logger as Test.Logger) as Boolean {
    // Fruehere Zwischenwerte (200 m, 0,5-km-Stufen) muessen auf einer Stufe landen, nie auf "Aus"
    var old = [0, 200, 500, 1000, 1500, 2000, 2500, 4500, 5000, 99999, -500];
    var want = [0, 1000, 1000, 1000, 2000, 2000, 3000, 5000, 5000, 5000, 0];
    var before = Application.Properties.getValue(AlarmSettings.KEY);
    var ok = true;
    for (var i = 0; i < old.size(); i++) {
        Application.Properties.setValue(AlarmSettings.KEY, old[i]);
        logger.debug(old[i] + " -> " + AlarmSettings.get());
        if (AlarmSettings.get() != want[i]) { ok = false; }
    }
    Application.Properties.setValue(AlarmSettings.KEY, before);
    return ok && AlarmSettings.label(0).equals("Aus") && AlarmSettings.label(2000).equals("2 km");
}

(:test)
function testRadiusMenuSelects(logger as Test.Logger) as Boolean {
    var before = Application.Properties.getValue(AlarmSettings.KEY);
    Application.Properties.setValue(AlarmSettings.KEY, 2000);
    var menu = new RadiusMenu();
    var ok = menu.getItem(6) == null;
    for (var i = 0; i <= 5; i++) {
        var item = menu.getItem(i) as WatchUi.MenuItem;
        if (item.getId() != i * 1000) { ok = false; }
        var sub = item.getSubLabel();
        if ((sub != null && sub.equals("aktiv")) != (i == 2)) { ok = false; }
    }
    Application.Properties.setValue(AlarmSettings.KEY, before);
    return ok;
}

(:test)
function testLateToneWhenStillApproaching(logger as Test.Logger) as Boolean {
    var t = new AlarmTracker();
    t.radius = 2000.0;
    if (!t.step(1, 0, 0, 1900.0, 0)) { return false; }
    // Brunnen 2 kommt in der Sperrzeit dazu: stumm; nachgeholt erst unter 500 m und beim Naeherkommen
    if (t.step(2, 0, 0, 700.0, 20000) || t.step(2, 0, 0, 600.0, 70000)) { return false; }
    if (t.step(2, 0, 0, 650.0, 71000)) { return false; }
    if (!t.step(2, 0, 0, 490.0, 80000)) { return false; }
    return !t.step(2, 0, 0, 300.0, 200000); // nur einmal
}

(:test)
function testTurnAroundShowsFountainAgain(logger as Test.Logger) as Boolean {
    var t = new AlarmTracker();
    t.radius = 2000.0;
    t.step(5, 0, 0, 900.0, 0);
    t.step(5, 0, 0, 10.0, 60000);
    t.step(5, 0, 0, 120.0, 70000);
    t.prune(315.0d, 0.0d, 1.0d);            // ~350 m weiter
    if (t.skipIds.size() != 1) { return false; }
    if (!t.prune(250.0d, 0.0d, 1.0d)) { return false; } // umgekehrt, ~278 m
    if (t.skipIds.size() != 0 || t.step(5, 0, 0, 278.0, 200000)) { return false; } // ohne Ton
    t.step(5, 0, 0, 100.0, 210000);
    t.step(5, 0, 0, 210.0, 220000);          // doch wieder weg: erneut ausgeblendet
    return t.passedNow && t.skipIds.size() == 1;
}

(:test)
function testChoiceSides(logger as Test.Logger) as Boolean {
    // volle Breite; halbes Feld links; halbes Feld rechts mit Feld- und mit Bildschirmkoordinaten
    return !FountainField.rightHalf(100, 480, 480) && FountainField.rightHalf(300, 480, 480)
        && !FountainField.rightHalf(50, 239, 480) && FountainField.rightHalf(200, 239, 480)
        && !FountainField.rightHalf(290, 239, 480) && FountainField.rightHalf(430, 239, 480);
}

(:test)
function testConfirmedFountainsInKiedrich(logger as Test.Logger) as Boolean {
    // Von Hand ergaenzt (build/ergaenzungen.json): beide muessen an ihrer Position gefunden werden
    var f = new FountainFinder();
    f.update(50.04109d, 8.08402d);
    var a = f.name();
    var ok = f.found && f.distance < 2.0;
    f.update(50.04091d, 8.08450d);
    logger.debug(a + " / " + f.name() + " dist=" + f.distance);
    return ok && f.distance < 2.0 && !a.equals(f.name());
}

(:test)
function testVersionInSettings(logger as Test.Logger) as Boolean {
    var v = WatchUi.loadResource(Rez.Strings.AppVersion) as String;
    var menu = new SettingsMenu();
    var data = menu.getItem(3) as WatchUi.MenuItem;
    var item = menu.getItem(4) as WatchUi.MenuItem;
    logger.debug(data.getSubLabel() + " / " + item.getSubLabel());
    return v.length() >= 5 && item.getId() == :version && v.equals(item.getSubLabel())
        && data.getId() == :data && (data.getSubLabel() as String).length() == 25;
}

// Tippen auf den Text schliesst die Angaben, nur die Schaltflaechen speichern oder navigieren
(:test)
function testTapOutsideButtons(logger as Test.Logger) as Boolean {
    var T = WatchUi.DataField.OBSCURE_TOP;
    var B = WatchUi.DataField.OBSCURE_BOTTOM;
    var got = [
        FountainField.buttonAt(100, 300, 480, 800, 690, 480, 800, T | B),  // ganzer Bildschirm: Text
        FountainField.buttonAt(100, 750, 480, 800, 690, 480, 800, T | B),
        FountainField.buttonAt(400, 750, 480, 800, 690, 480, 800, 0),
        FountainField.buttonAt(400, 100, 480, 400, 290, 480, 800, B),      // unteres Feld, y ab dem Feld
        FountainField.buttonAt(400, 350, 480, 400, 290, 480, 800, B),
        FountainField.buttonAt(100, 500, 480, 400, 290, 480, 800, B),      // unteres Feld, y ab dem Bildschirm
        FountainField.buttonAt(100, 750, 480, 400, 290, 480, 800, B),
        FountainField.buttonAt(400, 500, 480, 266, 186, 480, 800, 0),      // mittleres Feld, y ab dem Bildschirm
        FountainField.buttonAt(200, 10, 239, 100, 0, 480, 800, 0),         // kleines Feld: nur Schaltflaechen
        FountainField.buttonAt(50, 700, 239, 100, 0, 480, 800, 0)
    ] as Array<Number>;
    var want = [0, 1, 2, 0, 2, 0, 1, 2, 2, 1] as Array<Number>;
    logger.debug(got.toString());
    return got.toString().equals(want.toString());
}
