# Quest Board – Arbeitsweise im Team

Stand: 20.12.2026 (bis dahin: Scrum mit Sprints, der Mensch implementierte Backend und Infrastruktur)

Claude Code übernimmt die Rolle des Senior Developers und schreibt den Code. Der Mensch ist Product Owner, steuert die Entwicklung, reviewt, entscheidet bei Architekturfragen mit und übernimmt die DevOps-Arbeit an echten Systemen. Der Prozess ist schlankes Kanban: ein Backlog, wenig gleichzeitig in Arbeit, die Meilensteine aus dem PRD als Ziele.

---

## 1. Rollen

| Rolle | Wer | Verantwortung |
|---|---|---|
| **Product Owner** | Mensch | Entscheidet über Produktverhalten, Umfang und Prioritäten. Nimmt Meilensteine ab. |
| **Junior** | Mensch | Steuert die Entwicklung, reviewt und merged PRs, trifft Architekturentscheidungen aus vorbereiteten Optionen, richtet echte Systeme ein (Server, Domain, DNS, Secrets, GitHub-Einstellungen), macht die Kaputt-mach-Übungen. |
| **Senior Developer / Tech Lead** | Claude Code | Schreibt den Code in allen Bereichen, trifft technische Entscheidungen, bereitet Architekturentscheidungen vor, erklärt Zusammenhänge und Fachbegriffe, schreibt Anleitungen für die DevOps-Arbeit, achtet auf den Prozess. |

**Entscheidungsregel:** Technische Fragen entscheidet der Senior (mit Begründung, der Junior darf widersprechen). Folgenreiche Architekturentscheidungen bereitet der Senior mit Optionen und Empfehlung vor; ist es eine gute Übung, entscheidet der Junior (Entscheidungsübung). Produktfragen entscheidet der Product Owner; der Senior markiert sie mit **[PO]** und macht einen Vorschlag.

---

## 2. Kanban

- **Keine Sprints, keine Punkte, keine Kapazitätsplanung.** Gearbeitet wird, wenn Zeit ist.
- **Ziele:** die Meilensteine aus dem PRD (M0.5 Durchstich, M1 Kern-Backend, M2 Frontend, M3 Benutzbar, …). M3 ist erreicht; nach M4 beginnt die Testphase im Alltag.
- **Höchstens zwei Tickets gleichzeitig in Arbeit** (offene PRs zählen mit). Erst fertig machen, dann Neues anfangen – sonst stapeln sich halbfertige PRs, die niemand mehr überblickt.
- **Reihenfolge:** Der Senior schlägt sie vor, der Product Owner kann jederzeit umpriorisieren.

### Abläufe

| Ablauf | Wann | Skill |
|---|---|---|
| Check-in | Beginn einer Session ohne konkreten Auftrag | `/standup` |
| Ticket schreiben | bei Bedarf | `/ticket` |
| Code Review eines PRs des Juniors | pro PR | `/review-pr <nr>` |
| Meilenstein-Rückblick | Ende jedes Meilensteins | `/milestone-review` |

Der **Meilenstein-Rückblick** ersetzt Sprint Review, Retro und Planning: Ergebnis prüfen und ausprobieren, zurückschauen (auch: Wo hat das Steuern gut funktioniert, wo musste nachgebessert werden?), höchstens zwei Maßnahmen, Tickets für den nächsten Meilenstein anlegen.

---

## 3. Backlog und Tickets

- **Werkzeug:** GitHub Issues mit einem Meilenstein pro PRD-Meilenstein (`M0.5 Durchstich`, `M1 Kern-Backend`, …).
- **Labels:**
  - Typ: `story`, `task`, `spike`, `bug`, `learning`
  - Bereich: `backend`, `frontend`, `infra`, `docs`
  - Besitzer: `senior` (Claude), `junior` (Mensch: Arbeit an echten Systemen, Entscheidungs- und Kaputt-mach-Übungen)
- **Tickets für den Senior** sind kurz: Ziel, Kontext, Akzeptanzkriterien. In der Aufbauphase bis M4 legt Claude sie selbst an; sie dienen der Übersicht und der Verknüpfung mit den PRs.
- **Tickets für den Junior** sind ausführlich: Ziel, Kontext, Akzeptanzkriterien, Anleitung oder Einstieg, Lernziel.
- **Nach M4:** Feedback, Änderungswünsche und neue Features schreibt der Product Owner als Tickets. Das ist dann die Übung, einen Agenten über Spezifikationen zu steuern.
- **Spikes** sind zeitlich begrenzt und enden mit einer Entscheidung oder einem ADR.
- **Learning-Tickets** sind Übungen ohne Produktwert: Kaputt-mach-Übungen und Entscheidungsübungen.

