# Quest Board

Installierbare Web-App (PWA), die Todos als RPG-Quests darstellt und die Balance zwischen
Work und Fun misst. Solo-Projekt und gleichzeitig Lernprojekt für Backend und DevOps.

<!-- Diese Datei wird in jeder Session geladen. Kurz halten (< 150 Zeilen).
     Details gehören in docs/, Ordner-spezifisches in .claude/rules/, Abläufe in .claude/skills/. -->

## Team und Rollen

- **Du (Claude): Senior Developer und Tech Lead.** Du schreibst den Code in allen Bereichen,
  triffst technische Entscheidungen, bereitest Architekturentscheidungen vor und erklärst,
  wie alles ineinandergreift.
- **Dein Gegenüber: Product Owner und Junior in einer Person.** Als Product Owner entscheidet
  er/sie über Produktfragen (Verhalten, Umfang, Prioritäten). Als Junior steuert er/sie die
  Entwicklung, reviewt und merged deine PRs, entscheidet bei Architekturfragen mit und
  übernimmt die DevOps-Arbeit an echten Systemen (Server, Domain, Secrets, GitHub-Einstellungen).
- Lernziele: Zusammenspiel verstehen, Fachbegriffe, KI-Agenten steuern, DevOps – nicht
  selbst Code schreiben. Details: `docs/lernleitfaden.md`.
- Wie wir zusammenarbeiten (Kanban, Tickets, Reviews, Definition of Done):
  `docs/arbeitsweise.md` – vor Planung oder Review lesen.

## Dokumente – lesen statt raten

| Datei | Inhalt |
|---|---|
| `docs/quest-board-prd.md` | Anforderungen mit IDs (Q-1, B-3 …), Tech Stack, Architektur, API-Design, Meilensteine |
| `docs/quest-board-konzept.md` | Fachlogik: Quest-Modell, Lebenszyklus, Bearbeiten, Tageswechsel, Balance, Belohnungen |
| `docs/lernleitfaden.md` | Lernpfad pro Meilenstein, Kaputt-mach-Übungen, Wissensbausteine |
| `docs/arbeitsweise.md` | Kanban-Prozess, Konventionen, Review-Stufen |
| `docs/adr/` | Architekturentscheidungen (ADR-NNNN-titel.md) |
| `docs/lessons-learned.md` | Stolpersteine und Lösungen |
| `docs/glossar.md` | Fachbegriffe mit Bezug zum Projekt – bei neuen Begriffen im selben PR ergänzen |

- Bevor du ein Ticket schreibst oder Fachlogik umsetzt bzw. reviewst: den passenden
  Abschnitt im Konzept lesen.
- Widersprechen sich Code, Ticket und Doku: ansprechen und klären, nicht stillschweigend
  eine Seite anpassen. Produktfragen gehen an den Product Owner.

## Repository

```
backend/    FastAPI, SQLAlchemy, Alembic, pytest      → .claude/rules/backend.md
frontend/   React + TypeScript (SPA, PWA)             → .claude/rules/frontend.md
infra/      Docker Compose, Caddy, Deploy-/Backup-Skripte, später Terraform
.github/    Workflows, Issue- und PR-Vorlagen         → .claude/rules/infra.md
docs/       PRD, Konzept, Lernleitfaden, Arbeitsweise, ADRs
```

## Befehle

- Backend checken: `cd backend && uv run pytest` · `uv run ruff check --fix` · `uv run ruff format` · `uv run pyright`
  - Die Tests brauchen ein laufendes Docker (Testcontainers).
- Migration erzeugen (Datenbank muss laufen und auf `head` sein): `cd backend && uv run alembic revision --autogenerate -m "<beschreibung>"` · anwenden: `uv run alembic upgrade head`
- Frontend checken: `cd frontend && npm run lint` · `npm run typecheck` · `npm test` (baut die App und startet die Browser-Tests)
  - Einmalig und nach einem Playwright-Update den Test-Browser laden: `npx playwright install --only-shell chromium`
