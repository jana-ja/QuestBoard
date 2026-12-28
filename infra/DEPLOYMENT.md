# Quest Board – Deployment

Auf den eigenen Server, erreichbar unter `https://quest.217-154-117-3.sslip.io`. Nach
jedem Merge auf `main` geht die neue Version von selbst online. Von Hand geht es auch.

```
GitHub Actions (oder Mac): bauen ──push──▶ ghcr.io ──pull──▶ Server: /opt/quest-board/infra
                                                               caddy ◀── Edge-Proxy ◀── Internet
```

Der Server baut nichts, dafür fehlt ihm der Arbeitsspeicher. Er holt fertige Images aus der
**Container-Registry** von GitHub (GHCR). Der Tag eines Images ist der Commit, aus dem es
gebaut wurde.

Voraussetzung ist der Edge-Proxy mit dem Docker-Netz `edge` (Repository `jana-ja/Server`).

## Automatisch: nach dem Merge

`.github/workflows/deploy.yml` läuft bei jedem Merge auf `main`, der `backend/`, `frontend/` oder
`infra/` ändert (reine Markdown-Änderungen nicht):

1. **release:** führt `release.sh` aus, baut also die Images und lädt sie hoch.
2. **deploy:** meldet sich per SSH beim Server und startet dort `deploy.sh` mit dem neuen Tag.

Ob es geklappt hat, steht auf GitHub unter Actions → deploy. Ist nur der Job `deploy` rot, läuft
in der Regel die vorherige Version weiter; die Logs zeigen den Grund.

Der nächste Merge deployt wieder den neuesten Stand. Nach einem Rollback also erst den Fehler auf
`main` beheben oder die Änderung dort zurücknehmen (`Revert` im PR).

## Von Hand

Zum Beispiel, wenn GitHub Actions gestört ist.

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
3. `IMAGE_TAG` in der `.env` ändern und die Datenbank migrieren. Die alte Version läuft dabei
   weiter. Schlägt eine Migration fehl, bleibt es dabei, und die Datenbank ist unverändert.
4. Neu starten und warten, bis alles `healthy` ist.
5. Von außen über HTTPS prüfen, ob die API antwortet.
6. Wird die neue Version nicht gesund: Logs zeigen und die vorherige Version zurückholen.
7. Sonst ältere Images löschen, bis auf die aktuelle und die vorherige Version.

Beim Umschalten ist die Seite einige Sekunden nicht erreichbar.

## Rollback

Derselbe Befehl mit dem vorherigen Tag. Das Skript zeigt ihn nach jedem Deployment an.

```bash
sudo /opt/quest-board/infra/scripts/deploy.sh <alter-tag>
```

Zurück gehen nur die Images. Die Compose-Dateien bleiben auf dem Stand von `main`, und die
**Datenbank behält das neue Schema**: Migrationen rückwärts laufen zu lassen, könnte Daten löschen.

## Migrationen: passend zur vorherigen Version

Alter Code muss mit dem neuen Schema zurechtkommen. Er läuft während der Migration noch und nach
einem Rollback wieder. Darum gilt: Eine Migration darf nichts entfernen oder umbenennen, was die
vorherige Version noch benutzt. Solche Änderungen verteilen sich auf mehrere Deployments
(**Expand/Contract**). Beispiel: Die Spalte `title` soll `name` heißen.

| Deployment | Datenbank | Code |
|---|---|---|
| 1. Expand | `name` kommt dazu und darf leer sein | schreibt beide Spalten, liest noch `title` |
| 2. Umstellen | `name` für alte Zeilen füllen | liest `name`, schreibt weiter beide |
| 3. Loslassen | `title` darf leer sein | benutzt nur noch `name` |
| 4. Contract | `title` wird gelöscht | unverändert |

Ohne diese Aufteilung hilft ein Rollback der Images nicht: Der alte Code sucht eine Spalte, die es
nicht mehr gibt. Neue Tabellen und neue Spalten, die leer sein dürfen, sind unkritisch.

## PostgreSQL aktualisieren

Die Version steht nur in `infra/compose.yaml`, die Tests lesen sie von dort. **Dependabot** schaut wöchentlich nach
neuen Unterversionen (18.7 → 18.8) und öffnet einen PR. Er merged nichts, denn ein Merge startet das Deployment.

