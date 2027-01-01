---
name: ticket
description: Ein Ticket (GitHub Issue) nach der Team-Vorlage schreiben – Story, Task, Spike, Bug oder Lernübung – kurz für Claude, ausführlich für den Junior.
argument-hint: "[Thema des Tickets]"
---

# Ticket schreiben

Thema: $ARGUMENTS

Lies die relevanten Abschnitte in `docs/quest-board-prd.md` und `docs/quest-board-konzept.md`.
Wähle den Typ: **story** (Nutzerwert), **task** (technisch), **spike** (zeitbegrenzt
recherchieren, Ergebnis ist eine Entscheidung oder ein ADR), **bug**, **learning**
(reine Übung, z. B. Kaputt-mach-Übung oder Entscheidungsübung).

Wähle den Besitzer:
- **senior** (Claude setzt um): kurzes Ticket – Ziel, Kontext, Akzeptanzkriterien,
  bei Bedarf technische Vorgaben. Lernziel und Einstieg entfallen.
- **junior** (Arbeit an echten Systemen, Übungen): ausführliches Ticket nach der Vorlage,
  mit Anleitung oder Einstieg und Lernziel.

## Vorlage

```markdown
## Ziel
Ein bis zwei Sätze: Was soll danach möglich sein und warum?
(Story: "Als Nutzer möchte ich …, damit …")

## Kontext
- Anforderungen: PRD Q-1, B-3 …
- Fachlogik: Konzept Abschnitt …
- Abhängigkeiten: #12

## Akzeptanzkriterien
- [ ] prüfbares Kriterium
- [ ] Tests für …
- [ ] Doku/ADR aktualisiert (falls nötig)

## Technische Vorgaben
- Gesetzt: … (z. B. Ort im Code, Bibliothek, Muster)
- Frei wählbar: …

## Lernziel (nur junior)
Was soll der Junior danach verstanden haben?

## Anleitung oder Einstieg (nur junior)
Bei Arbeit an echten Systemen: Schritte mit kurzer Erklärung, was jeder bewirkt.
Bei Übungen: zwei bis drei Hinweise, wo man anfängt.
Jeder Hinweis, der ein konkretes Verhalten eines Tools behauptet, wird vorher selbst
überprüft (Doku lesen oder ausprobieren).

Bereich: backend | frontend | infra | docs · Besitzer: junior | senior
```

## Regeln
- Ein Ticket entspricht einem PR. Was sich nicht sinnvoll in einem PR reviewen lässt, wird geteilt.
- Akzeptanzkriterien müssen prüfbar sein ("Endpunkt liefert 409, wenn …", nicht "funktioniert gut").
- Testet der Junior etwas am echten Gerät oder System, kommen offene Fragen aus der Doku als
  Akzeptanzkriterien ins Ticket.
- Jeder Wert, den der Junior kopiert oder einsetzt, hat einen Namen. Dabei steht, woher er kommt,
  wie er aussieht und wohin er gehört. Nicht "kopiere den Wert".
- Bei Produktunklarheiten: **[PO]**-Frage stellen, bevor das Ticket angelegt wird.
- `junior`-Tickets erst zur Freigabe zeigen. Eigene `senior`-Tickets innerhalb eines
  abgestimmten Meilensteins darfst du direkt anlegen.
- Anlegen mit
  `gh issue create --title "<typ>: <titel>" --label "<typ>,<bereich>,<besitzer>" --milestone "<Meilenstein>" --body-file -`.
