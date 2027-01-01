# Quest Board – Glossar

Fachbegriffe, die man braucht, um mit Kollegen über Umsetzung und Architektur zu sprechen.
Pro Begriff: was er bedeutet und wo er im Projekt vorkommt. Neue Begriffe kommen im selben
PR dazu, in dem sie zum ersten Mal auftauchen. Innerhalb eines Bereichs alphabetisch.

---

## Quests

**Bauplan**
Was man anlegt und bearbeitet: Name, Größe, Wiederholung, Start. Der übliche Fachbegriff ist **Definition**, aus der Instanzen entstehen, so wie Container aus einem Image. Im Projekt: `Quest` im Code, z. B. "Robi fahren lassen, wöchentlich ab Freitag, 25.12.".

**Gilde**
Ein Lebensbereich, zu dem Quests gehören können, mit mittelalterlichem Namen. Im Projekt: sechs feste Gilden, z. B. die Burgwacht für den Haushalt; sie ergeben sich aus den Zweigen und werden nie gespeichert (`Guild` im Code).

**Instanz**
Was aus dem Bauplan entsteht und auf dem Board oder im Logbuch liegt; nur sie wird angenommen, abgehakt oder verfällt. Pro Bauplan ist höchstens eine offen, auch eine einmalige Quest kann nacheinander mehrere haben, wenn sie mehrmals angeboten wird. Im Projekt: `QuestInstance` im Code.

**Turnus**
Der Rhythmus einer Quest, z. B. "jede Woche"; er gehört zum Bauplan. Im Projekt: `Fixed` mit `every` und `anchor` in `backend/src/quest_board/domain/quests.py`.

**Zeitraum**
Die Spanne, für die eine Instanz mit festem Turnus steht: von einem Beginn bis zum nächsten, z. B. 25.12. bis 31.12. Im Projekt: `Occurrence` in `backend/src/quest_board/domain/calendar.py`; mit einer kürzeren Lebensspanne endet sie dort schon früher.

**Zweig**
Die Unterteilung einer Gilde und das, was man an der Quest auswählt, auch mehrere. Im Projekt: z. B. Putzen und Haus und Hof bei der Burgwacht, `GuildBranch` im Code; nicht zu verwechseln mit einem Branch in Git.

## Zusammenarbeit und Git

**ADR (Architecture Decision Record)**
Ein kurzes Protokoll einer Architekturentscheidung: Kontext, Entscheidung, verworfene Alternativen, Konsequenzen. Im Projekt: `docs/adr/`, z. B. ADR-0001 Monorepo.

**Branch Protection**
Regeln auf GitHub, die einen Branch schützen, z. B. "nur per PR", "Checks müssen grün sein", "kein Force-Push". Im Projekt: `main` ist so geschützt, auch für Admins (`docs/arbeitsweise.md` Abschnitt 6).

**Breaking Change**
Eine Änderung, nach der bestehende Nutzer einer Schnittstelle nicht mehr funktionieren, ohne selbst etwas zu ändern. Wird in Commits mit `!` und dem Footer `BREAKING CHANGE:` markiert (Abschnitt 8 der Arbeitsweise).

**Conventional Commits**
Eine Konvention für Commit-Messages: `type(scope): beschreibung`, z. B. `feat(backend): add health endpoint`. Maschinenlesbar, damit Changelogs und Versionen automatisch entstehen können.

**Force-Push**
Ein Push, der die Historie auf dem Server überschreibt statt sie zu ergänzen. Kann fremde Commits löschen; auf `main` deshalb verboten (Lessons Learned aus Sprint 1).

**Monorepo**
Ein Repository für mehrere Teilprojekte. Im Projekt: `backend/`, `frontend/`, `infra/` mit jeweils eigener Toolchain (ADR-0001). Gegenbegriff: ein Repository pro Teilprojekt (Polyrepo).

**Pull Request (PR)**
Der Vorschlag, einen Branch in einen anderen zu übernehmen – mit Diff, Diskussion, Review und CI-Ergebnissen. Im Projekt läuft jede Änderung über einen PR.

**Squash Merge**
Beim Merge werden alle Commits eines PRs zu einem einzigen Commit zusammengefasst; der PR-Titel wird zur Commit-Message. Im Projekt die Merge-Strategie, damit `main` einen Commit pro Ticket hat.

## CI/CD

**CD (Continuous Delivery / Deployment)**
Automatisches Ausliefern: Nach dem Merge wird gebaut und die neue Version ohne Handarbeit online gebracht. Im Projekt: `.github/workflows/deploy.yml`.

**CI (Continuous Integration)**
Jede Änderung wird automatisch geprüft (Linting, Typen, Tests), bevor sie in `main` landet. Im Projekt: `.github/workflows/backend.yml` und `frontend.yml`.

**Environment (GitHub)**
Eine benannte Zielumgebung mit eigenen Secrets und Regeln, wer sie benutzen darf. Im Projekt: `production` hält den SSH-Schlüssel für das Deployment und ist nur für Läufe auf `main` offen.

**Pfadfilter**
Eine Bedingung, die einen CI-Job nur startet, wenn sich bestimmte Dateien geändert haben. Im Projekt auf Job-Ebene mit `dorny/paths-filter`, damit Pflicht-Checks trotzdem immer ein Ergebnis melden.

**Pflicht-Check (Required Status Check)**
Ein CI-Job, der grün sein muss, bevor ein PR gemergt werden darf. Im Projekt: `check-changes`, `check-backend`, `check-frontend-changes`, `check-frontend`, `check-pr-title`.

