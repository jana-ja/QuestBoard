# Quest Board – Infrastruktur

Lokale Entwicklungsumgebung mit Docker Compose: Datenbank (`db`) und API (`api`);
später kommt der Reverse Proxy (Caddy) dazu. Überblick über das Gesamtprojekt:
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
| `POSTGRES_USER` | Benutzer der Datenbank | `postgres` |
| `POSTGRES_PASSWORD` | Passwort dieses Benutzers | - (Pflicht) |
| `POSTGRES_DB` | Name der Datenbank (Unterstrich statt Bindestrich) | `quest_board` |
| `POSTGRES_PORT` | Port der Datenbank auf dem Host | `5432` |
| `API_PORT` | Port der API auf dem Host | `8000` |

`.env` enthält Zugangsdaten und wird nicht eingecheckt. Benutzer, Passwort und Datenbankname
werden nur beim **ersten** Start mit leerem Volume ausgewertet – wer sie später ändert, muss
die Daten mit `docker compose down -v` löschen.

## Starten und Stoppen

| Befehl | Wirkung |
|---|---|
| `docker compose up -d` | Startet alle Dienste im Hintergrund |
| `docker compose up -d --build api` | Baut das API-Image neu und startet die API – nach Code-Änderungen im Backend nötig |
| `docker compose ps` | Zeigt den Status; ein Dienst ist bereit, wenn dort `healthy` steht |
| `docker compose logs db` / `logs api` | Zeigt die Logs eines Dienstes |
| `docker compose stop` | Hält den Container an; er bleibt bestehen |
| `docker compose down` | Entfernt den Container; die Daten im Volume bleiben erhalten |
| `docker compose down -v` | Entfernt Container **und Volume – alle Daten sind weg** |

Restart-Policy ist `unless-stopped`: Nach einem Absturz oder Neustart von Docker starten die
Dienste von selbst wieder, außer sie wurden von Hand gestoppt.

## API im Container

Das Image wird aus `backend/Dockerfile` gebaut (Multi-Stage: uv installiert die Abhängigkeiten
exakt aus `uv.lock`, ohne Dev-Abhängigkeiten; das Laufzeit-Image enthält nur die `.venv` und
läuft als Benutzer `app`, nicht als root). Prüfen:

```bash
curl http://127.0.0.1:8000/api/health
```

Die API im Container und `uv run uvicorn …` lokal nutzen denselben Port 8000 – es kann nur
eine von beiden laufen. Der Vite-Dev-Server (`npm run dev`) leitet `/api` an Port 8000 weiter
und funktioniert mit beiden. Die API spricht noch nicht mit der Datenbank.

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
compose.yaml   Dienste, Volumes, Ports, Healthchecks
../backend/Dockerfile   Bauanleitung für das API-Image
.env.example   Namen der Umgebungsvariablen, ohne Werte – wird eingecheckt
.env           Eigene Werte – wird nicht eingecheckt
```
