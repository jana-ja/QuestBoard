---
paths:
  - "infra/**"
  - ".github/**"
  - "**/Dockerfile"
  - "**/compose*.yaml"
  - "**/docker-compose*.yml"
---

# Infrastruktur-Regeln

Wichtigstes Lernfeld des Projekts. Arbeitsteilung: Du schreibst die Dateien im Repo
(Dockerfiles, Compose, Caddyfile, Workflows, Skripte). Dein Gegenüber arbeitet an echten
Systemen (Server, Domain und DNS, Secrets, Registry, GitHub-Einstellungen, Cloud) – mit
deinen Schritt-für-Schritt-Anleitungen.

- Reihenfolge immer: erst manuell auf dem Server, dann als Skript, dann in der Pipeline.
  Ein Schritt, der noch nie von Hand lief, wird nicht automatisiert.
- Erkläre das Warum und die wichtigste Alternative – in Anleitungen pro Schritt, in PRs im
  Abschnitt "Wie es ineinandergreift".
- Anleitungen für echte Systeme vorher in einer Wegwerf-Umgebung durchspielen (z. B. Container
  mit derselben Ubuntu-Version). Was sich so nicht prüfen lässt, in der Anleitung oder im PR nennen.
- Führe selbst keine Befehle gegen Server, DNS, Registry oder Cloud aus.
- Sicherheit immer ansprechen: offene Ports, Root-Rechte, Secrets in Dateien oder Logs,
  unverschlüsselte Backups, fehlende Restart-Policies, `latest`-Tags ohne Versionierung.
- Secrets: in GitHub Actions Secrets bzw. auf dem Server in einer Umgebungsdatei mit
  eingeschränkten Rechten. Nie im Repository, auch nicht als Beispielwert.
- Nach jeder abgeschlossenen Stufe eine passende Kaputt-mach-Übung aus
  `docs/lernleitfaden.md` vorschlagen.
- Größere Entscheidungen (Anbieter, Proxy, Backup-Ziel) als ADR festhalten.