Vor dem Merge:

1. Ist `check-backend` grün? Dann laufen Migrationen und Tests mit der neuen Version.
2. Die [Release Notes](https://www.postgresql.org/docs/release/) lesen, Abschnitt "Migration to Version 18.x".
   Meist steht dort, dass kein Dump und Restore nötig ist. Manchmal müssen Indizes neu gebaut werden, dann nennen
   sie den passenden `REINDEX`-Befehl. Er läuft nach dem Deployment.
3. Lief das letzte Backup? Healthchecks.io muss grün sein.

Beim Deployment startet die Datenbank neu, die Seite ist dabei kurz weg.

Danach Magic Personality im eigenen Repo auf dieselbe Version bringen. Bis dahin liegen beide Images auf dem Server
und kosten Platz, sonst nichts. Benutzt keiner mehr das alte, auf dem Server löschen. Docker weigert sich, solange
ein Container es noch braucht:

```bash
sudo docker image rm postgres:<alte-version>
```

**Hauptversionen (18 → 19)** schlägt Dependabot nicht vor. Das Datenformat ändert sich, PostgreSQL 19 startet mit den
Daten von 18 nicht. Das braucht einen geplanten Umzug.

## App installieren

| Gerät | Schritte |
|---|---|
| iPhone, iPad | In Safari öffnen, anmelden, Teilen-Menü → "Zum Home-Bildschirm" |
| Android | In Chrome öffnen, anmelden, Menü → "App installieren" oder "Zum Startbildschirm hinzufügen" |
| Desktop | In Chrome oder Edge öffnen, anmelden, Installieren-Symbol in der Adresszeile |

Die installierte App startet aus ihrem eigenen Speicher, auch ohne Verbindung. Quests speichert sie nicht:
Die kommen immer von der API, und die verlangt eine Anmeldung.

**Nach einem Deployment** sucht die App nach der neuen Version, sobald man zu ihr zurückkehrt, und bietet
"Jetzt laden" an. Wer das übersieht, bekommt sie, nachdem die App ganz geschlossen war.

**Wechselt die Adresse** (#52), muss die App neu installiert werden.

## Datenbanknutzer

| Nutzer | Wofür | Darf |
|---|---|---|
| `postgres` | nur der Dienst `db-roles` und Handarbeit | alles (Superuser) |
| `quest_board_owner` | Migrationen | Tabellen anlegen, ändern, löschen |
| `quest_board_api` | die laufende API | Zeilen lesen, schreiben, löschen |

Wird die API angegriffen, lässt sich über sie also nicht das Schema ändern. Vor jedem Start legt der
Dienst `db-roles` die beiden Nutzer an, falls sie fehlen, und setzt Rechte und Passwörter
(`db/roles.sql`). Danach beendet er sich, `Exited (0)` ist bei ihm also richtig. Das funktioniert
auch mit einer Datenbank, die es schon gibt.

### Passwörter setzen (Server)

Einmalig, bevor die Version mit getrennten Nutzern online geht:

```bash
sudo sh -c 'printf "POSTGRES_OWNER_PASSWORD=%s\nPOSTGRES_API_PASSWORD=%s\n" "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" >> /opt/quest-board/infra/.env'
```

Hängt zwei zufällige Passwörter an die `.env` an, ohne sie anzuzeigen. Prüfen:

```bash
sudo grep -c '^POSTGRES_.*PASSWORD=.' /opt/quest-board/infra/.env
```

Erwartet: `3`. Fehlt eins, bricht das Deployment ab, und die vorherige Version läuft weiter.

### Prüfen, wer verbunden ist (Server)

```bash
cd /opt/quest-board/infra && sudo docker compose exec db psql -U postgres -c "SELECT DISTINCT usename FROM pg_stat_activity WHERE client_addr IS NOT NULL"
```

Erwartet: nur `quest_board_api`.

### Passwörter ändern (Server)

Den Wert von `POSTGRES_API_PASSWORD` oder `POSTGRES_OWNER_PASSWORD` in der `.env` ersetzen, dann:

```bash
cd /opt/quest-board/infra && sudo docker compose up -d --wait
```

`db-roles` setzt das neue Passwort in der Datenbank, die API startet damit neu. Für
`POSTGRES_PASSWORD` gilt das **nicht**: Der Superuser muss es zuerst in der Datenbank selbst ändern.

## Konten (Server)

Konten gibt es nur über die Kommandozeile, eine Registrierung gibt es nicht. Ohne Anmeldung sind nur die
Dateien der App, `/api/health` und das Anmelden selbst erreichbar. Alles andere beantwortet die API mit
`401`, dafür sorgt für jeden Endpunkt ein Test (`backend/tests/test_access.py`).

Groß- und Kleinschreibung ist beim Namen egal, beim Passwort nicht.

### Anmeldung online prüfen

Nach Änderungen an der Anmeldung, am besten mit Handy und Computer. Zuerst auf dem Mac, ob die API ohne
Anmeldung wirklich nichts herausgibt:

```bash
curl -s -w '\n%{http_code}\n' https://quest.217-154-117-3.sslip.io/api/board
```

Erwartet: `{"detail":"auth.signed_out"}` und `401`. Dann in der App, falls angeboten nach "Jetzt laden":

1. Abmelden. Erwartet: die Login-Seite.
2. Mit falschem Passwort anmelden. Erwartet: "Name oder Passwort stimmt nicht."
3. Richtig anmelden. Erwartet: das Board, und unter "Profil" dein Name.
4. Am Handy die App aus den Hintergrund-Apps entfernen und neu öffnen. Erwartet: gleich das Board, ohne
   Frage nach einem Passwort.
5. Am Computer ebenfalls anmelden und dort "Von allen Geräten abmelden". Dann am Handy zur App
   zurückkehren. Erwartet: die Login-Seite mit "Du bist nicht mehr angemeldet."

Das Abmelden selbst wirkt sofort. Ein anderes Gerät merkt es, sobald es die API das nächste Mal etwas
fragt: beim Zurückkehren zur App, beim Wechsel der Ansicht oder beim Speichern. Bis dahin kann dort noch
stehen, was schon geladen war.

### Passwort setzen oder neu setzen

Auch für den Nutzer, den es schon vor der Anmeldung gab. Seine Quests bleiben, wie sie sind:

```bash
cd /opt/quest-board/infra && sudo docker compose exec api python -m quest_board.set_password <name>
```

Fragt zweimal nach dem Passwort (mindestens 12 Zeichen, die Eingabe bleibt unsichtbar) und meldet den
Nutzer auf allen Geräten ab. Den Namen vergessen?

```bash
cd /opt/quest-board/infra && sudo docker compose exec db psql -U postgres -d quest_board -c "SELECT username, password_hash IS NOT NULL AS has_password FROM users"
```

### Prüfen, ob die API die echte IP sieht

Einmal nach dem ersten Deployment mit Anmeldung. Die API begrenzt Fehlversuche pro IP. Sähe sie nur die
Adresse eines Proxys, würden sich alle einen Zähler teilen. Auf dem Mac absichtlich falsch anmelden:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -H 'Origin: https://quest.217-154-117-3.sslip.io' -H 'Content-Type: application/json' -d '{"username":"test","password":"test"}' https://quest.217-154-117-3.sslip.io/api/auth/login
```

Erwartet: `401`. Dann auf dem Server:

```bash
cd /opt/quest-board/infra && sudo docker compose logs api | grep "login failed"
```

Erwartet: deine öffentliche IP. Steht dort eine Adresse mit `172.`, `10.` oder `192.168.`, kommt die echte
nicht an.

### Neues Konto anlegen

Den Namen kannst du frei wählen. Nur zwei, die sich allein in der Groß- und Kleinschreibung unterscheiden,
gehen nicht:

```bash
cd /opt/quest-board/infra && sudo docker compose exec api python -m quest_board.create_user <name>
```

Fragt nach dem Passwort wie oben. Vorgaben sind die Zeitzone `Europe/Berlin` und der Tagesbeginn 4:00 Uhr,
änderbar mit `--time-zone` und `--day-start`.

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

## Einmalig: automatisches Deployment einrichten

GitHub bekommt einen eigenen Nutzer und einen eigenen Schlüssel, der auf dem Server **nur**
`deploy.sh` starten kann. Wird er gestohlen, lässt sich damit eine vorhandene Version ausliefern,
aber keine Shell öffnen.

### 1. Schlüsselpaar erzeugen (Mac)

```bash
ssh-keygen -t ed25519 -N "" -C github-actions-quest-board -f ~/.ssh/quest_board_deploy
```

`-N ""`: ohne Passphrase, denn beim Deployment sitzt niemand davor, der sie eintippt.

```bash
cat ~/.ssh/quest_board_deploy.pub
```

Der **öffentliche** Schlüssel kommt gleich auf den Server.

### 2. Nutzer `deploy` anlegen (Server)

```bash
sudo adduser --disabled-password --gecos "" deploy
```

Ohne Passwort: Anmelden geht nur mit dem Schlüssel.

```bash
echo 'deploy ALL=(root) NOPASSWD: /opt/quest-board/infra/scripts/deploy.sh' | sudo tee /etc/sudoers.d/quest-board-deploy
```

```bash
sudo chmod 440 /etc/sudoers.d/quest-board-deploy && sudo visudo -c
```

Erlaubt genau dieses eine Skript als root, ohne Passwort. `visudo -c` prüft die Datei und muss
überall `parsed OK` melden.

### 3. Schlüssel hinterlegen (Server)

```bash
sudo install -d -m 700 -o deploy -g deploy /home/deploy/.ssh
```

```bash
sudo nano /home/deploy/.ssh/authorized_keys
```

Diese Zeile einfügen und `<öffentlicher-schlüssel>` ersetzen. Es muss **eine** Zeile bleiben:

```
restrict,command="sudo /opt/quest-board/infra/scripts/deploy.sh \"$SSH_ORIGINAL_COMMAND\"" <öffentlicher-schlüssel>
```

- `command=…`: Egal, was der Client ausführen will, es startet immer dieses Skript. Der Wunsch des
  Clients kommt nur als Tag an, und das Skript lehnt alles ab, was kein Commit ist.
- `restrict`: schaltet Terminal, Port-Weiterleitung und Ähnliches ab.

```bash
sudo chown deploy:deploy /home/deploy/.ssh/authorized_keys && sudo chmod 600 /home/deploy/.ssh/authorized_keys
```

```bash
sudo sshd -T | grep -i allowusers
```

Keine Ausgabe ist gut. Steht dort eine Liste, muss `deploy` in der SSH-Konfiguration ergänzt werden.

### 4. Zugang testen (Mac)

```bash
ssh -i ~/.ssh/quest_board_deploy -o IdentitiesOnly=yes deploy@217.154.117.3 bash
```

Erwartet: `Error: usage: deploy.sh <tag> …` und **keine** Shell.

### 5. Umgebung auf GitHub anlegen

Im Repository unter Settings → Environments → New environment: Name `production`. Dann unter
"Deployment branches and tags" → "Selected branches and tags" die Regel `main` hinzufügen. So
kommt kein Lauf auf einem anderen Branch an den Schlüssel.

### 6. Schlüssel zu GitHub bringen (Mac)

```bash
gh secret set DEPLOY_SSH_KEY --env production < ~/.ssh/quest_board_deploy
```

```bash
ssh-keygen -F 217.154.117.3 | grep -v '^#' | gh variable set DEPLOY_KNOWN_HOSTS --env production
```

Das zweite ist der Fingerabdruck des Servers, den dein Mac schon kennt. Damit merkt GitHub, wenn
sich ein fremder Rechner als dein Server ausgibt.

```bash
rm ~/.ssh/quest_board_deploy ~/.ssh/quest_board_deploy.pub
```

Der Schlüssel liegt jetzt nur noch bei GitHub. Geht er verloren, erzeugst du einfach einen neuen.

### 7. Hochladen aus dem Repository erlauben

Auf GitHub unter Profil → Packages, für `quest-board-api` **und** `quest-board-web`: Package
settings → Manage Actions access → Add repository → `QuestBoard`, Rolle **Write**. Nötig, weil
die Pakete vom Mac aus angelegt wurden und noch zu keinem Repository gehören.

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

Danach die Passwörter setzen, wie unter "Datenbanknutzer" beschrieben.

### 4. Konfiguration prüfen

```bash
sudo docker compose config --images
```

Erwartet: drei Images, `quest-board-api` und `quest-board-web` mit deinem Tag.

### 5. Images holen

```bash
sudo docker compose pull
```

### 6. Datenbank migrieren

```bash
sudo docker compose run --rm migrate
```

Startet die Datenbank, legt Nutzer und Tabellen an. Bei späteren Deployments macht das `deploy.sh`.

### 7. Starten

```bash
sudo docker compose up -d --wait
```

`--wait` kehrt erst zurück, wenn alle Dienste `healthy` sind.

### 8. Prüfen

```bash
curl -i https://quest.217-154-117-3.sslip.io/api/health
```

Erwartet: `200` und `{"status":"ok"}`. Im Browser erscheint die Login-Seite. Das erste Konto anlegen: Abschnitt "Konten".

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
| Seite lädt, meldet aber "Der Server ist nicht erreichbar" | `sudo docker compose logs api` |
| `the migration failed` | Der Grund steht darüber im Log. Bei `lock timeout` war eine Tabelle gerade in Benutzung: Lauf wiederholen |
| "Name oder Passwort stimmt nicht" trotz richtigem Passwort | Stimmt der Name? Abfrage unter "Konten". Sonst das Passwort neu setzen |
| Lesen geht, jede Änderung scheitert mit `403` und `auth.foreign_origin` | `AUTH_ALLOWED_ORIGINS` in `compose.prod.yaml` passt nicht zur Adresse im Browser |
| `429` beim Anmelden | Zu viele Fehlversuche. 15 Minuten warten, oder `sudo docker compose restart api` |
| `503` von `/api/health` | Die API erreicht die Datenbank nicht. Grund: `sudo docker compose logs api`. Bei `password authentication failed` passt ein Passwort nicht: `sudo docker compose up -d` setzt die von API und Migrationen neu |
| `service "db-roles" didn't complete successfully` | `sudo docker compose logs db-roles`. Meist passt `POSTGRES_PASSWORD` in `.env` nicht zum Passwort in der Datenbank |
| `unauthorized` oder `denied` beim Pull | Token fehlt oder ist abgelaufen: "Zugang zur Registry" |
| `not found` beim Pull | Den Tag gibt es nicht: `release.sh` gelaufen? |
| `exec format error` | Image nicht mit `release.sh` gebaut, sondern für den ARM-Mac |
| Actions: `denied` beim Push | "Manage Actions access" fehlt für das Paket (Einrichtung, Schritt 7) |
| Actions: `Host key verification failed` | `DEPLOY_KNOWN_HOSTS` fehlt, oder der Server wurde neu aufgesetzt |
| Actions: `Permission denied (publickey)` | Schlüssel in `authorized_keys` oder `DEPLOY_SSH_KEY` prüfen |
| Compose will bauen | `COMPOSE_FILE` fehlt in `.env` |

## Uptime-Check

Better Stack ruft alle 3 Minuten von außen `/api/health` auf und schickt eine Mail, wenn keine 2XX-Antwort kommt,
und noch eine, wenn die App zurück ist. Geprüft wird der ganze Weg: DNS, HTTPS, Edge-Proxy, Caddy, API, Datenbank.
Nicht geprüft wird, ob die Startseite lädt.

| Einstellung | Wert | Warum |
|---|---|---|
| Alert us when | URL becomes unavailable | Alarm bei `502` (API weg) und `503` (Datenbank weg) |
| HTTP method | `GET` | `HEAD` lehnt der Endpunkt ab |
| Confirmation period | 1 Minute | Ein Deployment unterbricht die Seite einige Sekunden, das soll keinen Alarm geben |
| Recovery period | 3 Minuten | So lange muss die App laufen, bis der Ausfall als behoben gilt |

**Probealarm am 28.12.2026** (#110):

| Zeit | Was |
|---|---|
| 22:52 | API gestoppt, Better Stack bemerkt den Ausfall noch in derselben Minute |
| 23:00 | Mail zum Ausfall, nach 8 Minuten |
| 23:01 | API gestartet |
| 23:05 | Mail zur Rückkehr, nach 4 Minuten |

Kommt eine Mail: zuerst `/api/health` im Browser öffnen, dann in der Tabelle "Wenn etwas nicht geht" nachsehen.
Das Backup überwacht Healthchecks.io, siehe [BACKUP.md](BACKUP.md).

## Backup

Einrichten, prüfen und wiederherstellen: [BACKUP.md](BACKUP.md).
Der ganze Server ist weg: [DISASTER-RECOVERY.md](DISASTER-RECOVERY.md).
