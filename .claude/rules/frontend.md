---
paths:
  - "frontend/**"
---

# Frontend-Regeln

Hier implementierst du selbst (auf eigenem Branch, mit PR, Review durch dein Gegenüber).

## Stack
TypeScript, React (SPA), React Router, Vite, eigener Service Worker (ADR-0003), TanStack Query, openapi-typescript +
openapi-fetch, react-i18next, Playwright.

## Regeln
- Keine Fachlogik. Was angezeigt wird und welche Aktionen erlaubt sind, liefert das Backend.
  Vorläufige Anzeigen (optimistic updates) nur, wenn der Server sie danach bestätigt.
- API-Typen nur aus der generierten Datei; nie eigene Typen für API-Antworten schreiben.
  Fehlt etwas in der API, ist das ein Ticket fürs Backend – nicht im Frontend nachbauen.
- Alle sichtbaren Texte über i18n-Schlüssel (Deutsch in v1). Fehler- und Statuscodes vom
  Backend werden im Frontend übersetzt. Datum und Zahlen über `Intl`.
  - Alle Texte stehen in `src/i18n/de.ts`. Neuer Fehlercode im Backend: dort in `domain/errors.py` eintragen,
    `npm run api:generate`, dann den deutschen Text ergänzen – vorher ist die Typprüfung rot.
- Neue Ansicht: Route in `src/App.tsx`, Rahmen `View`, Daten über `request(api.…)` und `Loaded`
  (zeigt Laden, Fehler und "Erneut versuchen").
- Links zwischen Ansichten mit `ViewLink`, Wechsel im Code mit `useGoToView`, nie direkt mit `Link` oder `navigate`:
  sonst stimmt der Weg der Zurück-Geste nicht mehr.
- Browser-Tests in `e2e/` prüfen, was Nutzer sehen und tun, und suchen Elemente über Rolle und Text.
  Die API ist dort durch `FakeApi` ersetzt, getypt mit den generierten Typen.
- Atmosphäre: Mittelalter-RPG, verspielt, aber lesbar. Abhak-Moment mit Animation und
  Geräusch. Gestaltungsrichtung und Texte sind Produktfragen → [PO] fragen.
- Gestaltung nach Konzept Abschnitt 7: Holzbrett mit angepinnten Zetteln. Grafiken bleiben austauschbar:
  - Farben, Schriften, Hintergründe und Schatten nur als Design Tokens (CSS-Variablen) in
    `src/design/tokens.css`, keine festen Werte in Komponenten.
  - Holz, Zettel, Bogen, Siegel und Symbole sind je eine eigene Komponente ohne Fachbezug (`src/design/`).
  - Bilder sind reine Dekoration: kein Text im Bild, Flächen wachsen mit dem Inhalt, und unter jedem
    Bild liegt eine Farbe, auf der der Text auch ohne das Bild lesbar ist.
- Mobile first (ab 360 px), PWA installierbar.
- Ändert ein PR die Oberfläche, zeigt er Screenshots in Handy- und Desktopbreite.
- Fremde Grafiken, Icons, Schriften, Geräusche nur mit passender Lizenz; Quelle im PR nennen.