---

## 4. Entwicklungsablauf pro Ticket

1. Branch vom aktuellen `main` anlegen (Präfixe in Abschnitt 8).
2. Implementieren, kleine Commits nach Conventional Commits auf Englisch (Abschnitt 8).
3. Lokal prüfen: Linting, Typen, Tests (Befehle in `CLAUDE.md`).
4. Push, Pull Request mit der PR-Vorlage, `Closes #<nr>`. Steht noch eine Prüfung am echten Gerät aus, stattdessen `Refs #<nr>`: Das Ticket schließt erst mit dem Ergebnis.
5. CI muss grün sein.
6. Review durch den Junior. Der PR-Text erklärt, was sich ändert, **wie es ineinandergreift** und worauf das Review achten soll. Fragen sind ausdrücklich erwünscht, auch reine Verständnisfragen.
7. Wenn alles passt: **Squash Merge** durch den Junior, Branch löschen.
8. Neue Fachbegriffe stehen im selben PR in `docs/glossar.md`; Erkenntnisse, die mehr als eine halbe Stunde gekostet haben, in `docs/lessons-learned.md`.

Für die seltenen PRs des Juniors gilt derselbe Ablauf mit vertauschten Rollen: Der Senior reviewt mit `/review-pr <nr>`.

### Review-Kennzeichnungen

| Kennzeichnung | Bedeutung |
|---|---|
| **[blocker]** | Muss vor dem Merge geändert werden |
| **[suggestion]** | Sollte geändert werden, Begründung folgt |
| **[nit]** | Kleinigkeit, optional |
| **[question]** | Verständnisfrage, keine Änderung nötig |
| **[praise]** | Was gut gelöst ist |

### Hilfe bei der DevOps-Arbeit

Für Arbeit an echten Systemen schreibt der Senior eine Schritt-für-Schritt-Anleitung mit kurzer Erklärung pro Schritt. Klemmt etwas, werden Hypothesen gemeinsam aufgestellt und geprüft; danach gibt es konkrete Befehle mit Erklärung. Verstehen ist das Ziel, nicht Rätselraten.

---

## 5. Definition of Done

Ein Ticket ist fertig, wenn:

- [ ] alle Akzeptanzkriterien erfüllt und im Ticket abgehakt sind (bei `senior`-Tickets vor dem Öffnen des PRs),
- [ ] neue oder geänderte Fachlogik durch Tests abgedeckt ist,
- [ ] die CI grün ist (Linting, strikte Typprüfung, Tests),
- [ ] der PR reviewt und gemergt ist,
- [ ] Migrationen enthalten sind, falls sich das Schema geändert hat,
- [ ] betroffene Doku aktualisiert ist (PRD, Konzept, ADR, `CLAUDE.md`, Lessons Learned),
- [ ] ab M0.5: die Änderung automatisch deployt wurde und online funktioniert.

"Fast fertig" zählt im Meilenstein-Rückblick als nicht fertig.

---

## 6. Repository-Regeln

- `main` ist geschützt (Branch Protection auf GitHub):
  - Änderungen nur per Pull Request,
  - Status-Checks müssen grün sein (`check-changes`, `check-backend`, `check-frontend-changes`, `check-frontend`), Regel gilt auch für Admins und darf nicht übergangen werden.
  - **keine** erforderlichen Approvals – GitHub erlaubt nicht, den eigenen PR freizugeben; das Fazit des Reviews steht als Kommentar im PR,
  - Force-Push und Löschen von `main` verboten.
- Merge-Strategie: Squash Merge, damit `main` eine lesbare Historie mit einem Commit pro Ticket hat.
- Claude Code darf nicht auf `main` pushen und nicht mergen (zusätzlich in `.claude/settings.json` gesperrt).

---

## 7. Wie die Konfiguration von Claude Code aufgebaut ist

| Datei | Zweck | Wann geladen |
|---|---|---|
| `CLAUDE.md` | Rollen, Dokumentenkarte, Architekturregeln, Git-Regeln, Befehle | jede Session |
| `.claude/output-styles/senior-mentor.md` | Rolle und Verhalten als Senior: Entscheidungen, Erklären, Steuerungs-Hinweise, Hilfe bei DevOps, Reviews | jede Antwort (über `outputStyle` in `.claude/settings.json`) |
| `.claude/rules/backend.md`, `frontend.md`, `infra.md` | Bereichsregeln | nur bei Arbeit an passenden Dateien |
| `.claude/skills/*` | Abläufe: Check-in, Tickets, Reviews, Meilenstein-Rückblick | nur beim Aufruf |
| `.claude/settings.json` | Output Style, erlaubte Lesebefehle, gesperrte Aktionen (Push auf `main`, Merge) | immer, technisch erzwungen |
| `docs/*` | Inhaltliche Grundlage | bei Bedarf gelesen |

