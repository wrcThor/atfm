// Einstellungen fuer atfm.de
// MODE "test": Meldungen und Aenderungen werden nur angezeigt, nichts geht an OSM.
// MODE "live": Hinweise und Aenderungen gehen an openstreetmap.org.
window.ATFM = {
  MODE: "test",
  OSM: "https://www.openstreetmap.org",
  API: "https://api.openstreetmap.org",
  // OAuth2-Anwendung auf openstreetmap.org registrieren (Einstellungen -> OAuth 2 Anwendungen),
  // Redirect-URI = Adresse der Seite (z. B. https://atfm.de/), Rechte: write_api, write_notes, read_prefs.
  CLIENT_ID: "l9qsQzvgZOaN0rHLYYmtPxufAU0VK3yoQHBG_PgTgzY",
  HASHTAG: "#atfm",
  // Projektseite im OSM-Wiki, steht in jedem Aenderungssatz (Organised Editing Guidelines)
  WIKI: "https://wiki.openstreetmap.org/wiki/Organised_Editing/Activities/atfm.de",
};
