# Quest Board – Backend

API für Quest Board, gebaut mit FastAPI. Überblick über das Gesamtprojekt: [README im Root](../README.md).

## Voraussetzungen

- [uv](https://docs.astral.sh/uv/) – verwaltet Python-Version, Abhängigkeiten und virtuelle Umgebung.
  Python 3.13 muss nicht separat installiert werden; uv lädt die Version aus `.python-version` bei Bedarf selbst.

- Docker – für die lokale Datenbank und die Tests

Alle Befehle werden im Ordner `backend/` ausgeführt.

## Einrichten

```bash
uv sync
```

Legt `.venv/` an und installiert alle Abhängigkeiten exakt so, wie sie in `uv.lock` festgehalten sind
(inklusive der Entwicklungswerkzeuge).

## Starten

Die API braucht die Datenbank aus `infra/` (`cd ../infra && docker compose up -d db-roles`, das
startet auch `db`). Die Passwörter liest sie lokal aus `infra/.env`; Umgebungsvariablen wie `POSTGRES_HOST` haben Vorrang.

```bash
AUTH_SINGLE_USER_WITHOUT_LOGIN=true uv run uvicorn --factory quest_board.main:create_app
```

Mit der Einstellung davor geht es ohne Anmeldung, solange es genau einen Nutzer gibt. Das ist nötig, bis das
Frontend eine Login-Seite hat (#104). Ohne sie antworten die Endpunkte für Quests mit 401 und `auth.signed_out`.

Startet einen Server lokal auf `http://127.0.0.1:8000` auf dem die API läuft.
Interaktive API Dokumentation läuft unter http://127.0.0.1:8000/docs. 

Die Endpunkte für Quests brauchen einen Nutzer. Er wird angelegt, nachdem die Migrationen gelaufen sind,
der Befehl fragt nach einem Passwort (Zeitzone und Tagesbeginn: siehe `--help`):

```bash
uv run python -m quest_board.create_user <name>
```

Ein neues Passwort setzt `uv run python -m quest_board.set_password <name>`.

Ändernde Anfragen (`POST`, `PATCH`, `DELETE`) nimmt die API nur von bekannten Adressen an. Wer sie mit `curl`
ausprobiert, schickt `-H 'Origin: http://localhost:8000'` mit. Warum: [ADR-0004](../docs/adr/0004-sitzungen-statt-jwt.md).

## Prüfen

| Befehl | Zweck |
|---|---|
| `uv run ruff check` | Linting: findet Fehlerquellen und Stilprobleme |
| `uv run ruff format --check` | Formatierung prüfen, ohne Dateien zu ändern |
| `uv run pyright` | Statische Typprüfung (strikter Modus) |
| `uv run pytest` | Tests ausführen |

Die Tests starten mit Testcontainers eine eigene PostgreSQL und räumen sie danach weg. Die lokale
Datenbank rühren sie nicht an, Docker muss aber laufen.

Automatisch korrigieren:

```bash
uv run ruff check --fix
uv run ruff format
```

## Migrationen

Das Schema wird nur über Migrationen geändert, nie von Hand.

| Befehl | Zweck |
|---|---|
| `uv run alembic revision --autogenerate -m "add quests"` | Vergleicht Modelle und Datenbank und schreibt eine neue Migration – danach immer lesen und prüfen |
| `uv run alembic upgrade head` | Bringt die Datenbank auf den neuesten Stand |
| `uv run alembic current` | Zeigt, welcher Stand gerade gilt |

Ein Test schlägt fehl, wenn ein Modell geändert wurde und die Migration dazu fehlt. CHECK-Constraints
erkennt `--autogenerate` nicht, sie werden in der Migration von Hand ergänzt.

Migrationen laufen als `quest_board_owner`, die API als `quest_board_api`, der nur Zeilen lesen und
schreiben darf. Auf dem Server führt `deploy.sh` die Migrationen aus (`python -m quest_board.migrate`). Jede muss
auch zur vorherigen Version passen: [DEPLOYMENT.md](../infra/DEPLOYMENT.md), Abschnitt "Migrationen".

## Struktur

```
src/quest_board/   Anwendungscode
  api/             Router: nehmen HTTP-Anfragen an, rufen einen Service auf
  schemas/         Ein- und Ausgaben der Endpunkte
  services/        Abläufe: laden, Fachlogik anwenden, speichern
  domain/          Fachlogik ohne Datenbank und HTTP: Quest-Modell, Regeln, Kalender
  db/              Tabellen (models.py) und Übersetzung zum Quest-Modell (mapping.py)
  migrations/      Schemaänderungen (Alembic)
tests/             Tests (pytest)
pyproject.toml     Abhängigkeiten und Konfiguration von Ruff und Pyright
uv.lock            Exakt aufgelöste Versionen aller Abhängigkeiten – wird eingecheckt
```
