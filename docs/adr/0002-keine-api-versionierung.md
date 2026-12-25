# ADR-0002: Keine Versionierung der API

Datum: 2026-12-25 · Status: angenommen

## Kontext

Eine Version in der Adresse (`/api/v1/...`) schützt fremde Clients: Sie nutzen die alte
Version weiter, während es schon eine neue gibt. Unsere API hat nur einen Client, das eigene
Frontend. Beide liegen in einem Repository (ADR-0001) und werden zusammen deployt, die Typen
im Frontend sind aus der API generiert, und die CI prüft, dass sie zusammenpassen.

## Entscheidung

Die Endpunkte liegen unter `/api/...` ohne Version. API und Frontend ändern sich im selben PR.

## Alternativen

- **`/api/v1` von Anfang an:** Kostet wenig, nützt aber erst mit einer `v2`. Bis dahin sieht
  es nach einer Zusage aus, die niemand braucht. Nachrüsten geht später ohne Bruch: `/api/v1`
  kommt dazu, `/api` bleibt für das eigene Frontend.
- **Version im Header:** Gleicher Nutzen, aber schwerer zu sehen und zu testen.

## Konsequenzen

- Einfacher: eine Adresse pro Endpunkt, kein doppelter Code für alte Versionen.
- Schwieriger: Ein noch offener Tab, und ab M2 die installierte App, kann nach einem
  Deployment kurz das alte Frontend mit der neuen API verbinden. Neu laden behebt das. Wie
  sich die App selbst aktualisiert, klären wir mit dem Service Worker in M2.
- Neu prüfen, wenn es einen Client gibt, den wir nicht zusammen mit der API ausliefern: eine
  App aus dem Store, Zugriff für Dritte oder Offline-Nutzung, bei der alte Aktionen erst
  später ankommen.
