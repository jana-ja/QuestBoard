# Quest Board – Lernleitfaden

Stand: 20.12.2026 (bis dahin: Backend selbst implementieren als Hauptlernziel)

Dieses Dokument beschreibt, **was** und **wie** im Projekt gelernt wird. Die Zusammenarbeit im Team-Prozess steht in `docs/arbeitsweise.md`, die technische Umsetzung in `CLAUDE.md`, `.claude/output-styles/senior-mentor.md` und `.claude/rules/`.

---

## 1. Ausgangslage und Ziel

- **Hintergrund:** App-Entwicklung, gute Kenntnisse in Kotlin, etwas Python-Erfahrung. Neue Rolle mit Schwerpunkt auf KI-gestützter Entwicklung (Claude Code).
- **Lernziele:**
  1. **Zusammenspiel verstehen:** wie Browser, Reverse Proxy, API, Datenbank, Build und Deployment ineinandergreifen und was bei einer Anfrage passiert.
  2. **Fachsprache:** die Begriffe, um mit Kollegen über Umsetzungen zu sprechen und Architekturentscheidungen zu diskutieren und zu treffen (`docs/glossar.md`).
  3. **KI-Agenten steuern:** sinnvoll und effizient – mit Kontext, gutem Schnitt, Prüfungen, Grenzen und Kontrollpunkten.
  4. **DevOps:** die komplette Betriebskette (Container, Server, Domain, HTTPS, CI/CD, Secrets, Backups), mit Fokus auf das, was KI-gestützte Entwicklung absichert.
- **Bewusst kein Lernziel mehr:** Backend- oder Frontend-Code selbst schreiben. Das macht Claude Code.
- **Zeitmodell:** Zügig bis M4 (Balance, Belohnungen, Fraktionen), dann im Alltag testen. Der Umfang ist v1 laut PRD.

---

## 2. Lernprinzipien

### Erst manuell, dann automatisieren
Jeder Betriebsschritt wird zuerst von Hand ausgeführt, dann in ein Skript gegossen, erst dann in eine Pipeline übernommen. So ist klar, was die Automatisierung eigentlich tut – und man kann sie reparieren, wenn sie bricht. Den manuellen Schritt macht der Mensch selbst; Skript und Pipeline schreibt Claude, der Mensch versteht und prüft sie.

### Immer nur ein neues Thema gleichzeitig
Wenn etwas nicht funktioniert, soll klar sein, wo man suchen muss. Deshalb gibt es den frühen Durchstich (M0.5): Die DevOps-Grundlagen werden mit einer leeren App gelernt, bevor Anmeldung, Datenbankmigrationen und Fachlogik dazukommen.

### Die App bleibt nach jeder Stufe funktionsfähig
Jede Stufe endet mit einem lauffähigen Zustand. Keine Baustellen, die über Wochen offen bleiben.

### Absichtlich kaputt machen
Nach jeder Stufe wird gezielt etwas zerstört und wieder repariert. Was man einmal geübt hat, versetzt einen im Ernstfall nicht in Panik. Konkrete Übungen stehen in Abschnitt 4.

### Verstehen statt nachbauen
Jeder PR von Claude erklärt, wie die neuen Teile ineinandergreifen. Neue Fachbegriffe landen im Glossar. Wer einen PR reviewt, sollte danach in zwei Sätzen erklären können, was er tut – wenn nicht, ist eine Rückfrage im PR genau richtig.

### Entscheidungen kurz festhalten
Jede wichtige Entscheidung bekommt ein kurzes Entscheidungsprotokoll (Architecture Decision Record) in `docs/adr/`: Was wurde entschieden, warum, welche Alternativen gab es. Claude bereitet Entscheidungen mit Optionen vor und schreibt das ADR; bei Entscheidungsübungen entscheidet der Mensch und begründet in zwei, drei Sätzen.

Vorlage:

```markdown
# ADR-0001: Titel

Datum: JJJJ-MM-TT · Status: angenommen

## Kontext
Welches Problem, welche Rahmenbedingungen?

## Entscheidung
Was wird gemacht?

## Alternativen
Was wurde verworfen und warum?

## Konsequenzen
Was wird dadurch einfacher, was schwieriger?
```

Kandidaten: Sitzungen statt JWT, Tageswechsel "faul" statt als Job, VPS vor Cloud, Caddy als Reverse Proxy.

### Eigene Notizen zu Stolpersteinen
Wenn etwas mehr als eine halbe Stunde gekostet hat: Ursache und Lösung in zwei, drei Sätzen in `docs/lessons-learned.md`. Das ist später Gold wert.

