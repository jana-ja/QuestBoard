# Wenn der ganze Server weg ist

Vom leeren Ubuntu 24.04 bis zur laufenden App mit deinen Quests. Ist nur die Datenbank kaputt, reicht
[BACKUP.md](BACKUP.md), Abschnitt "Wiederherstellen".

**Ruhe bewahren:** Die Backups liegen nicht auf dem Server. Der Bucket löscht sie erst nach Wochen, du hast also Zeit.

Stand 28.12.2026: Die Grundeinrichtung (Schritt 2) ist in einem Ubuntu-Container ausprobiert, soweit das dort
geht (nicht: Firewall, Swap einschalten, Neustart), und mit dem echten Server abgeglichen. Die Wiederherstellung der Datenbank ist geübt. Am Stück auf
einem echten neuen Server lief diese Anleitung noch nicht.

## Was woher kommt

| Was | Woher |
|---|---|
| Code, Compose-Dateien, Skripte | GitHub: `QuestBoard`, `Server` (privat), `Magic_Personality` |
| Fertige Images | GitHub Container Registry |
| Quests, Konten, Logbuch | Backup bei Backblaze |
| Privater `age`-Schlüssel, Zugang zu Backblaze und GitHub, `BACKUP_…`-Werte | Passwortmanager |
| `.env`-Dateien | **in keinem Repo**, werden neu geschrieben. Datenbank-Passwörter dürfen neu sein |
| HTTPS-Zertifikate | holt der Edge-Proxy von selbst neu |
| Daten von Magic Personality | ⚠️ **weg.** Die Backups liegen bisher nur auf demselben Server |

## 1. Server und Adresse

Beim Anbieter denselben Server mit **Ubuntu 24.04** neu installieren. Er behält normalerweise seine IP, das
spart viel Arbeit. Deinen öffentlichen SSH-Schlüssel gleich mit hinterlegen, wenn es angeboten wird.

**Nur bei einer neuen IP:** Sie steckt in der Adresse (`…sslip.io`). Zuerst per PR ändern:

- `QuestBoard`: `.github/workflows/deploy.yml` (zweimal), `infra/compose.prod.yaml`, `infra/scripts/deploy.sh`
- `Server`: `edge/caddy/Caddyfile` (zweimal)
- `ALLOWED_HOSTS` in der `.env` von Magic Personality
- ohne PR: die URL des Monitors bei Better Stack

Das Deployment nach dem Merge wird rot, weil der Server noch fehlt. Das Image baut es trotzdem. Die App muss
danach auf den Geräten neu installiert werden.

Meldet SSH auf dem Mac `REMOTE HOST IDENTIFICATION HAS CHANGED`, ist das nach einer Neuinstallation richtig:

```bash
ssh-keygen -R 217.154.117.3
```

## 2. Grundeinrichtung (als root)

**Pakete und Updates**

```bash
apt update && apt upgrade -y && apt install -y docker.io docker-compose-v2 git age ufw unattended-upgrades
```

Auf dem Server von 2026 läuft ein neueres Docker, vermutlich aus den Paketquellen von Docker selbst. Das aus Ubuntu
reicht auch und bekommt seine Updates automatisch mit.

**Swap**, weil der Server nur etwa 850 MB Arbeitsspeicher hat:

```bash
fallocate -l 1G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile && echo '/swapfile none swap sw 0 0' >> /etc/fstab
```

**Eigener Nutzer** mit `sudo`, fragt nach einem Passwort:

```bash
adduser jana && usermod -aG sudo jana
```

```bash
install -d -m 700 -o jana -g jana /home/jana/.ssh && install -m 600 -o jana -g jana /root/.ssh/authorized_keys /home/jana/.ssh/authorized_keys
```

Der zweite Befehl übernimmt den Schlüssel von root. **Jetzt in einem zweiten Terminal prüfen**, dass
`ssh jana@<ip>` und dort `sudo -v` klappen. Erst dann weiter, sonst sperrst du dich aus.

**SSH nur mit Schlüssel, kein root**

```bash
printf 'PermitRootLogin no\nPasswordAuthentication no\n' > /etc/ssh/sshd_config.d/00-quest-board.conf && sshd -t && systemctl restart ssh
```

**Firewall**

```bash
ufw allow 22/tcp && ufw enable
```

Für 80 und 443 braucht `ufw` keine Regel: Ports, die Docker veröffentlicht, gehen an `ufw` vorbei. Hat der
Anbieter eine eigene Firewall, dort 22, 80 und 443 öffnen. Ab hier als `jana` weiterarbeiten.

## 3. Edge-Proxy

Repository `Server`, README, Abschnitt "Edge-Proxy auf einem neuen Server einrichten": Netz `edge`, Deploy Key,
klonen, `.env`, starten.

## 4. Quest Board

1. [DEPLOYMENT.md](DEPLOYMENT.md), "Zugang zur Registry" → "Server", mit einem neuen Token.
2. Den Tag der letzten ausgelieferten Version holen (Mac, im Repository):

   ```bash
   gh run list --workflow deploy.yml --status success --limit 1 --json headSha --jq '.[0].headSha[:7]'
   ```

   Bei einer neuen IP stattdessen den Commit des PRs aus Schritt 1.
3. DEPLOYMENT.md, "Erstes Deployment", mit diesem Tag. **Kein Konto anlegen**, das kommt aus dem Backup.
4. [BACKUP.md](BACKUP.md), "Wiederherstellen": neuestes Backup holen, hochladen, einspielen. Dann anmelden und prüfen.

## 5. Automatik wieder einschalten

Die Seite läuft jetzt, aber noch ohne Backup und ohne automatisches Deployment.

- [ ] **Backup:** [BACKUP.md](BACKUP.md), Schritte 3 bis 5: Werte in die `.env` (auch die vier `BACKUP_S3_…`), einmal
      von Hand, dann den **systemd-Timer** einschalten. Schlüsselpaar, Healthchecks.io und Bucket gibt es schon.
- [ ] **Deployment:** DEPLOYMENT.md, "automatisches Deployment einrichten", Schritte 1 bis 4 und 6. Der Server hat
      einen neuen Fingerabdruck, deshalb auch `DEPLOY_KNOWN_HOSTS` neu setzen.
- [ ] **Neustart:** `sudo reboot`. Danach muss alles von selbst wieder laufen: `sudo docker ps`

## 6. Magic Personality (falls noch gebraucht)

Repository `Magic_Personality`, `docs/DEPLOYMENT.md`. Zwei Dinge weichen davon ab: Der Ordner muss `/opt/magic`
heißen und root gehören. Der **Cron-Job** für das Backup gehört root (`sudo crontab -e`):

```
0 3 * * * cd /opt/magic && ./scripts/backup.sh >> backup.log 2>&1
```

## Wurde eingebrochen?

Dann ist alles, was auf dem Server lag, bekannt. Zusätzlich:

- Im Backblaze-Konto den Schlüssel `quest-board-server` löschen und einen neuen erzeugen (#107, Schritt 3).
- Auf GitHub den Registry-Token und den Deploy Key von `Server` löschen.
- Alle Passwörter in den `.env`-Dateien neu erzeugen und in der App das eigene Passwort ändern.
- Ein Backup von **vor** dem Einbruch nehmen. Ausgeblendete Backups sind noch 30 Tage da.

Die alten Backups selbst bleiben unlesbar, der private `age`-Schlüssel war nie dort gespeichert. Ausnahme: Du hast
ihn auf dem Server beim Wiederherstellen eingetippt. Dann auch ein neues Schlüsselpaar erzeugen.