**Pinning**
Eine Abhängigkeit auf eine exakte Version festlegen, damit sich nichts unbemerkt ändert. Es gibt verschiedene Stärken – Digest, Versions-Tag, Versionsbereich plus Lockfile (siehe „Abhängigkeiten und Werkzeuge“); im Projekt: GitHub Actions per Commit-SHA, Images mit festem Tag statt `latest`.

**Rollback**
Zurück auf die vorherige Version, wenn eine neue Probleme macht. Im Projekt: `infra/scripts/deploy.sh` mit dem alten Tag aufrufen; scheitert ein Deployment, macht das Skript es von selbst.

## Abhängigkeiten und Werkzeuge

**Dependabot**
Ein Dienst von GitHub, der nach neuen Versionen von Abhängigkeiten sucht und dafür Pull Requests öffnet. Im Projekt: `.github/dependabot.yml` prüft wöchentlich das PostgreSQL-Image; gemerged wird weiterhin von Hand.

**Digest (Pinning per Prüfsumme)**
Eine Prüfsumme des Inhalts, z. B. `python@sha256:…` bei Images oder die Commit-SHA bei GitHub Actions. Gleicher Digest heißt bit für bit gleicher Inhalt; das ist die stärkste Form des Pinnings, weil niemand sie nachträglich umbiegen kann – im Projekt bei den Actions, bei Images noch nicht.

**Linter**
Ein Werkzeug, das Code auf Fehlermuster und Stilregeln prüft, ohne ihn auszuführen. Im Projekt: Ruff (Backend), oxlint (Frontend).

**Lockfile**
Eine Datei, die die exakten Versionen aller Abhängigkeiten festhält, damit jede Installation identisch ist. Im Projekt: `backend/uv.lock`, `frontend/package-lock.json`.

**Statische Typprüfung**
Typen werden vor dem Ausführen geprüft, sodass viele Fehler gar nicht erst laufen. Im Projekt: Pyright im strikten Modus (Backend), TypeScript (Frontend).

**Versionsbereich**
In `pyproject.toml` und `package.json` steht, welche Versionen erlaubt sind: `>=0.142.2` (diese oder neuer), `^19.3.1` (jede 19.x ab 19.3.1), `~7.0.2` (nur 7.0.x), `5.9.3` (genau diese). Welche Version tatsächlich installiert wird, legt erst das Lockfile fest; im Projekt sind die Werkzeuge in `frontend/tools/api-types/` exakt angegeben.

**Versions-Tag**
Ein lesbarer Name für eine Image-Version, den der Herausgeber aber neu vergeben kann. Je genauer, desto fester: `latest` (gar nicht fest), `postgres:18` (wandert mit jedem 18.x-Update mit), `postgres:18.7` (Unterversion fest, so macht es das Projekt bei der Datenbank), `python:3.13.18-slim-trixie` (Patch-Version und Debian-Release fest, im Projekt für die API).

**Virtuelle Umgebung (venv)**
Ein abgeschlossener Ordner mit dem Python-Interpreter und den Paketen eines Projekts, getrennt vom System. Im Projekt: `backend/.venv`, verwaltet von uv; nicht verschiebbar, weil absolute Pfade darin stehen.

## Container und Betrieb

**Bad Gateway (502)**
Der HTTP-Status, den ein Reverse Proxy schickt, wenn er den Dienst dahinter nicht erreicht. Im Projekt: Caddy antwortet unter `/api` mit 502, wenn der Container `api` nicht läuft.

**Build-Cache**
Docker merkt sich jede Schicht (Layer) eines Images und baut sie nur neu, wenn sich ihre Eingaben geändert haben – ab der ersten geänderten Schicht wird alles danach neu gebaut. Deshalb installiert `backend/Dockerfile` zuerst nur die Abhängigkeiten aus `uv.lock` und kopiert erst danach den Code.

**Build-Kontext**
Die Dateien, die Docker beim Bauen an den Build schickt; nur was darin liegt, kann ins Image kopiert werden. `.dockerignore` schließt Dinge aus, z. B. `.venv` und Caches in `backend/.dockerignore`.

**Compose-Override**
Eine zweite Compose-Datei, die eine Basis ergänzt, damit lokale und Produktions-Umgebung sich nur dort unterscheiden, wo sie müssen. Im Projekt: `compose.yaml` plus `compose.override.yaml` (lokal, automatisch geladen) oder `compose.prod.yaml` (Server).

**Container**
Ein laufender, isolierter Prozess, der aus einem Image gestartet wird. Im Projekt: die Dienste `db` (PostgreSQL) und `api`, bald auch `caddy`.

**Container-Registry**
Ein Speicher für Images, aus dem Server sie herunterladen – was GitHub für Code ist, ist die Registry für gebaute Images. Im Projekt: GitHub Container Registry (`ghcr.io/jana-ja/quest-board-api` und `-web`).

**Cross-Build**
Ein Image für eine andere Prozessor-Architektur bauen als die des eigenen Rechners. Im Projekt: `--platform linux/amd64`, weil der Mac einen ARM- und der Server einen x86-Prozessor hat.

**Dead Man's Switch**
Ein Alarm, der auslöst, wenn eine erwartete Meldung ausbleibt, statt bei einem Fehler. So fällt auch auf, wenn das überwachte System gar nicht mehr läuft. Im Projekt: `backup.sh` meldet jeden Erfolg an Healthchecks.io.

**Disaster Recovery**
Der Plan, wie man nach einem Totalausfall wieder zu einem laufenden System kommt: was woher kommt und in welcher Reihenfolge. Im Projekt: `infra/DISASTER-RECOVERY.md`.

**Docker Compose**
Beschreibt mehrere Container, ihre Netzwerke und Volumes in einer Datei und startet sie gemeinsam. Im Projekt: `infra/compose.yaml`.