---

## 3. Arbeitsweise mit Claude

Claude Code arbeitet als **Senior Developer und Tech Lead** und schreibt den Code; der Mensch ist **Product Owner und Junior** und steuert, reviewt, entscheidet mit und macht die DevOps-Arbeit an echten Systemen. Der Prozess steht in `docs/arbeitsweise.md`.

### Code: Claude liefert, du verstehst
- Jeder PR hat den Abschnitt "Wie es ineinandergreift": was zur Laufzeit passiert, welche Teile zusammenspielen, wo es in der Architektur sitzt.
- Neue Fachbegriffe stehen im selben PR im Glossar.
- Ab und zu stellt Claude eine Verständnisfrage ("Was passiert, wenn …?") – freiwillig, als Selbstcheck.

### Steuern: die fünf Hebel
Effizient steuern heißt, diese Hebel bewusst einzusetzen:

| Hebel | Was es bedeutet | Hier im Projekt |
|---|---|---|
| **Kontext** | Was der Agent dauerhaft weiß, damit man es nicht jedes Mal sagen muss | `CLAUDE.md`, Rules, Output Style, `docs/` |
| **Schnitt** | Wie groß ein Auftrag ist: zu groß, und das Ergebnis ist schwer zu prüfen; zu klein, und man kleinst | ein PR pro Baustein |
| **Prüfung** | Woran der Agent selbst merkt, dass etwas falsch ist | Tests, Typen, Linting, CI, Pflicht-Checks |
| **Grenzen** | Was der Agent nicht darf | Branch Protection, Rechte in `.claude/settings.json`, Auto-Mode-Regeln |
| **Kontrollpunkte** | Wo der Mensch bewusst hinschaut und entscheidet | PR-Review, Meilenstein-Rückblick |

Geübt wird das so:
- **Steuerungs-Hinweise:** Hätte sich eine Anfrage effizienter steuern lassen, sagt Claude es in ein, zwei Sätzen – sparsam, nur bei echtem Gewinn.
- **Meilenstein-Rückblick:** Wo hat eine kurze Anweisung gereicht, wo musste nachgebessert werden?
- **Nach M4:** Feedback und Features als Tickets an Claude formulieren – Steuern über Spezifikationen.

### DevOps: du machst, Claude erklärt
- Erst manuell (du am echten System), dann Skript, dann Pipeline (Claude schreibt, du verstehst und prüfst).
- Claude schreibt Schritt-für-Schritt-Anleitungen mit Erklärung pro Schritt und führt selbst keine Befehle gegen Server oder Cloud aus.
- Sicherheitsrisiken werden immer angesprochen, auch ungefragt.
- Nach jeder Stufe gibt es eine Kaputt-mach-Übung als `learning`-Ticket.

### Entscheiden
Bei folgenreichen Architekturfragen legt Claude Optionen mit Trade-offs und Empfehlung vor. Bei Entscheidungsübungen entscheidest du und begründest kurz – genau die Art Diskussion, die im Team mit Kollegen ansteht.

---

## 4. Lernpfad

Pro Meilenstein: was du **verstehen** solltest, was du **selbst machst**, was du **kaputt machst** und worauf du beim **Steuern** achtest.

### M0 – Fundament (erledigt)
Projektstruktur mit uv, Ruff und Pyright; Docker Compose mit PostgreSQL; CI mit GitHub Actions, Pfadfiltern und Pflicht-Checks; Branch Protection. Kaputt-mach-Übungen zu CI und Volumes sind erledigt.

### M0.5 – Durchstich (erledigt)
Reihenfolge:
1. API und Frontend als Container hinter Caddy, lokal unter einer Adresse; Frontend nutzt generierte API-Typen. *(Claude)*
2. VPS von Hand einrichten: SSH-Schlüssel, eigener Nutzer, kein Root-Login, Firewall, automatische Sicherheitsupdates, Docker. *(du, mit Anleitung)*
3. Domain kaufen, DNS-Eintrag auf den Server setzen. *(zurückgestellt, bis dahin `sslip.io`)*
4. Manuell deployen, HTTPS über Caddy. *(du, mit Anleitung)*
5. Deploy-Skript. *(Claude schreibt, du führst aus)*
6. CI: Linting, Typen, Tests. *(erledigt)*
7. CD: Images bauen, in die GitHub Container Registry schieben, per SSH deployen. *(Claude schreibt den Workflow, du richtest Secrets und Rechte ein)*

