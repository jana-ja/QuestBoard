# Lessons Learned

Wenn etwas mehr als eine halbe Stunde gekostet hat: Ursache und Lösung in zwei, drei Sätzen.

| Datum | Thema | Was war das Problem? | Ursache und Lösung |
|---|---|---|---|
|6.10.26|venv|Virtuelle Umgebungen kann man nicht verschieben. Eine venv enthält absolute Pfade, zum Beispiel in den Shebangs und in der .pth-Datei des editable installierten Pakets.|.venv löschen und uv sync neu ausführen. Und in VS Code den Interpreter neu wählen und das Fenster neu laden.|
|23.10.26|Git|Ein Branch, der von origin/main aus angelegt wird, trackt main. Dann landet git push auf main. Abhilfe: von einem lokalen Branch aus anlegen oder mit git push -u origin <branch> pushen.|
|23.10.26|Force-Push zur Korrektur|Bei einem Force-Push zur Korrektur muss man vorher den richtigen Zielstand prüfen.|Mit dem Activity-Log auf GitHub oder git reflog nachsehen, welcher Commit vorher oben lag. Wird der falsche Stand gepusht, verschwinden gemergte PRs.|
| 23.10.26 | GitHub Actions Jobs | Check-Backend Job soll effizient nur bei Änderungen am backend laufen, aber andere PRs nicht blocken. | Ein übersprungener Job gilt für einen Pflichtcheck als erfolgreich, ein nicht gestarteter Workflow liefert gar kein Ergebnis. Deshalb gehört der Pfadfilter auf die Job-Ebene, und der Job, der die Änderungen prüft, ist selbst ein Pflichtcheck. |
| 23.10.26 | GitHub Actions Jobs | Pflichtchecks auf GtHub einstellen, bevor der workflow auf main ist, blockiert alle weiteren PRs (außer den der den workflow enthält). | Pflichtchecks erst einstellen, wenn der Workflow auf main liegt. |
| 24.10.26 | PostgreSQL | Bezeichner mit '-' müssen in Anführungszeichen gesetzt werden ("example-name"). | In Bezeichnern bevorzugt "_" statt "-" verwenden. |
| 24.10.26. | Docker Compose $$ | Variable im Healthcheck wurde von Compose aufgelöst, nicht im Container | Compose ersetzt ${VAR} vor dem Start, auch innerhalb von Anführungszeichen. $$ escaped das $, dann löst die Shell im Container die Variable aus der Umgebung des Containers auf. |
| 24.10.26. | Docker Compose Defaults | Default fehlte an einer zweiten Stelle | ${VAR:-default} gilt nur an dieser einen Stelle. Muss Compose die Variable mehrfach auflösen, den Default wiederholen oder YAML-Anker nehmen. Besser: Werte einzeln an den Dienst geben und dort zusammensetzen. |
| 13.11.26 | Docker Datenpersistenz | - | Daten bleiben in Containern erhalten bei stop, aber nicht bei down. Daten in Volumens überleben auch down, aber nicht down -v |
| 13.11.26 | Compose Projektname | Compose verwendet Ordnernamen als prefix für container und volume Namen. Zwei Projekte mit gleichen Ordnernamen können uneindeutige Namen erzeugen. | Projektnamen in Compose explizit setzen, dieser wird dann statt des Ordnernamens verwendet |
| 20.12.26 | TypeScript 7 und Werkzeuge | `openapi-typescript` lässt sich neben TypeScript 7 nicht installieren und läuft damit auch nicht. | TypeScript 7 ist in Go neu geschrieben und bietet die alte JavaScript-API des Compilers nicht mehr an, auf die viele Werkzeuge aufbauen. Lösung: den Generator in `frontend/tools/api-types/` mit eigenem `package.json`, Lockfile und TypeScript 5 isolieren. Vor neuen Werkzeugen im Frontend die Peer Dependency auf `typescript` prüfen. |