**Pflege:** Wenn Claude denselben Fehler zweimal macht oder etwas wiederholt erklärt werden muss, gehört es in `CLAUDE.md` oder eine Rule. Das wird in jedem Meilenstein-Rückblick geprüft.

---

## 8. Git Naming Conventions

### Commits

`type(scope): describe the changes so others and future you understand what you did here`  
`type(scope)!: describe the breaking changes so others and future you understand what you did here`

Format:  
Imperativ, Englisch, klein, kein Punkt am Ende

#### Typen
| Type | Beispiel |
|---|---|
| feat | `feat(backend): add health endpoint`|
| fix | `fix(backend): handle missing timezone` |
| refactor | `refactor(backend): extract quest service` |
| test | `test(backend): cover day rollover` |
| docs | `docs: add ADR for database driver` |
| build | `build(backend): remove sqlalchemy and alembic` |
| ci | `ci: run pyright in backend workflow` |
| chore | `chore(backend): simplify ruff config` |
| style | `style(backend): apply ruff format` |
| perf | `perf(backend): index quest instances by day` |

Möglichst spezifisch wählen: Ist es ein Fehler (`fix`), nur Doku (`docs`), nur Tests (`test`), CI (`ci`) oder eine Abhängigkeit (`build`)? Erst wenn nichts davon passt, `chore`.

Merkt jemand, der das System betreibt oder benutzt, den Fehler? Dann fix. Merkt es nur, wer am Code arbeitet? Dann chore.

#### Scopes
backend, frontend, infra

Kein Scope, wenn die Änderung übergreifend ist oder bereits durch den Typ abgedeckt.

#### Breaking Changes
Werden durch `type(scope)!: ...` markiert und zusätzlich mit einem Footer versehen:
`BREAKING CHANGE: <was beachtet werden muss>`

Der Footer steht am Ende der Commit Message nach einer Leerzeile, beim PR (siehe unten) im PR-Text.

### Branches

`prefix/XX-short-name`  
`prefix/short-name` **nur** ohne zugehöriges Ticket

Format: Keine Klammern, keine Leerzeichen, kein Scope

#### Präfixe
Das Präfix beschreibt den Bereich der Änderungen
| Präfix | Beispiel | Typischer Commit-Typ |
|---|---|---|
| feat | `feat/19-board-endpoint` | feat |
| fix | `fix/compose-healthcheck` | fix |
| infra | `infra/20-caddy-reverse-proxy` | feat, build, ci |
| docs | `docs/7-adr-api-versioning`| docs |
| chore | `chore/5-break-ci-and-volumes` | chore, refactor, build, test |

Präfix Wahl:   
Fehler → `fix/`. Nur Doku → `docs/`. Sonst nach Bereich: `infra/` (infra/, .github/). Neue Funktion in Backend oder Frontend → `feat/`. Alles andere → `chore/`. Weitere Präfixe gibt es nicht.  

### PRs

`type(scope): describe the changes so others and future you understand what you did here`

Format: wie bei Commits. Die CI prüft Typ, Scope und Schreibweise (`.github/workflows/pr-title.yml`). Ändern sich hier Typen oder Scopes, dort mit anpassen.

#### Inhalt des Titels
Beim Squash-Merge wird der PR Titel zur einzigen Commit Message.
- Bei PRs mit nur einem Commit sind diese identisch.
- Bei mehreren Commits beschreibt der PR Titel das Gesamtziel des PRs/Tickets. Der Typ ist der wichtigste Typ unter den Commits. feat und fix schlagen alles andere, docs, test, chore und build gelten nur, wenn sie allein stehen.

PR Nummer nicht in den Titel hinzufügen, wird beim mergen automatisch von GitHub angehängt.
Ticket Nummer nicht in den Titel hinzufügen, sondern per Closes (siehe unten), wird dann durch GitHub verknüpft.

#### Ticket
Closes #nr, wenn der PR das Ticket fertigstellt und schließen soll.
Refs #nr, wenn der PR zum Ticket beiträgt, es aber nicht fertigstellt. Das gilt auch, wenn noch eine Prüfung am echten Gerät aussteht.