**Verstehen:** der Weg einer Anfrage (Browser → DNS → TLS → Caddy → API), Image vs. Container, Build-Zeit vs. Laufzeit, Reverse Proxy, Container-Registry, Secrets in GitHub, OpenAPI als Vertrag zwischen Backend und Frontend.
**Selbst machen:** Linux-Grundlagen, SSH, Firewall, DNS, Zertifikate (über Caddy), Secrets.
**Kaputt machen:**
- Server neu starten: Kommt alles von selbst wieder hoch? (Restart-Policies.)
- API-Container stoppen: Was sieht man im Browser, was im Uptime-Check?
- Eine absichtlich fehlerhafte Version deployen und zurückrollen.
- Ein Secret absichtlich falsch setzen und die Fehlermeldung finden.
**Steuern:** Beobachten, wie CI und Pflicht-Checks die PRs eines Agenten absichern – und wo noch eine Prüfung fehlt.

### M1 – Kern-Backend (erledigt)
**Verstehen:** Schichten (Router → Service → Datenzugriff), ORM, Migrationen, Transaktionen und Sperren (Abschnitt 5.2), Discriminated Unions, warum Fachlogik "jetzt" als Parameter bekommt, Testarten und Testcontainers.
**Selbst machen:** Tests lokal laufen lassen und lesen; im Review prüfen, ob jede Regel aus dem Konzept einen Test hat.
**Kaputt machen:**
- Den Tageswechsel zweimal parallel auslösen und prüfen, dass die Sperre greift. Dann die Sperre entfernen und beobachten, was ohne sie passiert.
- Eine Migration schreiben lassen, die fehlschlägt, und prüfen, was mit der Datenbank passiert (Transaktionen bei Migrationen).
- Tageswechsel über zwei Wochen Abwesenheit simulieren.
**Steuern:** Tests als Spezifikation – das Konzept ist der Maßstab, die Tests zeigen, ob der Agent es getroffen hat.

### M2 – Frontend (erledigt)
**Verstehen:** Single Page Application, generierte Typen, Server-State und Caching (TanStack Query), Übersetzungsschlüssel, Service Worker und PWA-Installation.
**Selbst machen:** Die App auf dem eigenen Handy installieren.
**Steuern:** Gestaltung und Texte sind Produktentscheidungen – mit Beispielen und Screenshots statt abstrakter Beschreibungen steuern.

### M3 – Benutzbar (erledigt)
**Verstehen:** Sitzungen und Cookies (Abschnitt 5.1), Passwort-Hashing, Backups mit `pg_dump`, Verschlüsselung, externer Speicher, Uptime-Check.
**Selbst machen:** Ein Backup von Hand erstellen und einspielen, Backup-Ziel und Uptime-Check einrichten, Secrets setzen, Wiederherstellung durchführen.
**Kaputt machen:**
- **Pflicht:** Die Datenbank auf einer Testinstanz (oder lokal) komplett löschen und aus dem echten Backup wiederherstellen. Zeit messen und Schritte in einem Wiederherstellungs-Dokument festhalten.
- Das Sitzungs-Cookie im Browser manipulieren oder löschen und das Verhalten beobachten.
- Mit falschem Passwort mehrfach anmelden und die Begrenzung der Versuche prüfen.

