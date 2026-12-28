# Quest Board – Backup und Wiederherstellung

Jede Nacht um 3:15 Uhr sichert der Server die Datenbank verschlüsselt bei Backblaze B2 (ADR-0005).

```
Server, jede Nacht:  pg_dump ──▶ age (öffentlicher Schlüssel) ──▶ hochladen ──▶ Bucket
                                                                     │
                                                                     └──▶ "geklappt" an Healthchecks.io
Notfall:             Bucket ──▶ herunterladen ──▶ age (privater Schlüssel) ──▶ pg_restore
```

> **Ohne den privaten Schlüssel ist jedes Backup wertlos.** Er liegt nur in deinem Passwortmanager.
> Niemand kann ihn wiederherstellen, auch Backblaze nicht.

| | |
|---|---|
| Höchster Datenverlust (**RPO**) | etwa ein Tag |
| Dauer (**RTO**), nur die Datenbank | etwa 4 Minuten, gemessen |
| Aufbewahrung | 30 Tage, danach weitere 30 Tage ausgeblendet, dann gelöscht |
| Enthalten | Konten mit Passwort-Hash, Quests, Logbuch |
| Nicht enthalten | Sitzungen (nach dem Einspielen melden sich alle neu an), die `.env`, der Code |

## Einmalig einrichten

Schritte mit Schlüsseln im eigenen Terminal ausführen und keine Schlüssel in einen Chat kopieren.

### 1. Schlüsselpaar erzeugen (Mac)

```bash
brew install age
```

```bash
age-keygen -pq=false
```

`age` verschlüsselt Dateien mit einem Schlüsselpaar. Der **öffentliche** Schlüssel (`age1…`) kann nur
verschlüsseln und kommt auf den Server. Der **private** (`AGE-SECRET-KEY-1…`) entschlüsselt und kommt
**nur in den Passwortmanager**. Am besten beide dort speichern und danach das Terminal-Fenster schließen.
Der Befehl zeigt sie nur an und legt keine Datei ab.

`-pq=false` erzeugt einen klassischen Schlüssel mit 62 Zeichen. Ohne die Option macht ein neues `age` einen
fast 2.000 Zeichen langen, der auch künftigen Quantencomputern standhalten soll (`age1pq1…`). Den versteht
das `age` von Ubuntu 24.04 (Version 1.1.1) nicht. Für unsere Backups, die nach 60 Tagen gelöscht werden, reicht
der klassische. Beim Entschlüsseln auf dem Mac warnt `age` deshalb vor Quantencomputern, das ist in Ordnung.

### 2. Alarm einrichten (Browser)

Auf https://healthchecks.io ein Konto anlegen und einen Check hinzufügen: Name `Quest Board Backup`,
Period **1 day**, Grace Time **3 hours**. Die angezeigte Ping-URL brauchst du gleich.

Das ist ein **Dead Man's Switch**: Er meldet sich, wenn etwas *ausbleibt*. Deshalb fällt auch ein Server auf,
der gar nicht mehr läuft.

### 3. Werte auf den Server bringen

```bash
sudo apt update && sudo apt install -y age
```

```bash
sudo nano /opt/quest-board/infra/.env
```

Unter den vier `BACKUP_S3_…`-Zeilen ergänzen:

```
BACKUP_AGE_RECIPIENT=<öffentlicher Schlüssel, age1…>
BACKUP_PING_URL=<Ping-URL>
```

### 4. Einmal von Hand (Server)

```bash
sudo /opt/quest-board/infra/scripts/backup.sh
```

Erwartet: `Uploaded quest-board-….dump.age`, die Datei bei Backblaze unter "Browse Files" und ein grüner
Check bei Healthchecks.io. Erst wenn das klappt, weiter mit dem Zeitgeber.

### 5. Zeitgeber einschalten (Server)

```bash
sudo systemctl link /opt/quest-board/infra/systemd/quest-board-backup.service
```

```bash
sudo systemctl enable --now /opt/quest-board/infra/systemd/quest-board-backup.timer
```

