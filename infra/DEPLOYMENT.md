# Quest Board – Deployment

Von Hand auf den eigenen Server, erreichbar unter `https://quest.217-154-117-3.sslip.io`.
Skript und Automatisierung (CD) folgen, wenn dieser Weg einmal von Hand lief.

```
Mac: bauen (linux/amd64) ──push──▶ ghcr.io ──pull──▶ Server: /opt/quest-board/infra
                                                       caddy ◀── Edge-Proxy ◀── Internet
```

Der Server baut nichts, dafür fehlt ihm der Arbeitsspeicher. Er holt fertige Images aus der
**Container-Registry** von GitHub (GHCR). Der Tag eines Images ist der Commit, aus dem es
gebaut wurde.

Voraussetzung ist der Edge-Proxy mit dem Docker-Netz `edge` (Repository `jana-ja/Server`).

## Images bauen und hochladen (Mac)

Alle Befehle im Hauptordner des Repositories, im selben Terminal.

### Einmalig: an der Registry anmelden

```bash
gh auth refresh -h github.com -s write:packages
```

Erweitert deinen GitHub-Login um das Recht, Images hochzuladen. Es öffnet sich der Browser.

```bash
gh auth token | docker login ghcr.io -u jana-ja --password-stdin
```

Übergibt den Token direkt an Docker, ohne dass er im Terminal oder in der History steht.

### 1. Sauberen Stand von `main` holen

```bash
git switch main && git pull
```

```bash
git status --short
```

Die Ausgabe muss leer sein. Sonst enthielte das Image Änderungen, die in keinem Commit stehen.

### 2. Tag festlegen

```bash
export TAG=$(git rev-parse --short HEAD) && echo $TAG
```

Den Tag notieren, er wird auf dem Server gebraucht.

### 3. Bauen und hochladen

```bash
docker buildx build --platform linux/amd64 --push -t ghcr.io/jana-ja/quest-board-api:$TAG backend
```

```bash
docker buildx build --platform linux/amd64 --push -t ghcr.io/jana-ja/quest-board-web:$TAG frontend
```

`--platform linux/amd64`: Der Mac hat einen ARM-Prozessor, der Server einen x86-Prozessor.
Ohne die Angabe startet das Image dort nicht (`exec format error`).

### Einmalig: Images öffentlich machen

Neue Pakete sind privat. Auf GitHub unter Profil → Packages für `quest-board-api` und
`quest-board-web`: Package settings → Change visibility → Public. Das Repository ist auch
öffentlich, und Secrets sind nicht enthalten. So braucht der Server keinen Zugang zur Registry.

## Erstes Deployment (Server)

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

Gebraucht werden nur die Compose-Dateien und das `Caddyfile`. Der Ordner gehört root.

### 3. `.env` anlegen – nur beim ersten Mal

`<tag>` durch den notierten Tag ersetzen:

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

## Update

Auf dem Mac neue Images bauen und hochladen, dann auf dem Server:

```bash
cd /opt/quest-board && sudo git pull
```

```bash
cd infra && sudo nano .env
```

`IMAGE_TAG` auf den neuen Tag setzen, den alten für ein Rollback notieren.

```bash
sudo docker compose pull && sudo docker compose up -d --wait
```

Prüfen wie in Schritt 7.

## Rollback

In `infra/.env` wieder den vorherigen `IMAGE_TAG` eintragen, dann:

```bash
sudo docker compose up -d --wait
```

Das alte Image liegt noch auf dem Server, darum geht es schnell. Sobald es
Datenbank-Migrationen gibt, reicht das nicht immer: Der alte Code muss zum neuen Schema passen.

## Wenn etwas nicht geht

| Symptom | Wo nachsehen |
|---|---|
| `502` im Browser | `sudo docker compose ps`: Läuft `caddy`? Hängt er am Netz? `sudo docker network inspect edge` |
| Seite lädt, aber "nicht erreichbar" | `sudo docker compose logs api` |
| `unauthorized` oder `denied` beim Pull | Paket ist noch privat, oder der Tag existiert nicht |
| `exec format error` | Image ohne `--platform linux/amd64` gebaut |
| Compose will bauen | `COMPOSE_FILE` fehlt in `.env` |

## Noch offen

Die Datenbank ist noch leer und wird nicht gesichert. Bevor echte Daten hineinkommen,
braucht sie ein Backup, auch außerhalb dieses Servers.