**Docker-DNS**
Im Netz eines Compose-Projekts ist jeder Dienst unter seinem Namen erreichbar, z. B. `api` oder `db` statt einer IP-Adresse. So leitet Caddy später `/api` an `http://api:8000` weiter, und die API erreicht die Datenbank unter `db:5432`.

**Dockerfile**
Die Bauanleitung für ein Image: Basis-Image, Schritte, Startbefehl. Im Projekt: `backend/Dockerfile` für die API.

**Edge-Proxy**
Der Reverse Proxy ganz vorne, der als einziger aus dem Internet erreichbar ist und Anfragen nach Hostnamen verteilt. Im Projekt: ein eigener Caddy für alle Projekte auf dem Server (Repository `jana-ja/Server`).

**Environment-Variable**
Ein Konfigurationswert, den ein Prozess von außen bekommt, statt ihn im Code zu haben. Im Projekt: `infra/.env` (nicht im Repo) liefert z. B. das Datenbank-Passwort an Compose.

**Exit-Code**
Die Zahl, mit der ein Programm endet: 0 heißt Erfolg, alles andere Fehler. Im Projekt: `ssh` reicht den Exit-Code von `deploy.sh` weiter, und GitHub Actions färbt danach den Job grün oder rot.

**Externes Netz und Netzwerk-Alias**
Ein Docker-Netz, das keinem Compose-Projekt gehört und mehrere Projekte verbindet; ein Alias gibt einem Dienst darin einen eindeutigen Namen. Im Projekt: Netz `edge`, in dem unser Caddy `quest-board` heißt.

**Healthcheck**
Ein regelmäßiger Test, ob ein Dienst wirklich bereit ist, nicht nur gestartet. Im Projekt: `pg_isready` im Dienst `db`, ein Aufruf von `/api/health` im Dienst `api`.

**Image**
Eine unveränderliche Vorlage (Dateisystem plus Startbefehl), aus der Container entstehen. Wird aus einem Dockerfile gebaut. Im Projekt: `postgres` und das eigene API-Image `quest_board-api`.

**Layer (Schicht)**
Die Änderung am Dateisystem, die eine Anweisung im Dockerfile bewirkt; ein Image ist ein Stapel solcher Schichten. `RUN`, `COPY` und `ADD` erzeugen je einen Layer (`RUN a && b` ist einer), `ENV`, `USER`, `EXPOSE` und `CMD` ändern nur Metadaten; beim Multi-Stage-Build landen nur die Layer der letzten Stufe im Image – ansehen mit `docker history quest_board-api`.

**Lifecycle-Regel**
Eine Regel im Objektspeicher, nach der er Dateien ab einem bestimmten Alter selbst ausblendet oder löscht. Im Projekt: räumt alte Backups weg, weil der Server das nicht darf.

**Liveness und Readiness**
Zwei Fragen an einen Dienst: Läuft der Prozess (Liveness), und kann er wirklich arbeiten (Readiness)? Im Projekt: `/api/health` fragt auch die Datenbank ab, prüft also Readiness, und antwortet ohne Datenbank mit `503`.

