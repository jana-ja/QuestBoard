# Quest Board – Deployment

Auf den eigenen Server, erreichbar unter `https://quest.217-154-117-3.sslip.io`. Ein Skript auf
dem Mac baut die Images, ein Skript auf dem Server schaltet um. Die Automatisierung (CD) folgt.

```
Mac: bauen (linux/amd64) ──push──▶ ghcr.io ──pull──▶ Server: /opt/quest-board/infra
                                                       caddy ◀── Edge-Proxy ◀── Internet
```

Der Server baut nichts, dafür fehlt ihm der Arbeitsspeicher. Er holt fertige Images aus der
**Container-Registry** von GitHub (GHCR). Der Tag eines Images ist der Commit, aus dem es
gebaut wurde.

Voraussetzung ist der Edge-Proxy mit dem Docker-Netz `edge` (Repository `jana-ja/Server`).

## Neue Version ausliefern

**1. Auf dem Mac**, im Hauptordner des Repositories auf aktuellem `main`:

```bash
git switch main && git pull
```

```bash
infra/scripts/release.sh
```

Baut beide Images für den Server (`linux/amd64`) und lädt sie hoch. Der Tag ist der aktuelle
Commit. Das Skript bricht ab, wenn uncommittete Änderungen da sind oder der Stand nicht genau
`main` auf GitHub entspricht. Am Ende steht der fertige Befehl für den Server.

**2. Auf dem Server**, `<tag>` durch den ausgegebenen Tag ersetzen:

```bash
sudo /opt/quest-board/infra/scripts/deploy.sh <tag>
```

Was das Skript tut:

1. Images holen. Klappt das nicht, bricht es ab und die alte Version läuft unverändert weiter.
2. Compose-Dateien und `Caddyfile` per `git pull` aktualisieren.
3. `IMAGE_TAG` in der `.env` ändern, neu starten und warten, bis alles `healthy` ist.
4. Von außen über HTTPS prüfen, ob die API antwortet.
5. Wird die neue Version nicht gesund: Logs zeigen und die vorherige Version zurückholen.
6. Sonst ältere Images löschen, bis auf die aktuelle und die vorherige Version.

Beim Umschalten ist die Seite einige Sekunden nicht erreichbar.

## Rollback

Derselbe Befehl mit dem vorherigen Tag. Das Skript zeigt ihn nach jedem Deployment an.

```bash
sudo /opt/quest-board/infra/scripts/deploy.sh <alter-tag>
```

Zurück gehen nur die Images, die Compose-Dateien bleiben auf dem Stand von `main`. Sobald es
Datenbank-Migrationen gibt, reicht das nicht immer: Der alte Code muss zum neuen Schema passen.

## Einmalig: Zugang zur Registry

Die Pakete sind privat. Mac und Server brauchen darum je einen eigenen Zugang.

### Mac: hochladen

```bash
gh auth refresh -h github.com -s write:packages
```

Erweitert deinen GitHub-Login um das Recht, Images hochzuladen. Es öffnet sich der Browser.

```bash
gh auth token | docker login ghcr.io -u jana-ja --password-stdin
```

Übergibt den Token direkt an Docker, ohne dass er im Terminal oder in der History steht.

### Server: nur herunterladen

Auf GitHub unter Settings → Developer settings → Personal access tokens → Tokens (classic)
einen Token anlegen, der **nur** `read:packages` darf. Docker speichert ihn auf dem Server
unverschlüsselt, darum darf er nichts verändern können.

```bash
sudo docker login ghcr.io -u jana-ja
```

Den Token bei `Password:` einfügen, die Eingabe bleibt unsichtbar. `sudo` ist wichtig: Docker
merkt sich die Anmeldung pro Nutzer, und hier läuft Docker als root. Zum Austauschen denselben
Befehl mit dem neuen Token ausführen und danach den alten auf GitHub löschen.

## Erstes Deployment (Server)

Nur für einen neuen Server. Vorher auf dem Mac `infra/scripts/release.sh` ausführen.

### 1. Platz prüfen

```bash
df -h /
```

Mindestens 1,5 GB sollten frei sein. Die Images brauchen etwa 0,8 GB, das meiste davon PostgreSQL.

### 2. Repository holen

```bash
sudo git clone https://github.com/jana-ja/QuestBoard.git /opt/quest-board
```

```bash
cd /opt/quest-board/infra
```

Gebraucht werden die Compose-Dateien, das `Caddyfile` und das Deploy-Skript. Der Ordner gehört root.

### 3. `.env` anlegen – nur beim ersten Mal

`<tag>` durch den Tag aus `release.sh` ersetzen:

```bash
sudo sh -c 'umask 077; printf "COMPOSE_FILE=compose.yaml:compose.prod.yaml\nIMAGE_TAG=<tag>\nPOSTGRES_PASSWORD=%s\n" "$(openssl rand -hex 32)" > .env'
```

- `umask 077` legt die Datei gleich mit den Rechten `600` an.
- `openssl rand -hex 32` erzeugt das Datenbank-Passwort, ohne es anzuzeigen.
- `COMPOSE_FILE` sagt Compose, welche Dateien gelten. Ohne die Zeile würde es
  `compose.override.yaml` laden und auf dem Server bauen wollen.

**Nicht noch einmal ausführen:** Das neue Passwort würde nicht zur bestehenden Datenbank passen.

### 4. Konfiguration prüfen

```bash
sudo docker compose config --images
```

Erwartet: drei Images, `quest-board-api` und `quest-board-web` mit deinem Tag.

### 5. Images holen

```bash
sudo docker compose pull
```

### 6. Starten

```bash
sudo docker compose up -d --wait
```

`--wait` kehrt erst zurück, wenn alle Dienste `healthy` sind.

### 7. Prüfen

```bash
curl -i https://quest.217-154-117-3.sslip.io/api/health
```

Erwartet: `200` und `{"status":"ok"}`. Im Browser zeigt die Startseite "Verbindung zum Server: ok".

```bash
curl -i https://217-154-117-3.sslip.io/healthz
```

Erwartet: `200`. Magic Personality läuft unverändert weiter.

```bash
free -h
```

Die Spalte `available` zeigt, wie viel Arbeitsspeicher noch Luft ist.

## Wenn etwas nicht geht

| Symptom | Wo nachsehen |
|---|---|
| `502` im Browser | `sudo docker compose ps`: Läuft `caddy`? Hängt er am Netz? `sudo docker network inspect edge` |
| Seite lädt, aber "nicht erreichbar" | `sudo docker compose logs api` |
| `unauthorized` oder `denied` beim Pull | Token fehlt oder ist abgelaufen: "Zugang zur Registry" |
| `not found` beim Pull | Den Tag gibt es nicht: `release.sh` gelaufen? |
| `exec format error` | Image nicht mit `release.sh` gebaut, sondern für den ARM-Mac |
| Compose will bauen | `COMPOSE_FILE` fehlt in `.env` |

## Noch offen

Die Datenbank ist noch leer und wird nicht gesichert. Bevor echte Daten hineinkommen,
braucht sie ein Backup, auch außerhalb dieses Servers.