### M4 – Balance, Belohnungen und Fraktionen
**Verstehen:** Snapshots und abgeleitete Werte (warum Level und Balance berechnet statt gespeichert werden), Datenmodell erweitern, Migrationen mit echten Daten.
**Selbst machen:** Fraktionen als Product Owner konzipieren (#144).
**Kaputt machen:** Einen Fehler in den Logs der API finden und ein Secret austauschen (#150).
**Steuern:** Zu einem Wunsch den Grund mitgeben. Aus "damit ich das nicht später alles nachziehen muss" ergab sich, die Zuordnung der Fraktionen vorzuziehen.

### DevOps Phase 2 – ohne Zeitdruck
Mögliche Reihenfolge, jeweils mit eigenem Kaputt-mach-Teil:
1. **Infrastructure as Code** (Terraform oder OpenTofu): den bestehenden Server samt Firewall und DNS als Code beschreiben. Übung: Server per Code abreißen und neu aufbauen, dann Daten aus dem Backup zurückspielen.
2. **Monitoring:** Metriken (z. B. Prometheus und Grafana, oder ein schlanker Dienst), Alarme, zentrales Logging. Übung: Einen Alarm absichtlich auslösen.
3. **Staging-Umgebung** mit eigener Datenbank und automatischem Deployment vor Produktion.
4. **Cloud:** Infrastruktur bei einem großen Anbieter per Code nachbauen, mit Budget-Alarmen; nur zeitweise laufen lassen. Später eventuell Umzug ohne Ausfall (DNS, Datenbank).
5. **Optional:** Container-Orchestrierung (z. B. Kubernetes) als reines Lernexperiment.

---

## 5. Wissensbausteine

### 5.1 Wie Cookies und Sitzungen funktionieren

**Ein Cookie** ist ein kleiner Wert, den der Server dem Browser mit einer Antwort schickt und den der Browser danach **automatisch** bei jeder passenden Anfrage wieder mitsendet.

```
Antwort des Servers nach erfolgreichem Login:
  Set-Cookie: __Host-session=Xf3k…9a; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=2592000

Jede folgende Anfrage des Browsers an dieselbe Domain:
  Cookie: __Host-session=Xf3k…9a
```

**Der Ablauf bei serverseitigen Sitzungen:**
1. Login: Der Server prüft das Passwort gegen den Argon2-Hash.
2. Der Server erzeugt eine lange Zufalls-ID (z. B. mit `secrets.token_urlsafe(32)`) und speichert in der Tabelle `sessions` eine Zeile: Hash der ID, `user_id`, Ablaufzeit.
3. Der Server schickt die ID als Cookie zurück.
4. Bei jeder Anfrage liest das Backend das Cookie, sucht die Sitzung, prüft die Ablaufzeit und weiß damit, welcher Nutzer anfragt.
5. Abmelden = Zeile löschen. "Von allen Geräten abmelden" = alle Zeilen des Nutzers löschen.

Das Cookie selbst enthält also **keine Informationen**, nur einen zufälligen Schlüssel. Die Wahrheit liegt in der Datenbank. In der Datenbank wird nur ein Hash der ID gespeichert, damit ein Datenbank-Leak keine gültigen Sitzungen preisgibt.

**Die Attribute:**

| Attribut | Bedeutung | Schützt vor |
|---|---|---|
| `HttpOnly` | JavaScript kann das Cookie nicht lesen | Diebstahl der Sitzung über eingeschleustes Script (XSS) |
| `Secure` | Wird nur über HTTPS gesendet | Mitlesen im Netzwerk |
| `SameSite=Lax` | Wird bei Anfragen, die von fremden Seiten ausgelöst werden, nur bei einfacher Navigation mitgesendet, nicht bei z. B. Formular-POSTs | Cross-Site Request Forgery (CSRF) |
| `Path=/` | Gilt für die ganze Domain | – |
| `Max-Age` / `Expires` | Lebensdauer; ohne Angabe endet das Cookie mit dem Browser | – |
| `Domain` | Weglassen = nur exakt diese Domain | Versehentliches Teilen mit Subdomains |
| Präfix `__Host-` im Namen | Browser nimmt das Cookie nur mit `Secure`, `Path=/` und ohne `Domain` an | Untergeschobene Cookies von verwandten Adressen |

`SameSite` hält "verwandte" Adressen nicht auf. Unter `sslip.io` ist das jede fremde Seite dort (Public Suffix List, siehe Glossar). Darum prüft das Backend bei ändernden Anfragen zusätzlich den `Origin`.

**Warum eine Domain für Frontend und API so viel vereinfacht:** Der Browser sendet Cookies nur an die Domain, die sie gesetzt hat. Liegt die API auf einer anderen (Sub-)Domain, braucht man CORS mit `credentials`, passende `SameSite`-Einstellungen und muss jede Frontend-Anfrage explizit mit Cookies konfigurieren. Unter einer Domain funktioniert es einfach.

**Sitzung vs. JWT:** Ein JWT ist ein signiertes Token, das die Nutzerdaten selbst enthält. Der Server muss nichts nachschlagen – kann es aber auch nicht vor Ablauf widerrufen. Für eine App mit einem Backend und einer Datenbank sind Sitzungen einfacher und sicherer.

**Zum Selbstausprobieren:** In den Entwicklertools des Browsers unter "Anwendung/Speicher → Cookies" das Sitzungs-Cookie ansehen, `document.cookie` in der Konsole ausführen (es taucht wegen `HttpOnly` nicht auf), das Cookie löschen und die Seite neu laden.

### 5.2 Sperren in PostgreSQL für den Tageswechsel

**Das Problem:** Handy und Laptop schicken fast gleichzeitig die erste Anfrage des Tages. Beide sehen `last_rollover_day = gestern` und starten den Tageswechsel. Ergebnis: doppelte Instanzen, doppelte Pool-Ziehung.

Das ist eine klassische **Race Condition**: Zwischen "prüfen" und "handeln" kann ein anderer dazwischenkommen.

**Lösung 1: Zeilensperre mit `SELECT … FOR UPDATE`**

```sql
BEGIN;
SELECT last_rollover_day FROM users WHERE id = :user_id FOR UPDATE;
-- Die Zeile ist jetzt für andere FOR-UPDATE-Abfragen gesperrt.
-- Eine zweite Transaktion wartet an genau dieser Stelle.
-- Hier erneut prüfen: Ist last_rollover_day noch < heute?
--   ja   → Tageswechsel ausführen, last_rollover_day = heute setzen
--   nein → nichts tun (die andere Transaktion war schneller)
COMMIT;  -- gibt die Sperre frei
```

**Lösung 2: Advisory Lock**

Ein Advisory Lock ist eine Sperre auf eine frei gewählte Zahl, nicht auf eine Tabellenzeile. Die Anwendung entscheidet, was die Zahl bedeutet.

```sql
BEGIN;
SELECT pg_advisory_xact_lock(hashtextextended('rollover:' || :user_id, 0));
-- erneut prüfen, ggf. Tageswechsel ausführen
COMMIT;  -- "xact" = die Sperre endet automatisch mit der Transaktion
```

**In SQLAlchemy (Skizze):**

```python
async def ensure_rollover(session: AsyncSession, user: User, now: datetime) -> None:
    today = logical_day(user, now)              # aus Zeitzone und Tagesbeginn
    if user.last_rollover_day >= today:         # schneller Weg ohne Sperre
        return
    user_id = user.id
    async with session.begin():                 # Skizze: Transaktionsgrenze je nach App-Aufbau
        row = await session.execute(
            select(User.last_rollover_day)
            .where(User.id == user_id)
            .with_for_update()                  # erzeugt SELECT … FOR UPDATE
        )
        if row.scalar_one() >= today:           # erneut prüfen nach der Sperre
            return
        await rollover(session, user_id, now)   # idempotent und nachholfähig
        await session.execute(
            update(User).where(User.id == user_id).values(last_rollover_day=today)
        )
```

Das Muster heißt **"prüfen – sperren – erneut prüfen"** (Double-Checked Locking): Die erste Prüfung ohne Sperre macht den Normalfall schnell, die zweite nach der Sperre macht ihn korrekt.

**Wann welche Variante?**
- `FOR UPDATE` ist naheliegend, wenn es ohnehin eine passende Zeile gibt (hier die Nutzerzeile) – leicht verständlich, gut für den Einstieg.
- Advisory Locks eignen sich, wenn es keine natürliche Zeile gibt oder man keine Zeile blockieren möchte, die andere Anfragen gleichzeitig lesen oder ändern wollen.

**Zusätzliche Absicherung:** Der partielle Unique-Index "höchstens eine offene Instanz pro Quest" ist ein zweites Netz. Selbst wenn die Sperre einmal versagt, lehnt die Datenbank doppelte Instanzen ab.

**Zum Selbstausprobieren:** Zwei `psql`-Sitzungen öffnen, in beiden `BEGIN;` und dann nacheinander dieselbe `SELECT … FOR UPDATE`-Abfrage ausführen. Die zweite hängt, bis in der ersten `COMMIT;` ausgeführt wird. Danach als Test in pytest zwei gleichzeitige Anfragen mit `asyncio.gather` abschicken.

---

## 6. Checkliste "Bin ich bereit für den Alltag?"

Stand: Rückblick M3, 30.12.2026

- [x] Ein Merge nach `main` bringt die neue Version ohne manuellen Schritt online.
- [x] Nach einem Neustart des Servers läuft alles von selbst wieder.
- [ ] Ich weiß, wo ich die Logs der API finde und wie ich sie lese. *(Übung #150)*
- [x] Es gibt ein tägliches, verschlüsseltes Backup an einem externen Ort.
- [x] Ich habe eine Wiederherstellung durchgeführt und die Schritte aufgeschrieben.
- [x] Ein externer Check meldet mir, wenn die App nicht erreichbar ist.
- [ ] Keine Secrets im Repository, und ich weiß, wie ich ein Secret austausche. *(Übung #150)*
- [x] Die Firewall lässt nur 22, 80 und 443 durch; SSH geht nur mit Schlüssel.