**Loopback**
Eine virtuelle Netzwerkschnittstelle (`lo`, Adresse `127.0.0.1`), über die ein System nur mit sich selbst spricht. Jeder Container hat sein eigenes Loopback – lauscht die API dort, ist sie von außen nicht erreichbar (Kaputt-mach-Übung zu #19: `--host 0.0.0.0` in `backend/Dockerfile`).

**Multi-Stage-Build**
Ein Dockerfile mit mehreren `FROM`-Abschnitten: Im ersten wird gebaut (mit Werkzeugen wie uv), ins Endergebnis wird nur das Nötige kopiert. Im Projekt: Der Builder erzeugt die `.venv`, das Laufzeit-Image enthält nur sie – kein uv, kein Quellcode, keine Dev-Abhängigkeiten.

**Network Namespace**
Ein eigener Netzwerkbereich mit eigenen Schnittstellen, IP-Adressen und Ports; jeder Container hat einen. Deshalb ist `127.0.0.1` im Container ein anderer Ort als `127.0.0.1` auf dem Mac, und Container sprechen über das Compose-Netz miteinander (`api:8000`).

**Non-root-User**
Ein Prozess im Container läuft als normaler Benutzer statt als `root`. Gelingt ein Angriff auf die App, hat der Angreifer im Container weniger Rechte. Im Projekt: Benutzer `app` in `backend/Dockerfile`.

**Objektspeicher und Bucket**
Ein Speicher, der Dateien über eine Web-Schnittstelle annimmt und unter einem Namen ablegt; ein Bucket ist der Behälter dafür, mit eigenen Rechten und Regeln. Die Schnittstelle von Amazon S3 ist der gemeinsame Standard vieler Anbieter. Im Projekt: ein privater Bucket bei Backblaze B2 für die Backups (ADR-0005).

**Port-Mapping**
Verbindet einen Port des Hosts mit einem Port im Container, z. B. `127.0.0.1:5432:5432`. Die Bindung an `127.0.0.1` macht den Dienst nur lokal erreichbar.

**Reverse Proxy**
Ein Server, der Anfragen von außen annimmt und an die passenden Dienste dahinter weiterleitet – oft auch für HTTPS zuständig. Er steht vor dem Server und handelt in dessen Namen; ein **Forward Proxy** steht dagegen vor dem Client und handelt in dessen Namen, z. B. ein Firmen-Proxy fürs Surfen. Im Projekt: Caddy (`/` → Frontend, `/api` → API) und lokal der Vite-Dev-Server-Proxy.

**RPO und RTO**
RPO (Recovery Point Objective) sagt, wie viele Daten höchstens verloren gehen dürfen, RTO (Recovery Time Objective), wie lange die Wiederherstellung dauern darf. Im Projekt: RPO etwa ein Tag, weil das Backup täglich läuft; RTO für die Datenbank etwa 4 Minuten, gemessen in #109.

**Secret**
Ein vertraulicher Wert wie ein Passwort oder Schlüssel. Gehört nie ins Repository; im Projekt in `infra/.env`, später in GitHub Actions Secrets und auf dem Server.

**systemd-Timer**
Startet auf Linux Programme nach Zeitplan, wie Cron, kann aber verpasste Läufe nachholen und schreibt ins System-Log. Im Projekt: `infra/systemd/quest-board-backup.timer`.

**TLS-Terminierung**
Der Reverse Proxy nimmt die verschlüsselte HTTPS-Verbindung an und spricht dahinter unverschlüsseltes HTTP mit den Diensten. Im Projekt sobald Server und Domain da sind: Caddy hält das Zertifikat; die API im internen Docker-Netz braucht keins.

**Uptime-Check**
Ein Dienst außerhalb des eigenen Servers ruft regelmäßig eine Adresse auf und alarmiert, wenn keine gute Antwort kommt. Von außen, weil ein ausgefallener Server sich nicht selbst melden kann. Im Projekt: Better Stack prüft `/api/health` und wartet nach einem Fehler eine Minute (**Confirmation Period**), damit ein Deployment keinen Alarm auslöst.

**Volume**
Ein von Docker verwalteter Speicherort, der Daten über das Löschen eines Containers hinaus erhält. Im Projekt: `quest_board_db_data` für die Datenbank; `docker compose down -v` löscht ihn.

## Sicherheit

**Asymmetrische Verschlüsselung (Schlüsselpaar)**
Zwei zusammengehörige Schlüssel: Der öffentliche verschlüsselt nur, der private entschlüsselt. Im Projekt: Der Server verschlüsselt Backups mit dem öffentlichen (`age`), der private liegt nur im Passwortmanager.

**Authentifizierung und Autorisierung**
Authentifizierung klärt, wer jemand ist (Passwort, Schlüssel); Autorisierung klärt, was diese Person darf. Im Projekt auf dem Server: Passwort bei `sudo` und die Regeln in `/etc/sudoers`; später in der App: Anmeldung und die Prüfung nach Besitzer.

**Basic Auth**
Die einfachste Anmeldung in HTTP: Der Browser fragt nach Name und Passwort und schickt beides bei jeder Anfrage mit, darum nur über HTTPS sicher. Im Projekt: schützte die ganze Seite, bis es die Anmeldung in der App gab (#104).

**Blast Radius (Schadensradius)**
Wie weit der Schaden reicht, wenn ein Teil des Systems übernommen wird oder ausfällt. Ihn zu begrenzen verhindert den Einbruch nicht, hält aber die Folgen klein. Im Projekt: Wer die API übernimmt, kommt an die Zeilen, aber nicht an das Schema oder andere Passwörter, weil `migrate` und `db-roles` eigene Container mit eigenen Zugangsdaten sind.

**CSRF (Cross-Site Request Forgery)**
Eine fremde Website lässt den Browser heimlich eine Anfrage an unsere Seite schicken, und der hängt die gespeicherte Anmeldung von selbst an. Im Projekt: Die API nimmt nur JSON an, das löst bei fremden Seiten einen Preflight aus, den sie nie erlaubt; dazu kommen ein `SameSite`-Cookie und die Prüfung des Origins bei jeder ändernden Anfrage (`check_origin` in `api/dependencies.py`).

**Deploy Key**
Ein SSH-Schlüssel, der nur für ein einzelnes Repository gilt, meist nur zum Lesen. Im Projekt: Der Server holt damit das private Repository `jana-ja/Server`, ohne deinen persönlichen Schlüssel zu kennen.

**Fail Closed**
Fehlt etwas oder geht etwas schief, bleibt die Tür zu statt offen (Gegenteil: Fail Open). Im Projekt: Jeder Endpunkt für Quests verlangt eine Sitzung, und `backend/tests/test_access.py` wird rot, wenn ein neuer sie vergisst.

**Forced Command**
Eine Einstellung in `authorized_keys`, die einen SSH-Schlüssel auf einen einzigen Befehl festlegt, egal was der Client ausführen möchte. Im Projekt: Der Schlüssel von GitHub Actions kann auf dem Server nur `deploy.sh` starten.

**Idempotent**
Mehrmals ausführen ergibt dasselbe wie einmal. Im Projekt: `infra/db/roles.sql` läuft vor jedem Start, egal ob es die Nutzer schon gibt; auch der Tageswechsel (`services/rollover.py`) darf beliebig oft laufen.

**Härtung (Hardening)**
Die Angriffsfläche eines Systems verkleinern: abschalten, was nicht gebraucht wird, und Zugänge einschränken. Im Projekt: kein Root-Login, nur SSH-Schlüssel, Firewall, automatische Updates.

**Hash (Passwort-Hash)**
Ein aus dem Passwort berechneter Wert, aus dem es sich nicht zurückrechnen lässt; geprüft wird, indem man die Eingabe genauso hasht. Verfahren wie bcrypt oder Argon2 sind absichtlich langsam, damit massenhaftes Raten teuer wird. Im Projekt: die Passwörter der Nutzer (Argon2, `services/passwords.py`).

**JWT (JSON Web Token)**
Ein signiertes Token, in dem selbst steht, wer der Nutzer ist und wie lange es gilt. Der Server muss nichts nachschlagen, kann es vor Ablauf aber auch nicht widerrufen. Im Projekt bewusst nicht, siehe ADR-0004.

**Known Hosts**
Die Liste der Server-Schlüssel, die ein SSH-Client schon kennt; passt der Schlüssel nicht, bricht er ab, weil sich jemand als der Server ausgeben könnte. Im Projekt: `DEPLOY_KNOWN_HOSTS` für das Deployment aus GitHub Actions.

**Least Privilege**
Jeder Nutzer und Prozess bekommt nur die Rechte, die er wirklich braucht. Im Projekt: Non-root-User im API-Container, Deploy Key nur mit Lesezugriff, API ohne Rechte am Schema, Backup-Schlüssel des Servers nur zum Hochladen.

**Object Lock (Löschsperre)**
Der Speicher verweigert das Löschen und Überschreiben einer Datei für eine festgelegte Zeit, egal wer es versucht. Im Projekt bewusst nicht, siehe ADR-0005.

**Rate Limiting**
Eine Grenze, wie oft jemand etwas in einer bestimmten Zeit tun darf; wer darüber liegt, bekommt 429. Im Projekt: nach zu vielen Fehlversuchen pro Name oder IP nimmt die API eine Weile keine Anmeldung an (`services/login_limit.py`).

**Script Injection**
Fremder Text landet ungeprüft in einem Skript und wird dort als Befehl ausgeführt statt als Text behandelt. Im Projekt: `pr-title.yml` übergibt den PR-Titel darum als Umgebungsvariable, statt ihn direkt ins Skript zu schreiben.

**Sitzung (Session)**
Der Server merkt sich, wer angemeldet ist, und der Browser weist sich mit einer zufälligen ID aus. Löscht der Server seine Zeile, ist die Anmeldung sofort vorbei. Im Projekt: Tabelle `sessions`, in der nur der Hash der ID steht.

**Timing-Angriff (Timing Attack)**
Aus der Dauer einer Antwort auf etwas Geheimes schließen. Im Projekt: Die API prüft auch bei unbekanntem Namen ein Passwort gegen einen Platzhalter, sonst verriete die schnelle Antwort, welche Namen es gibt.

**X-Forwarded-For**
Der Header, in dem ein Proxy die IP des eigentlichen Absenders weitergibt. Jeder kann ihn auch selbst schicken, darum zählt er nur von Proxys, denen man vertraut. Im Projekt: Edge-Proxy → Caddy → API, eingestellt mit `trusted_proxies` im `Caddyfile` und `FORWARDED_ALLOW_IPS` in `compose.yaml`.

## Web und Browser

**CDN (Content Delivery Network)**
Ein Netz von Servern, das statische Dateien wie Skripte, Bilder oder Schriften nah beim Nutzer ausliefert. Funktioniert über Origin-Grenzen hinweg, weil die SOP das Laden solcher Dateien erlaubt; im Projekt nutzen wir keins, Caddy liefert alles selbst aus.

**CORS (Cross-Origin Resource Sharing)**
Lockert die SOP gezielt: Der Server schickt Header wie `Access-Control-Allow-Origin` mit der Liste erlaubter Origins, dann darf JavaScript von dort die Antwort lesen. Schützt Nutzer im Browser, nicht die API; im Projekt brauchen wir es nicht, weil Frontend und API unter einem Origin laufen.

**Cookie**
Ein kleiner Wert, den der Server dem Browser gibt und den der Browser bei jeder Anfrage an dieselbe Adresse von selbst mitschickt. Im Projekt: `__Host-session`, für JavaScript unsichtbar (`HttpOnly`) und durch das Präfix `__Host-` fest an unsere Adresse gebunden.

**Origin**
Die Kombination aus Schema, Host und Port, z. B. `http://localhost:5173`. Schon ein anderer Port ist ein anderer Origin – `http://127.0.0.1:8000` ist für den Browser fremd, auch wenn beides auf demselben Rechner läuft.

**Preflight**
Vor einer „nicht einfachen“ Anfrage an einen fremden Origin (z. B. POST mit JSON) fragt der Browser per `OPTIONS` nach, ob sie erlaubt ist. Antwortet der Server ohne passende CORS-Header, wird die eigentliche Anfrage gar nicht erst gesendet.

**Same-Origin Policy (SOP)**
Sicherheitsregel im Browser: JavaScript darf Antworten nur von seinem eigenen Origin lesen; Bilder, Skripte und CSS von anderen Origins dürfen geladen werden. Im Projekt der Grund für den Dev-Server-Proxy und für die Architekturregel „Frontend und API unter einer Domain“.

**SNI (Server Name Indication)**
Der Browser nennt den gewünschten Hostnamen unverschlüsselt in der ersten Nachricht des TLS-Verbindungsaufbaus, damit der Server das passende Zertifikat wählen kann. Im Projekt unterscheidet der Edge-Proxy so Quest Board und Magic Personality.

## Backend

**Abgeleiteter Wert**
Ein Wert, der bei Bedarf aus anderen berechnet statt gespeichert wird. So kann er nie veralten oder widersprechen. Im Projekt: die Gilden einer Quest ergeben sich aus ihren Zweigen (`guilds_of` in `backend/src/quest_board/domain/guilds.py`), ebenso die Balance aus den Snapshots.

**API-Versionierung**
Mehrere Stände einer API laufen nebeneinander, z. B. `/api/v1` und `/api/v2`, damit fremde Clients nach einer unverträglichen Änderung (**Breaking Change**) weiter funktionieren. Im Projekt bewusst nicht, siehe ADR-0002.

**App Factory**
Eine Funktion, die die Anwendung erzeugt, statt sie beim Import als globale Variable anzulegen – praktisch für Tests und Konfiguration. Im Projekt: `create_app()` in `backend/src/quest_board/main.py`.

**Connection Pool**
Ein Vorrat offener Datenbankverbindungen, die Anfragen sich ausleihen und zurückgeben, statt jedes Mal neu zu verbinden. Im Projekt: die Engine in `backend/src/quest_board/main.py`; `pool_pre_ping` tauscht Verbindungen aus, die einen Neustart der Datenbank nicht überlebt haben.

**Constraint**
Eine Regel, die die Datenbank bei jedem Schreiben selbst prüft, z. B. `CHECK` (Bedingung), `UNIQUE` (keine Doppelten) oder Fremdschlüssel (der Verweis muss existieren). Im Projekt: `backend/src/quest_board/db/models.py`; sie halten auch dann, wenn unser Code einen Fehler hat.

**Datenbankrolle**
Ein Nutzer in der Datenbank mit eigenen Rechten. Im Projekt: `quest_board_owner` ändert das Schema, `quest_board_api` darf nur Zeilen lesen und schreiben (`infra/db/roles.sql`).

**Dependency Injection**
Eine Funktion bekommt von außen, was sie braucht, statt es selbst zu beschaffen. Im Projekt: Ein Endpunkt gibt `SessionDep` als Parameter an, und FastAPI reicht ihm pro Anfrage eine Datenbank-Session.

**Discriminated Union**
Ein Typ, der genau eine von mehreren Varianten ist; ein Feld (hier `type`) sagt, welche. Jede Variante hat nur ihre eigenen Felder, darum lassen sich viele unsinnige Kombinationen gar nicht erst ausdrücken. Im Projekt: Seite, Wiederholung und Verbindlichkeit einer Quest in `backend/src/quest_board/domain/quests.py`.

**Dependency Override**
Im Test wird eine Dependency durch eine eigene ersetzt. Im Projekt: Zeit (`get_now`) und Zufall (`get_random`) kommen als Dependency herein, darum können Tests jeden Tag simulieren und dieselbe Ziehung wiederholen (**Seed**: gleicher Startwert, gleiche Zufallszahlen).

**Double-Checked Locking (prüfen – sperren – erneut prüfen)**
Erst ohne Sperre prüfen, ob etwas zu tun ist, dann sperren und noch einmal prüfen. Die erste Prüfung macht den Normalfall schnell, die zweite verhindert, dass zwei Anfragen dieselbe Arbeit tun. Im Projekt: `ensure_rollover` in `services/rollover.py`.

**Endpunkt**
Eine Adresse der API mit einer HTTP-Methode, z. B. `GET /api/health`. Im Projekt nach Aktionen benannt (`POST /api/instances/{id}/complete`).

**Expand/Contract**
Eine Schemaänderung in mehreren Deployments: erst Neues ergänzen (Expand), dann den Code umstellen, zuletzt Altes entfernen (Contract). So passt die Datenbank immer auch zur vorherigen Version, und ein Rollback bleibt möglich. Im Projekt: Regel für alle Migrationen (`infra/DEPLOYMENT.md`).

**Fixture**
In pytest ein wiederverwendbarer Baustein, den Tests als Parameter bekommen, z. B. ein vorbereiteter Test-Client. Im Projekt: `client` in `backend/tests/conftest.py`.

**Index auf einem Ausdruck (Expression Index)**
Ein Datenbank-Index auf einem berechneten Wert statt auf einer Spalte. Eindeutig angelegt, verbietet er gleiche Ergebnisse. Im Projekt: `lower(username)`, damit es "Hero" und "hero" nicht beide geben kann.

**Migration**
Ein versioniertes Skript, das das Datenbankschema von einem Stand zum nächsten bringt, wie ein Commit für die Tabellenstruktur. Im Projekt: Alembic mit `backend/src/quest_board/migrations/`; die Datenbank merkt sich in `alembic_version`, welcher Stand gilt.

**OpenAPI**
Ein maschinenlesbares Format, das eine API beschreibt: Endpunkte, Parameter, Antworten. FastAPI erzeugt es automatisch; `python -m quest_board.export_openapi` schreibt es ohne laufenden Server nach `backend/openapi.json`, und das Frontend generiert daraus seine Typen.

**ORM (Object-Relational Mapper)**
Übersetzt zwischen Tabellenzeilen und Objekten im Code, sodass man selten SQL von Hand schreibt. Im Projekt: SQLAlchemy; alle Tabellen erben von `Base` in `backend/src/quest_board/db/base.py`.

**Partieller Index**
Ein Index, der nur für Zeilen gilt, die eine Bedingung erfüllen. Im Projekt: `uq_quest_instances_open` erlaubt pro Quest nur eine offene Instanz, aber beliebig viele erledigte.

**PATCH**
Die HTTP-Methode für teilweises Ändern: Nur mitgeschickte Felder ändern sich, der Rest bleibt (`PUT` ersetzt dagegen alles). Im Projekt: `PATCH /api/quests/{id}`; ein fehlendes Feld heißt "so lassen", `null` heißt "entfernen".

**Reine Funktion (Pure Function)**
Eine Funktion, deren Ergebnis nur von ihren Parametern abhängt und die nichts anderes verändert. Im Projekt: Die Kalenderlogik in `backend/src/quest_board/domain/calendar.py` bekommt "jetzt" als Parameter, darum lässt sich jeder Tag im Test simulieren.

**Router**
Bündelt zusammengehörige Endpunkte mit gemeinsamem Präfix. Im Projekt ein Router pro Ressource, z. B. `backend/src/quest_board/api/health.py`.

**Row Lock (Zeilensperre)**
Eine Transaktion sperrt eine Zeile, andere warten, bis sie fertig ist. So kommen sich zwei gleichzeitige Anfragen nicht in die Quere (**Race Condition**). Im Projekt: Jede Aktion im Logbuch und jedes Bearbeiten sperrt zuerst die Quest (`SELECT … FOR UPDATE` in `services/quests.py`), ein Doppelklick auf "Abhaken" zählt darum nur einmal.

**Schichtenarchitektur**
Der Code ist nach Aufgaben getrennt, und jede Schicht ruft nur die darunter auf. Im Projekt: Router (HTTP) → Service (Ablauf und Speichern) → Domain (Fachregeln), z. B. `api/quests.py`, `services/quests.py`, `domain/quests.py`.

**Soft Delete**
Eine Zeile wird nicht gelöscht, sondern nur als gelöscht markiert, damit Verweise und Historie erhalten bleiben. Im Projekt: Schon einmal erledigte Quests bekommen beim Löschen `is_active = false`, nie erledigte verschwinden wirklich (**Hard Delete**).

**Statuscode (HTTP)**
Die Zahl, mit der ein Server sagt, wie eine Anfrage ausging: 2xx geklappt, 4xx Fehler beim Aufrufer, 5xx Fehler beim Server. Im Projekt z. B. 404 (gibt es nicht oder gehört jemand anderem), 409 (passt nicht zum aktuellen Zustand) und 422 (ungültige Eingabe).

**Transaktion**
Mehrere Datenbankbefehle, die nur zusammen gelten: Entweder klappen alle, oder die Datenbank bleibt, wie sie war. Im Projekt: Alle ausstehenden Migrationen laufen in einer Transaktion, das kann PostgreSQL auch bei Schemaänderungen.

**Testcontainers**
Eine Bibliothek, die für die Dauer eines Testlaufs echte Dienste als Wegwerf-Container startet. Im Projekt: `backend/tests/conftest.py` startet PostgreSQL 18, damit Tests dieselbe Datenbank sehen wie die Produktion.

## Frontend

**API-Client (typisiert)**
Eine kleine Bibliothek, über die das Frontend die API aufruft und die dabei Pfade, Parameter und Antworten aus den generierten Typen kennt. Ein Tippfehler im Pfad oder ein falsches Feld fällt schon bei `npm run typecheck` auf. Im Projekt: `openapi-fetch` in `frontend/src/api/client.ts`.

**Back/Forward Cache (bfcache)**
Browser frieren eine verlassene Seite samt Inhalt ein und zeigen sie bei "Zurück" sofort wieder. Nach dem Abmelden könnten so alte Quests auftauchen. Im Projekt: Eine so zurückgeholte Seite lädt sich neu (`frontend/src/auth/Gate.tsx`).

**Browser-Test (End-to-End-Test)**
Ein Test, der die App in einem echten Browser bedient: Seite öffnen, klicken, prüfen, was zu sehen ist. Im Projekt: Playwright in `frontend/e2e/`; die API ist dabei durch feste Antworten ersetzt (**Mock**), damit die Tests schnell sind und auch Fehlerfälle zeigen können.

**Build**
Der Schritt, der Quellcode in auslieferbare Dateien übersetzt und bündelt. Im Projekt: `npm run build` erzeugt `frontend/dist/`.

**Bundling**
Beim Build folgt Vite allen Imports ab `main.tsx` und packt den Code samt Bibliotheken in wenige Dateien, statt hunderte Einzeldateien auszuliefern. Im Projekt: `frontend/dist/assets/index-<hash>.js`.

**Cache Busting (Content-Hash)**
Der Dateiname enthält einen Hash des Inhalts (`index-DTTsnj6E.js`); ändert sich der Code, ändert sich der Name. So darf der Browser die Datei lange cachen und bekommt nach einem Deployment trotzdem sofort die neue Version.

**Client State**
Daten, die nur im Browser leben und dem Server egal sind, im Gegensatz zum Server State. Im Projekt: z. B. Filter und Sortierung von "Alle Quests" in `frontend/src/overview/SelectionProvider.tsx`; nach einem Neustart der App sind sie weg.

**Codegenerierung (API-Typen)**
Code wird aus einer Beschreibung erzeugt statt von Hand geschrieben. Im Projekt: `npm run api:generate` exportiert die OpenAPI-Beschreibung des Backends nach `backend/openapi.json` und erzeugt daraus `frontend/src/api/schema.d.ts` – so bleibt der Vertrag zwischen Backend und Frontend an einer Stelle. Die CI erzeugt beide Dateien neu und schlägt fehl, wenn das Ergebnis von den eingecheckten abweicht (**Drift**).

**Design Tokens**
Benannte Gestaltungswerte (Farben, Schriften, Abstände, Hintergründe), die an einer Stelle stehen und überall nur über ihren Namen benutzt werden, im Web meist als CSS-Variablen. Im Projekt: `frontend/src/design/tokens.css`, damit z. B. eine Holztextur später die einfarbige Fläche ersetzt, ohne dass sich Ansichten ändern.

**Dev-Server mit HMR**
Ein Entwicklungsserver, der Änderungen sofort im Browser zeigt, ohne die Seite neu zu laden (Hot Module Replacement). Im Projekt: `npm run dev` (Vite, Port 5173).

**Dev-Server-Proxy**
Der Vite-Dev-Server leitet Anfragen an `/api` an die lokal laufende API weiter. Der Browser spricht so nur mit einer Adresse (**Same Origin**) und braucht kein CORS – dasselbe Prinzip, das im Compose-Stack Caddy übernimmt (`infra/Caddyfile`). Im Projekt: `server.proxy` in `frontend/vite.config.ts`.

**Guard (Route Guard)**
Ein Baustein vor den Ansichten, der ohne Anmeldung die Login-Seite zeigt. Er ist nur Bedienkomfort, denn Code im Browser lässt sich umgehen: Schützen muss immer die API. Im Projekt: `frontend/src/auth/Gate.tsx`.

**History (Verlauf des Browsers)**
Der Stapel besuchter Adressen, durch den "Zurück" führt. Eine Web-App kann einen Eintrag hinzufügen (**push**) oder den aktuellen ersetzen (**replace**). Im Projekt liegt über dem Quest Board höchstens eine weitere Ansicht (`frontend/src/layout/useGoToView.ts`) und bei offenem Dialog ein Eintrag für ihn (`frontend/src/design/useBackCloses.ts`).

**i18n (Internationalisierung)**
Sichtbare Texte stehen nicht im Code, sondern als Schlüssel mit Übersetzungen; „i18n“ steht für die 18 Buchstaben zwischen i und n. Im Projekt übersetzt das Frontend die Codes des Backends (`balance.work_heavy`); mit react-i18next, alle Texte in `frontend/src/i18n/de.ts`.

**Invalidieren (Cache)**
Zwischengespeicherte Daten als veraltet markieren, damit sie neu vom Server geholt werden. Im Projekt: Nach jeder Aktion im Logbuch lädt das Frontend Logbuch und Board neu (`frontend/src/logbook/useLogbookActions.ts`). Die Alternative ist ein **Optimistic Update**: das Ergebnis sofort anzeigen und zurücknehmen, falls der Server ablehnt.

**Manifest (Web App Manifest)**
Eine kleine JSON-Datei mit Name, Symbolen und Farben, die eine Website installierbar macht. Im Projekt: `frontend/public/manifest.webmanifest`.

**PWA (Progressive Web App)**
Eine Website, die sich wie eine App installieren lässt: eigenes Symbol, eigenes Fenster ohne Adresszeile, Start auch ohne Verbindung. Dafür braucht sie HTTPS, ein Manifest und für den Start ohne Verbindung einen Service Worker.

**Public Suffix List**
Eine öffentliche Liste der Endungen, unter denen verschiedene Leute eigene Adressen haben, z. B. `co.uk` oder `github.io`. Browser erkennen daran, welche Adressen zur selben Website gehören. Im Projekt: `sslip.io` steht nicht darauf, darum gelten fremde `sslip.io`-Adressen als verwandt, und die Anmeldung braucht mehr Schutz als `SameSite` (#103).

**Routing (im Browser)**
Welche Adresse welche Ansicht zeigt, entscheidet bei einer SPA das Frontend selbst, ohne neue Seite vom Server. Im Projekt: React Router, `/board` und `/logbook` in `frontend/src/App.tsx`.

**Server State**
Daten, die dem Server gehören und im Frontend nur zwischengespeichert werden, z. B. das Board. Eine Bibliothek wie TanStack Query kümmert sich um Laden, Ladezustand, Fehler und Neuladen. Im Projekt: `useQuery` in `frontend/src/board/BoardView.tsx`.

**Service Worker**
Ein Skript der Website, das der Browser neben der Seite laufen lässt und das deren Anfragen beantworten kann. Im Projekt speichert er nur die Dateien des Frontends, nie Antworten der API. Eine neue Version **wartet**, bis die alte nicht mehr benutzt wird oder jemand auf "Jetzt laden" klickt: `frontend/pwa/service-worker.js`.

**SPA (Single Page Application)**
Eine Web-App, die einmal geladen wird und danach im Browser zwischen Ansichten wechselt, ohne neue Seiten vom Server zu holen. Braucht beim Ausliefern einen **SPA-Fallback**: Unbekannte Pfade wie `/board` bekommen `index.html`, sonst gäbe es beim Neuladen einen 404. Im Projekt: `try_files {path} /index.html` in `infra/Caddyfile`.

**Tree Shaking**
Beim Bündeln fliegt Code raus, der nirgends importiert wird – auch ungenutzte Teile von Bibliotheken. Hält `frontend/dist/` klein.

**Web Audio API**
Schnittstelle des Browsers, mit der sich Töne berechnen und abspielen lassen, ohne eine Audiodatei zu laden. Browser erlauben Ton erst nach einem Klick, daher wird er beim Abhaken vorbereitet. Im Projekt: die Fanfare in `frontend/src/sound/fanfare.ts`.

## Arbeiten mit KI-Agenten

**Auto Mode**
Ein Modus von Claude Code, in dem Werkzeugaufrufe ohne Rückfrage laufen und eine automatische Prüfung über Regeln entscheidet. Im Projekt sind Push auf `main` und Merge dort gesperrt.

**Context Engineering**
Dem Agenten gezielt das dauerhafte Wissen geben, das er für gute Arbeit braucht – statt es in jeder Anfrage zu wiederholen. Im Projekt: `CLAUDE.md`, Rules, Output Style, `docs/`.

**Output Style**
Eine Datei, die festlegt, wie Claude Code sich verhält und antwortet. Im Projekt: `.claude/output-styles/senior-mentor.md`.

**Rule**
Regeln für Claude Code, die nur geladen werden, wenn an passenden Dateien gearbeitet wird. Im Projekt: `.claude/rules/backend.md`, `frontend.md`, `infra.md`.

**Skill**
Ein wiederverwendbarer Ablauf für Claude Code, per `/name` aufrufbar. Im Projekt: `/standup`, `/ticket`, `/review-pr`, `/milestone-review`.

**Worktree**
Ein zusätzliches Arbeitsverzeichnis desselben Git-Repositorys mit eigenem Branch. Erlaubt, dass mehrere Agenten-Sessions parallel arbeiten, ohne sich gegenseitig Dateien zu ändern.
