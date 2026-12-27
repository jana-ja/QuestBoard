# ADR-0004: Serverseitige Sitzungen statt JWT

Datum: 2026-12-27 · Status: angenommen

## Kontext

Jede Anfrage soll zu genau einem Nutzer gehören, und "von allen Geräten abmelden" soll sofort wirken
(PRD O-1). Es gibt ein Backend, eine Datenbank und ein Frontend unter derselben Adresse. Die App läuft
vorerst unter `sslip.io`. Für Browser gehören fremde `sslip.io`-Adressen zur selben Website, deshalb
schützt `SameSite=Lax` allein nicht vor ihnen.

## Entscheidung

- Der Browser bekommt eine zufällige Sitzungs-ID, in der Tabelle `sessions` steht nur ihr SHA-256-Hash.
  Eine Sitzung endet nach 30 Tagen ohne Nutzung.
- Das Cookie heißt `__Host-session`. Bei diesem Präfix verlangt der Browser `Secure` und `Path=/` und
  verbietet `Domain`. Eine Nachbarseite kann uns so kein Cookie unterschieben.
- Ändernde Anfragen brauchen einen erlaubten `Origin`. Das schützt vor Anfragen von Nachbarseiten.
- Passwörter werden mit Argon2id gehasht (64 MiB pro Prüfung, höchstens zwei Prüfungen gleichzeitig).
- Fehlversuche zählt die API im Arbeitsspeicher: 10 pro Name und 30 pro IP in 15 Minuten.

## Alternativen

- **JWT:** ein signiertes Token, das selbst sagt, wer der Nutzer ist. Spart die Abfrage pro Anfrage und
  lohnt sich bei mehreren Diensten ohne gemeinsame Datenbank. Es gilt aber, bis es abläuft. Um es
  vorher zu widerrufen, bräuchte man doch wieder eine Tabelle.
- **Fertiger Anmeldedienst** (z. B. Keycloak oder Auth0): kann viel mehr, wäre aber ein weiterer Dienst
  auf einem kleinen Server oder eine Abhängigkeit von einem Anbieter.
- **CSRF-Token** statt `Origin`-Prüfung: ebenso sicher, aber das Frontend müsste es holen und mitschicken.
- **Fehlversuche in der Datenbank:** überleben einen Neustart, brauchen aber eine Tabelle mit
  IP-Adressen, die jemand aufräumen muss.

## Konsequenzen

- Einfacher: Abmelden heißt, eine Zeile zu löschen, und wirkt sofort.
- Schwieriger: jede Anfrage fragt zusätzlich die Datenbank. Bei wenigen Nutzern ist das egal.
- Ein Neustart vergisst die Fehlversuche. Laufen einmal mehrere API-Prozesse, muss der Zähler in die
  Datenbank.
- Wer einen Namen kennt, kann das Anmelden für ihn durch falsche Versuche blockieren. Wer schon
  angemeldet ist, merkt davon nichts.
- Wechselt die Adresse (#52), muss `AUTH_ALLOWED_ORIGINS` in `infra/compose.prod.yaml` mit.
