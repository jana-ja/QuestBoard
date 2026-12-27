---
paths:
  - "backend/**"
---

# Backend-Regeln

Hier implementierst du selbst (auf eigenem Branch, mit PR, Review durch dein Gegenüber).
Erkläre im PR, wie die Teile zusammenspielen (Router → Service → Datenbank), und nenne die
Fachbegriffe – siehe Output Style "Senior Mentor".

## Stack
Python, FastAPI, Pydantic v2, SQLAlchemy 2.x (async), Alembic, psycopg 3,
uv, Ruff, Pyright (strict), structlog, pytest + pytest-asyncio + Testcontainers.

## Konventionen
- Typen überall; Pyright im strikten Modus muss grün sein.
- Varianten (Seite, Wiederholung, Verbindlichkeit) als Pydantic Discriminated Unions;
  Fallunterscheidung mit `match` und `assert_never`.
- Fachlogik als reine Funktionen, die "jetzt" als Parameter bekommen – nie `datetime.now()`
  tief in der Logik. So lassen sich Tage in Tests simulieren.
- Schichten: Router (HTTP) → Services (Fachlogik) → Repositories/Queries (Datenbank).
  Router enthalten keine Fachlogik.
- Auswertungen (Balance, Zähler) gern als SQL über SQLAlchemy Core.
- Fehler an die API als Codes (`quest.cannot_return_main`), nicht als Sätze. Alle Codes stehen in
  `domain/errors.py` und kommen von dort in die OpenAPI-Beschreibung.
- Konfiguration über pydantic-settings und Umgebungsvariablen; Balance- und Pool-Konstanten
  gesammelt in einer Settings-Gruppe.
- Jede Schemaänderung als Alembic-Migration; Migrationen sind Teil des PRs.
- Migrationen müssen zur vorherigen Version passen (Expand/Contract, `infra/DEPLOYMENT.md`):
  nichts entfernen oder umbenennen, was sie noch benutzt; neue Pflichtspalten brauchen einen Default.

## Tests
- Jede Fachregel aus `docs/quest-board-konzept.md`, die umgesetzt wird, bekommt mindestens
  einen Test. Besonders: Lebenszyklus, Tageswechsel (inkl. Nachholen und Parallelität),
  Bearbeitungsregeln, Pool-Ziehung.
- Datenbanktests gegen echtes PostgreSQL (Testcontainers), keine SQLite-Abkürzung.
- Ändert eine Migration eine vorhandene Tabelle, läuft sie in einem Test auch mit vorhandenen
  Zeilen. Auf einer leeren Datenbank fällt z. B. ein `NOT NULL` ohne Default nicht auf.
