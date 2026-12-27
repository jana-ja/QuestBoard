# ADR-0005: Backups bei Backblaze B2, ohne Löschsperre

Datum: 2026-12-27 · Status: angenommen

## Kontext

Die Datenbank soll jeden Tag verschlüsselt an einem Ort außerhalb des Servers gesichert werden (PRD
Abschnitt 6). Der Betrieb darf insgesamt höchstens 10 € im Monat kosten. Die Datenbank ist klein und
enthält vorerst nur die Daten einer Person. Am wahrscheinlichsten sind alltägliche Pannen: ein
gelöschtes Volume, eine fehlerhafte Migration, ein Problem beim Anbieter des Servers.

## Entscheidung

- Backups liegen in einem privaten Bucket bei Backblaze B2, Region EU Central (Amsterdam). Die ersten
  10 GB sind frei.
- Der Server bekommt einen eigenen Schlüssel für nur diesen Bucket mit den Rechten `listBuckets` und
  `writeFiles`. Er kann damit weder Backups lesen noch gespeicherte Versionen löschen.
- Eine Löschsperre (Object Lock) gibt es nicht.
- Verschlüsselt wird vor dem Hochladen (#108). Der Anbieter sieht nur unlesbare Daten.

## Alternativen

- **Mac holt die Backups täglich ab:** kein weiteres Konto, und der Server kennt keine Zugangsdaten zum
  Speicherort. Läuft aber nur, wenn der Mac an ist.
- **Raspberry Pi holt sie ab:** läuft immer, wäre aber ein zweiter Server, der Pflege braucht.
- **Monatlich von Hand:** wird leicht vergessen, und es gehen bis zu einem Monat Daten verloren.
- **Hetzner Object Storage:** deutscher Anbieter, kostet aber mindestens 6,49 € im Monat plus MwSt.
- **Cloudflare R2:** ebenfalls 10 GB frei, ein Recht nur zum Hochladen ist aber nicht eindeutig
  dokumentiert.
- **Object Lock:** der Speicher verweigert das Löschen für eine feste Zeit, auch mit gestohlenem
  Hauptschlüssel. Für die Daten einer Person ist das mehr Schutz als nötig.

## Konsequenzen

- Einfacher: Backups laufen jeden Tag, unabhängig von einem Gerät zu Hause, voraussichtlich kostenlos.
- Weil der Server nicht löschen darf, muss der Bucket alte Backups selbst entfernen (Lifecycle-Regel,
  #108). Wer den Server übernimmt, kann Backups **ausblenden**. Die Regel darf Ausgeblendetes deshalb
  erst nach einigen Wochen endgültig löschen.
- Zum Wiederherstellen braucht es einen anderen Zugang als den des Servers.
- Wer in das Backblaze-Konto kommt, kann alles löschen. Es braucht ein eigenes Passwort und
  Zwei-Faktor-Anmeldung.
- Die Region gilt für das ganze Konto und lässt sich später nicht ändern.
- Ein Wechsel des Anbieters bleibt einfach, weil wir nur die S3-Schnittstelle nutzen. Kommen weitere
  Personen dazu, prüfen wir die Löschsperre und den US-Anbieter neu.
