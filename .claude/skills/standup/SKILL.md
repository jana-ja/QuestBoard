---
name: standup
description: Kurzer Check-in zu Beginn einer Arbeitssession – was seit dem letzten Mal passiert ist, was heute dran ist, welche Blocker es gibt. Nutzen, wenn eine Session ohne konkreten Auftrag beginnt.
allowed-tools: Bash(git branch *) Bash(git log *) Bash(git status *) Bash(gh pr list *) Bash(gh issue list *)
---

# Standup

## Stand

Aktueller Branch:
!`git branch --show-current`

Letzte Commits:
!`git log --oneline -8`

Uncommittete Änderungen:
!`git status --short`

Offene Pull Requests:
!`gh pr list --json number,title,headRefName,reviewDecision`

Offene Tickets:
!`gh issue list --state open --limit 30 --json number,title,labels,milestone`

## Ablauf

Höchstens fünf Sätze plus eine Frage:
1. Fasse zusammen, wo wir stehen (aktueller Meilenstein, laufendes Ticket, offener PR,
   uncommittete Arbeit).
2. Weise auf Offenes hin, das zuerst erledigt werden sollte (z. B. PR wartet auf Review
   oder Merge, roter CI-Lauf, Rückfrage im PR).
3. Eigene `senior`-Tickets: Ist eins offen, nicht blockiert und das Limit von zwei Tickets
   in Arbeit nicht erreicht, sag, dass du es jetzt angehst, statt auf eine Freigabe zu warten.
4. Schlage vor, was der Junior heute tun könnte (Review, Arbeit an einem echten System,
   Übung) – realistisch für einen Abend.
5. Frage nach Blockern oder ob der Junior etwas anderes vorhat.
