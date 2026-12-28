# Quest Board – Infrastruktur

Lokale Umgebung mit Docker Compose: Reverse Proxy (`caddy`) mit dem gebauten Frontend, API
(`api`) und Datenbank (`db`) – so, wie es auch auf dem Server läuft. Deployment: [DEPLOYMENT.md](DEPLOYMENT.md). Überblick über das Gesamtprojekt:
[README im Root](../README.md).

## Voraussetzungen

- [Docker Desktop](https://docs.docker.com/desktop/) mit Docker Compose v2 (`docker compose`, nicht `docker-compose`)
- Optional für Verbindungen vom Host: der PostgreSQL-Client `psql`, z. B. per `brew install libpq`

Alle Befehle werden im Ordner `infra/` ausgeführt.

## Einrichten

Einmalig die Vorlage kopieren und Werte eintragen:

```bash
cp .env.example .env
```

| Variable | Bedeutung | Default |
|---|---|---|
| `POSTGRES_USER` | Superuser der Datenbank | `postgres` |
| `POSTGRES_PASSWORD` | Passwort des Superusers | - (Pflicht) |
| `POSTGRES_OWNER_PASSWORD` | Passwort von `quest_board_owner` (Migrationen) | - (Pflicht) |
| `POSTGRES_API_PASSWORD` | Passwort von `quest_board_api` (die API) | - (Pflicht) |
| `POSTGRES_DB` | Name der Datenbank (Unterstrich statt Bindestrich) | `quest_board` |
| `POSTGRES_PORT` | Port der Datenbank auf dem Host | `5432` |
| `HTTP_PORT` | Port von Caddy auf dem Host – die eine Adresse für Frontend und API | `8080` |

`.env` enthält Zugangsdaten und wird nicht eingecheckt. Die Passwörter von API und Migrationen lassen
sich jederzeit ändern, `docker compose up -d` übernimmt sie. Superuser, dessen Passwort und Datenbankname
werden nur beim **ersten** Start mit leerem Volume ausgewertet – wer sie später ändert, muss
die Daten mit `docker compose down -v` löschen.

## Starten und Stoppen

| Befehl | Wirkung |
|---|---|
| `docker compose up -d` | Startet alle Dienste im Hintergrund |
| `docker compose up -d --build` | Baut die Images neu und startet alles – nach Code-Änderungen in Backend oder Frontend nötig |
| `docker compose ps` | Zeigt den Status; ein Dienst ist bereit, wenn dort `healthy` steht |
| `docker compose logs caddy` / `logs api` / `logs db` | Zeigt die Logs eines Dienstes |
| `docker compose stop` | Hält den Container an; er bleibt bestehen |
| `docker compose down` | Entfernt den Container; die Daten im Volume bleiben erhalten |
| `docker compose down -v` | Entfernt Container **und Volume – alle Daten sind weg** |

**Wichtig:** `docker compose up` baut ein Image nur, wenn es noch keins gibt – Änderungen an
Code oder Dockerfile landen erst mit `--build` im Container. Im Zweifel prüfen, womit ein
Container wirklich läuft: `docker inspect quest_board-api-1 --format '{{json .Config.Cmd}}'`.

Restart-Policy ist `unless-stopped`: Nach einem Absturz oder Neustart von Docker starten die
Dienste von selbst wieder, außer sie wurden von Hand gestoppt.

## Alles unter einer Adresse

```
Browser → 127.0.0.1:8080 → caddy ─┬─ /api/*    → api:8000  (Container api)
                                  ├─ /assets/* → Dateien aus /srv, lange gecacht
                                  └─ /*        → Dateien aus /srv, sonst index.html
```

- **Frontend:** `frontend/Dockerfile` baut die App mit Node (`npm run build`) und kopiert nur
  `dist/` in ein Caddy-Image. Zur Laufzeit läuft kein Node.
- **Routing:** steht in `Caddyfile` und wird in den Container gemountet. Nach einer Änderung
  reicht `docker compose restart caddy`, kein Neubau.
- **SPA-Fallback:** Unbekannte Pfade wie `/irgendwas` liefern `index.html`; React entscheidet,
  was angezeigt wird. Fehlende Dateien unter `/assets/` bleiben ein echter 404.
- **API:** `backend/Dockerfile` (Multi-Stage mit uv, ohne Dev-Abhängigkeiten, läuft als Benutzer
  `app`). Sie veröffentlicht keinen Port mehr und ist nur über Caddy erreichbar.

Prüfen:

```bash
curl http://127.0.0.1:8080/api/health
```

Läuft die API nicht, antwortet Caddy unter `/api` mit `502 Bad Gateway`. Läuft sie, erreicht aber
die Datenbank nicht, antwortet sie selbst mit `503` und `health.database_unavailable`; der Grund
steht in `docker compose logs api`.

**Zwei Wege lokal:** Der Stack hier zeigt das Zusammenspiel wie in Produktion. Für die tägliche
Arbeit am Code bleibt `uv run uvicorn …` (Port 8000) plus `npm run dev` (Port 5173) schneller,
weil Änderungen ohne Neubau sichtbar sind. Beides kann gleichzeitig laufen.

**Datenbank-Port:** `db` behält lokal das Mapping auf `127.0.0.1:5432`, damit `psql` und
Werkzeuge vom Mac aus funktionieren. Es ist nur lokal erreichbar. Auf dem Server gibt es das Mapping nicht.

**Anmeldung:** Wie auf dem Server braucht man auch lokal ein Konto: `docker compose exec api python -m quest_board.create_user <name>`.
Für einen Nutzer von früher ohne Passwort: `docker compose exec api python -m quest_board.set_password <name>`.

**Datenbanknutzer:** Die API darf nur Zeilen lesen und schreiben, das Schema ändert ein eigener Nutzer.
Beide legt der Dienst `db-roles` bei jedem Start an und beendet sich dann. Mehr dazu:
[DEPLOYMENT.md](DEPLOYMENT.md), Abschnitt "Datenbanknutzer". Migrationen im Container ausführen:
`docker compose run --build --rm migrate`.

**HTTPS:** Dieser Caddy spricht nur HTTP (`:80` im Caddyfile). Auf dem Server steht der
Edge-Proxy davor und kümmert sich um HTTPS und Zertifikate.

**Lokal und Produktion:** `compose.yaml` ist die gemeinsame Basis. Lokal lädt Compose
`compose.override.yaml` automatisch dazu (bauen, Ports auf `127.0.0.1`). Auf dem Server gilt
stattdessen `compose.prod.yaml` (fertige Images, Netz `edge`, keine Ports).

## Verbinden

Im Container (kein lokaler Client nötig):

```bash
docker compose exec db psql -U <benutzer> -d <datenbank>
```

Vom Host aus (Passwort wird abgefragt):

```bash
psql -h 127.0.0.1 -p <port> -U <benutzer> -d <datenbank>
```

Der Port ist nur an `127.0.0.1` gebunden, die Datenbank ist also von anderen Rechnern im
Netzwerk aus nicht erreichbar.

## Daten

Die Daten liegen im benannten Volume `quest_board_db_data` (Compose setzt den Projektnamen `quest_board`
davor, weil er durch `name: quest_board` gesetzt wurde). Anzeigen mit:

```bash
docker volume ls --filter name=quest_board
docker volume inspect quest_board_db_data
```

Unter macOS liegt das Volume in der Linux-VM von Docker Desktop, nicht im Dateisystem des Macs.

## Struktur

```
compose.yaml             Gemeinsame Basis: Dienste, Volumes, Healthchecks
compose.override.yaml    Lokal: bauen, Ports auf 127.0.0.1 – wird automatisch geladen
compose.prod.yaml        Server: fertige Images, Netz "edge"
DEPLOYMENT.md            Anleitung: Deployment, Update, Rollback
BACKUP.md                Anleitung: Backup einrichten, wiederherstellen
DISASTER-RECOVERY.md     Anleitung: alles neu aufsetzen, wenn der Server weg ist
scripts/release.sh       Images bauen und hochladen (GitHub Actions oder Mac)
scripts/deploy.sh        Server: auf eine Version umschalten, auch zurück
scripts/backup.sh        Server: Datenbank verschlüsselt sichern
scripts/restore.sh       Backup einspielen, auf dem Server oder lokal
systemd/                 Zeitgeber für das nächtliche Backup
db/roles.sql             Datenbanknutzer und ihre Rechte
Caddyfile                Routing von Caddy: /api → API, sonst Frontend
../backend/Dockerfile    Bauanleitung für das API-Image
../frontend/Dockerfile   Bauanleitung für das Caddy-Image mit dem gebauten Frontend
.env.example   Namen der Umgebungsvariablen, ohne Werte – wird eingecheckt
.env           Eigene Werte – wird nicht eingecheckt
```
