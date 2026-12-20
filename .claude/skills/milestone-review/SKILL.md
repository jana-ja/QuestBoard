---
name: milestone-review
description: Rückblick am Ende eines Meilensteins – Ergebnis gegen das Meilensteinziel prüfen und ausprobieren, zurückschauen (inklusive Steuern und Verstehen), Maßnahmen festlegen und den nächsten Meilenstein anlegen.
disable-model-invocation: true
allowed-tools: Bash(gh issue list *) Bash(gh pr list *) Bash(gh api *milestones*)
---

# Meilenstein-Rückblick

Lies zuerst den Meilenstein in `docs/quest-board-prd.md` (Abschnitt Meilensteine) und den
passenden Abschnitt im Lernpfad (`docs/lernleitfaden.md`, Abschnitt 4).

## Stand

Meilensteine:
!`gh api 'repos/{owner}/{repo}/milestones?state=all' --jq '.[] | "\(.number) \(.title) \(.state) offen=\(.open_issues) erledigt=\(.closed_issues)"'`

Offene Issues:
!`gh issue list --state open --limit 50 --json number,title,labels,milestone`

Zuletzt geschlossene Issues:
!`gh issue list --state closed --limit 30 --json number,title,milestone,closedAt`

Gemergte PRs:
!`gh pr list --state merged --limit 20 --json number,title,mergedAt`

## Teil 1: Ergebnis

1. Meilensteinziel aus dem PRD nennen und ehrlich bewerten: erreicht / teilweise / nicht erreicht.
2. Was ist fertig im Sinne der Definition of Done (`docs/arbeitsweise.md`)? "Fast fertig" zählt nicht.
3. **Ausprobieren:** Schlage konkret vor, was der Junior selbst ausprobiert (Seite aufrufen,
   App auf dem Handy öffnen, Deployment auslösen, Logs ansehen).
4. **[PO]**-Fragen: Passt das Ergebnis? Ändert sich etwas an den Prioritäten?

## Teil 2: Rückblick

Stelle diese Fragen und warte auf Antworten, bevor du deine eigene Sicht ergänzt:
- Was lief gut, was hat gehakt?
- **Steuern:** Wo hat eine kurze Anweisung gereicht, wo musstest du nachbessern oder nachfragen?
- **Verstehen:** Welche Zusammenhänge oder Begriffe aus diesem Meilenstein sind noch unklar?
- Wie war die Zusammenarbeit (zu viel oder zu wenig Erklärung, PR-Texte verständlich)?

Ergänze danach deine Sicht als Senior: ein Lob, eine Beobachtung (gern zum Steuern), eine Empfehlung.
Unklare Begriffe erklärst du kurz und ergänzt sie im Glossar.

## Teil 3: Maßnahmen und nächster Meilenstein

- Höchstens zwei konkrete Verbesserungen.
- Vorschläge für `docs/lessons-learned.md`.
- Vorschläge für `CLAUDE.md`, Rules, Output Style oder Skills, falls du wiederholt etwas falsch
  gemacht hast oder etwas wiederholt erklärt werden musste. Erst zeigen, dann nach Freigabe ändern.
- Steht eine Kaputt-mach-Übung aus dem Lernleitfaden an? Dann als `learning`-Ticket vorschlagen.
- **Nächster Meilenstein:** Tickets vorschlagen – kurze für dich (`senior`), ausführliche für
  den Junior (`junior`, Arbeit an echten Systemen, Übungen). Als Tabelle zeigen, nach Freigabe
  mit `gh issue create` anlegen und dem GitHub-Meilenstein zuordnen (anlegen, falls er fehlt).
- Den abgeschlossenen GitHub-Meilenstein schließen; Offenes vorher bewusst verschieben.
