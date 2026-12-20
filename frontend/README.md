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
`CLAUDE.md`, Abschnitt Befehle). Läuft sie nicht, zeigt die Startseite "nicht erreichbar".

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
| `npm run preview` | Den Build aus `dist/` lokal ansehen |

## Struktur

```
src/                 Anwendungscode
src/api/             Typisierter API-Client und generierte Typen (schema.d.ts)
tools/api-types/     Generator für die API-Typen, eigene Abhängigkeiten
index.html           Einstiegsseite
vite.config.ts       Vite-Konfiguration
tsconfig*.json       TypeScript: App-Code und Konfigurationsdateien getrennt
.oxlintrc.json       Lint-Regeln
.nvmrc               Node-Hauptversion (lokal und in der CI)
package-lock.json    Exakt aufgelöste Versionen – wird eingecheckt
```