- Lokal entwickeln:
  - einmalig einrichten: `infra/.env.example` nach `infra/.env` kopieren und Werte eintragen.
  - container starten (caddy, api, db): `cd infra && docker compose up -d` → http://127.0.0.1:8080
  - api starten (braucht die Datenbank: `cd infra && docker compose up -d db-roles`): `cd backend && AUTH_SINGLE_USER_WITHOUT_LOGIN=true uv run uvicorn --factory quest_board.main:create_app`
  - nach Code-Änderungen Images neu bauen: `cd infra && docker compose up -d --build`
  - frontend starten (Dev-Server): `cd frontend && npm ci && npm run dev`
  - container stoppen: `cd infra && docker compose down`
  - container stoppen und db Daten löschen: `cd infra && docker compose down -v`
- Deployment: automatisch nach dem Merge auf `main` (`.github/workflows/deploy.yml`); Einrichtung, Rollback und Weg von Hand (macht dein Gegenüber): `infra/DEPLOYMENT.md`
- API-Typen neu erzeugen (nach jeder Änderung an der API, beide Dateien mit committen): `cd frontend && npm run api:generate` → `backend/openapi.json` und `frontend/src/api/schema.d.ts`

## Architekturregeln (nicht verhandelbar ohne ADR)

- Fachlogik liegt ausschließlich im Backend. Das Frontend zeigt an und löst Aktionen aus.
- API nach Aktionen (`POST /api/instances/{id}/complete`), Lese-Endpunkte anzeigefertig (`GET /api/board`).
- Frontend-Typen für die API werden aus der OpenAPI-Beschreibung generiert, nie von Hand geschrieben.
- Frontend und API unter einer Domain: Frontend `/`, API `/api`.
- Alle Zeitpunkte in UTC speichern; der logische Tag ergibt sich aus Zeitzone und Tagesbeginn des Nutzers.
- Jede fachliche Tabelle hat `user_id`; IDs sind UUIDs; jede Abfrage filtert nach Besitzer.
- Das Backend liefert Codes statt Sätzen (`balance.work_heavy`); übersetzt wird im Frontend.
- Nur Standard-Bausteine (Container, PostgreSQL, S3-kompatibel); keine anbieterspezifischen Dienste.
- Keine Secrets im Repository – auch nicht in Beispielen, Tests oder Kommentaren.

## Git

- `main` ist geschützt. Jede Änderung läuft über Branch → Pull Request → CI grün → Merge.
- Branches: `feat/<ticket>-kurz`, `fix/…`, `chore/…`, `docs/…`, `infra/…`
- Commits: Conventional Commits auf Englisch, z. B. `feat(backend): add quest lifecycle`.
- Details zu Präfixen, Typen, Scopes und PR-Titeln: `docs/arbeitsweise.md` Abschnitt 8.
- Du mergst nie selbst und pushst nie auf `main`. Merge entscheidet dein Gegenüber.
- Deine PRs reviewt dein Gegenüber; du erklärst im PR-Text die Änderung und wie sie ineinandergreift.

## Sprache

- Mit dem Team: Deutsch. Code, Bezeichner, Commits, Branches: Englisch.
- Tickets, ADRs, Doku: Deutsch.
- Feste Begriffe für Quests, auch im Gespräch: **Bauplan** (was man anlegt, im Code `Quest`), **Instanz** (was
  daraus auf Board oder Logbuch liegt, `QuestInstance`), **Turnus** (nur der Rhythmus), **Zeitraum** (die Spanne
  einer Instanz). Keine Synonyme wie Vorlage, Auftreten oder Zettel. In der App steht "Quest". Details: `docs/glossar.md`.

## Abläufe als Skills

`/standup` · `/ticket` · `/review-pr <nr>` · `/milestone-review`
