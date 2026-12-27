# ADR-0003: Eigener Service Worker statt vite-plugin-pwa

Datum: 2026-12-27 · Status: angenommen

## Kontext

Für die installierte App brauchen wir einen Service Worker. Er soll die Dateien des Frontends
speichern, nie Antworten der API, und nach einem Deployment die neue Version anbieten, ohne
Eingaben zu verlieren. Das PRD sah dafür `vite-plugin-pwa` vor, das die Bibliothek Workbox nutzt.

## Entscheidung

Wir schreiben ihn selbst: `frontend/pwa/service-worker.js` läuft im Browser, `pwa/plugin.ts` trägt
beim Build Dateiliste und Version ein, `src/pwa/useUpdate.ts` bietet neue Versionen an.

## Alternativen

- **`vite-plugin-pwa` 2.0.0:** Weit verbreitet und kann viel mehr. Es brachte beim Ausprobieren aber
  347 zusätzliche Pakete und vier Sicherheitsmeldungen (`npm audit`, mittlere Schwere) mit. Seine
  fertige Aktualisierung lädt außerdem alle offenen Tabs neu, auch den, in dem jemand tippt.
- **Ohne Service Worker:** Installieren ginge trotzdem. Ohne Verbindung käme dann aber die
  Fehlerseite des Browsers.

## Konsequenzen

- Einfacher: keine neue Abhängigkeit, und das Verhalten steht in gut 60 Zeilen lesbarem Code.
- Schwieriger: Fehler darin sind unsere. Ein Service Worker bleibt auf den Geräten, deshalb prüfen
  die Tests in `e2e/pwa.spec.ts` ihn mit zwei echten Builds.
- Notausgang: Liefert der Server für `/sw.js` einen 404, entfernt der Browser den Service Worker,
  und die App lädt wieder alles vom Server.
- Neu prüfen, wenn Offline-Nutzung oder Push-Benachrichtigungen dazukommen (PRD Abschnitt 4).
