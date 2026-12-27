# Quest Board – Frontend

Single Page App mit React, TypeScript und Vite. Überblick über das Gesamtprojekt:
[README im Root](../README.md).

## Voraussetzungen

- Node.js in der Hauptversion aus `.nvmrc` (aktuell 26) mit npm

Alle Befehle werden im Ordner `frontend/` ausgeführt.

## Einrichten

```bash
npm ci
```

Installiert die Abhängigkeiten exakt so, wie sie in `package-lock.json` festgehalten sind.

## Starten

```bash
npm run dev
```

Startet den Vite-Dev-Server mit Hot Reload unter `http://localhost:5173`. Anfragen an `/api`
leitet er an die API unter `http://127.0.0.1:8000` weiter – die muss dafür laufen (siehe
`CLAUDE.md`, Abschnitt Befehle). Läuft sie nicht, zeigt jede Ansicht eine Fehlermeldung.

## API-Typen erzeugen

```bash
npm run api:generate
```

Exportiert die OpenAPI-Beschreibung aus dem Backend nach `../backend/openapi.json` (braucht
`uv`) und erzeugt daraus `src/api/schema.d.ts`. Beide Dateien werden eingecheckt; die
Typen nie von Hand ändern. Der Generator liegt in `tools/api-types/` mit eigenem Lockfile,
weil er TypeScript 5 braucht, das Frontend selbst aber TypeScript 7 nutzt.

## Prüfen

| Befehl | Zweck |
|---|---|
| `npm run lint` | Linting mit oxlint, inklusive Regeln mit Typinformation; Warnungen zählen als Fehler |
| `npm run typecheck` | Typprüfung mit TypeScript (strikter Modus) |
| `npm run build` | Typprüfung und Produktions-Build nach `dist/` |
| `npm test` | Build, danach die Browser-Tests aus `e2e/` in Handy- und Desktopbreite |
| `npm run preview` | Den Build aus `dist/` lokal ansehen |

Die Browser-Tests brauchen einmalig (und nach einem Update von Playwright) ihren Browser:

```bash
npx playwright install --only-shell chromium
```

Schlägt ein Test fehl, liegt in `test-results/` eine Aufzeichnung. `npx playwright show-trace <datei.zip>`
zeigt jeden Schritt mit der Seite, wie sie in dem Moment aussah. Aus der CI lässt sich der Bericht
in der Übersicht des Laufs herunterladen.

## Eine Grafik austauschen

Die Datei neben `src/design/tokens.css` legen und dort das passende Token setzen, z. B.
`--note-cool-image: url('./note-cool.webp');`. Die Farbe darunter bleibt stehen, sie muss auch ohne
das Bild einen lesbaren Hintergrund ergeben.

## Installierte App

`npm run build` legt den Service Worker `dist/sw.js` mit der Liste aller Dateien an. Im Dev-Server läuft
er nicht. Zum Ausprobieren: `npm run build && npm run preview`. In den Entwicklertools von Chrome steht
er unter "Application", dort lässt er sich auch entfernen.

Das App-Symbol steht in `tools/icons/icon.svg`. Nach einer Änderung `npm run icons` ausführen und die
Dateien aus `public/icons/` mit committen.

## Struktur

```
src/                 Anwendungscode
src/App.tsx          Welche Adresse welche Ansicht zeigt
src/api/             Typisierter API-Client, generierte Typen (schema.d.ts), Fehler
src/board/           Ansicht Quest Board
src/logbook/         Ansicht Logbuch
src/layout/          Rahmen um alle Ansichten, Navigation
src/pwa/             Service Worker starten, neue Version anbieten
src/sound/           Fanfare und Ton-Einstellung
src/state/           Anzeige für Laden und Fehler
src/design/          Design Tokens und Bausteine (Holz, Zettel, Bogen, Siegel, Symbole)
src/i18n/            Alle Texte (de.ts), Datumsformat
e2e/                 Browser-Tests
public/              Manifest und App-Symbole, unverändert ausgeliefert
pwa/                 Service Worker und das Vite-Plugin, das ihn baut
tools/icons/         Erzeugt die App-Symbole aus icon.svg
tools/api-types/     Generator für die API-Typen, eigene Abhängigkeiten
index.html           Einstiegsseite
vite.config.ts       Vite-Konfiguration
tsconfig*.json       TypeScript: App-Code und Konfigurationsdateien getrennt
.oxlintrc.json       Lint-Regeln
.nvmrc               Node-Hauptversion (lokal und in der CI)
package-lock.json    Exakt aufgelöste Versionen – wird eingecheckt
```