Ein **systemd-Timer** startet Programme nach Plan, wie Cron. Er holt einen verpassten Lauf nach einem
Neustart nach, und die Ausgabe steht im Log des Systems. Einmal über systemd starten und nachsehen:

```bash
sudo systemctl start quest-board-backup.service && sudo journalctl -u quest-board-backup -n 20 --no-pager
```

```bash
systemctl list-timers quest-board-backup.timer
```

Erwartet: `Uploaded …` und unter `NEXT` die kommende Nacht.

### 6. Aufbewahrung einstellen (Mac)

Der Server darf nichts löschen, also räumt der Bucket selbst auf (**Lifecycle-Regel**). Mit dem
Hauptschlüssel anmelden, `<bucket>` ersetzen, wieder abmelden:

```bash
uvx b2@5.0.4 account authorize
```

```bash
uvx b2@5.0.4 bucket update --lifecycle-rule '{"fileNamePrefix": "", "daysFromUploadingToHiding": 30, "daysFromHidingToDeleting": 30}' <bucket>
```

```bash
uvx b2@5.0.4 account clear
```

Nach 30 Tagen wird ein Backup ausgeblendet, 30 Tage später endgültig gelöscht. Die zweite Frist ist
Absicht: Wer den Server übernimmt, kann Backups ausblenden, und dann bleiben 30 Tage, um sie zu retten.

## Wiederherstellen

Geht auf dem Server und lokal gleich.

**1. Backup holen:** Backblaze → Browse Files → Bucket → neueste Datei → Download.

**2. Nur für den Server: Datei hochladen** (vom Mac)

```bash
scp ~/Downloads/quest-board-<zeit>.dump.age <benutzer>@217.154.117.3:
```

**3. Einspielen.** Lokal im Hauptordner des Repositories:

```bash
infra/scripts/restore.sh ~/Downloads/quest-board-<zeit>.dump.age
```

Auf dem Server:

```bash
sudo /opt/quest-board/infra/scripts/restore.sh ~/quest-board-<zeit>.dump.age
```

Das Skript

1. fragt nach dem privaten Schlüssel. Die Eingabe bleibt unsichtbar, und er wird nicht gespeichert.
2. spielt das Backup in eine **neue** Datenbank ein. Die App läuft dabei weiter.
3. zeigt, wie viele Quests im Backup und in der aktuellen Datenbank sind.
4. tauscht beide erst, wenn du `restore` eintippst. Die App ist dabei kurz nicht erreichbar.

Die bisherige Datenbank bleibt unter anderem Namen liegen. Am Ende steht der Befehl, mit dem du sie löschst,
sobald alles stimmt. Bricht etwas vorher ab, bleibt die aktuelle Datenbank unverändert.

**Der Server ist ganz weg?** Dann hilft [DISASTER-RECOVERY.md](DISASTER-RECOVERY.md).

**Geübt am 28.12.2026** (#109, auf dem Mac, mit dem echten Backup aus dem Bucket): ohne Probleme, nach 3:29 Minuten
waren die Quests wieder da. Das Backup war 1:40 Stunden alt.

## Wenn etwas nicht geht

| Symptom | Ursache |
|---|---|
| Mail von Healthchecks.io | `sudo journalctl -u quest-board-backup -n 50 --no-pager` |
| `… is missing in infra/.env` | Der genannte Wert fehlt |
| `couldn't start plugin … "age-plugin-pq"` | Der öffentliche Schlüssel beginnt mit `age1pq1`. Neues Paar mit `age-keygen -pq=false` erzeugen |
| `StatusCode: 403` beim Hochladen | Schlüssel gilt nicht für diesen Bucket oder wurde gelöscht |
| `service "db" is not running` | Die Datenbank läuft nicht: `sudo docker compose ps`. Nach zehn Minuten folgt der nächste Versuch, insgesamt drei |
| `cannot decrypt` | Falscher Schlüssel oder unvollständig heruntergeladen |
| `being accessed by other users` | Ein anderes Programm ist mit der Datenbank verbunden, lokal z. B. `uvicorn`. Beenden und wiederholen |
| Geänderter Zeitplan wirkt nicht | `sudo systemctl daemon-reload && sudo systemctl restart quest-board-backup.timer` |
