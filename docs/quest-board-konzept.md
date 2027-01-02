# Quest Board – Fachkonzept

Stand: 01.01.2027

Quest Board ist eine Todo-App mit Gamification im Mittelalter-RPG-Stil. Neben verpflichtenden Aufgaben schlägt sie gezielt Quests für Hobbys, Erholung und neue Erfahrungen vor, um eine Balance zwischen Work und Fun herzustellen.

Dieses Dokument beschreibt die **Fachlogik**: Quest-Modell, Regeln, Board, Balance und Belohnungen. Produktumfang, Technik, Betrieb und Meilensteine stehen im PRD (`quest-board-prd.md`).

---

## 1. Getroffene Entscheidungen

| Thema | Entscheidung |
|---|---|
| Benennung | Es gibt nur **Main Quests** (verbindlich) und **Side Quests** (freiwillig). Alle weiteren Eigenschaften sind frei kombinierbar und werden über Symbole dargestellt, nicht über eigene Namen. |
| Main ist abgeleitet | Main ist kein gespeichertes Feld, sondern ergibt sich aus der Verbindlichkeit am aktuellen Datum. |
| Work/Fun | Jede Quest bringt entweder Work- oder Fun-Punkte. Work/Fun ist unabhängig von Main/Side, damit Work nicht als "wichtiger" dargestellt wird. |
| Punktarten | In v1 nur Work und Fun. Keine dritte Punktart für Growth; Fortschritt in einem Lebensbereich zeigen die Gilden. |
| Fun-Art | Fun-Quests haben optional eine Art: **Rast** oder **Erkundung**. Beide bringen Fun-Punkte; die Art dient der Reflexion und der Mischung im Pool. |
| Life/Character | Keine eigenen Typen. Lebensbereiche bilden die Gilden ab, unabhängig von Work/Fun. |
| Wiederholung | Drei Arten: **Einmalig**, **Cooldown** (ab Erledigung), **Fester Turnus** (kalendergebunden). |
| Lebensspanne | Gibt es nur bei festem Turnus. Default = Turnus, kürzer erlaubt, länger nicht. |
| Turnus-Anker | Statt eines Offsets gibt es ein Anker-Datum (Beginn des ersten Zeitraums). Rotationen entstehen durch versetzte Anker. |
| Zeiteinheiten | Tage, Wochen, Monate, Jahre. |
| Verbindlichkeit | **Keine**, **Immer** oder **Ab Datum** (Eskalation). "Ab Datum" nur bei einmaligen Work-Quests. Fun wird nur als fester Termin oder Ritual verbindlich. |
| Eskalation | Eine Side Quest mit "Ab Datum" wird an diesem Datum zur Main Quest und automatisch ins Logbuch gesetzt (Siegel-Moment). |
| Zurücklegen | Side Quests können aus dem Logbuch zurückgelegt werden, Main Quests nicht. Die Regel wird aus der aktuellen Verbindlichkeit abgeleitet. Was heute vom Board kam, liegt danach wieder dort. |
| Verfallen | Nur Quests mit festem Turnus verfallen (am Ende ihrer Lebensspanne). Alles andere bleibt, bis es erledigt oder zurückgelegt wird. |
| Überfällig | Nur Quests mit Frist können überfällig werden (absolutes Fälligkeitsdatum oder relative Frist bei Cooldown). Ohne Frist wird nur das Alter angezeigt. |
| Übersprungen | Eine nicht erledigte Turnus-Quest zählt als übersprungen, egal ob sie angenommen wurde oder nicht. Der Zähler gilt seit der letzten Erledigung. |
| Badges | Work-Side-Quests zeigen `times_skipped` bzw. `times_offered` an. Fun-Quests zeigen nie Badges, auch wenn intern gezählt wird. |
| Angebots-Sperre | Gibt es nicht. Zufall plus Cooldown sorgt für genug Abwechslung. |
| Angefangen-Status | Gibt es nicht. Eine angenommene Quest im Logbuch *ist* angefangen. |
| Lange liegende Quests | Das Alter einer Quest im Logbuch wird dezent angezeigt; optional kommt ein freundlicher Hinweis nach längerer Zeit. |
| Nachtragen | Spontan erledigte Dinge können nachgetragen werden (aus dem Pool oder als freie Quest, direkt erledigt), für heute oder einen der 7 Tage davor. Details in Abschnitt 4. |
| Bearbeiten | Änderungen gelten sofort für alles Offene und Zukünftige, Vergangenes bleibt über die Snapshots unverändert. Details in Abschnitt 6. |
| Rückgängig | Abhaken ohne Sicherheitsdialog, dafür mit "Rückgängig" direkt danach und Wiederöffnen bis zum Tageswechsel. |
| Löschen | Nie erledigte Quests werden gelöscht, sonst archiviert (`is_active = false`). Für den Nutzer sieht beides gleich aus. |
| Überbuchung | Man darf mehr annehmen als geplant, mit Hinweis (relevant ab Einführung des Tages-Manas). |
| Gestaltung | Das Board ist ein Holzbrett mit angepinnten Zetteln, ein Aushang für Abenteurer: mittelalterlich, ritterlich, magisch. Grafiken sind austauschbar. Details in Abschnitt 7. |
| Tagesbeginn | Default 4:00 Uhr, im Profil einstellbar (0:00 bis 12:00 Uhr), ebenso die Zeitzone. Details in Abschnitt 8. |
| Wochenbeginn | Montag. Einstellbar wird er erst mit der ersten Funktion, die ihn braucht (z. B. Wochenrückblick). Turnus-Quests richten sich nach ihrem Anker, die Balance kennt keine Wochen. |
| Tageswechsel | Eine idempotente, nachholfähige Funktion, in v1 "faul" bei der ersten Anfrage des Tages aufgerufen, abgesichert durch eine Sperre pro Nutzer. Details in Abschnitt 8. |
| Bauplan und Instanz | Der **Bauplan** ist das, was man anlegt und bearbeitet. Daraus entstehen **Instanzen**, die auf dem Board oder im Logbuch liegen und bei Erledigung einen Snapshot bekommen. Zähler, Balance und Punkte werden aus den Instanzen abgeleitet. "Quest" steht allein, wo der Unterschied egal ist. |
| Turnus und Zeitraum | Der **Turnus** ist der Rhythmus im Bauplan (z. B. jede Woche). Der **Zeitraum** ist die Spanne, für die eine Instanz davon steht: von einem Beginn bis zum nächsten (z. B. Freitag bis Donnerstag). Mit kürzerer Lebensspanne verfällt sie schon vorher. |
| Balance | Fun-Anteil der erledigten Punkte mit exponentiellem Abklingen und neutralem Grundwert, bezogen auf einen Zielwert. Keine Minuspunkte. Details in Abschnitt 9. |
| Belohnungen v1 | Abhak-Moment, Heldenlevel mit Harmonie-Bonus, schlichte Heldenchronik, Titel und Erfolge. Keine Ingame-Währung, keine Verlust-Mechaniken. Details in Abschnitt 10. |
| Level fixieren | In der Testphase werden Level aus der Historie abgeleitet. Später werden erreichte Level fixiert, damit Formeländerungen niemanden zurückstufen. |
| Startpaket und Onboarding | Ein Startpaket mit Beispiel-Quests wird beim Onboarding in den eigenen Pool **kopiert**. Das Onboarding selbst besteht aus kleinen Quests. Details in Abschnitt 11. |
| Mehrere Nutzer | Jede Tabelle hat einen Besitzer (`user_id`), IDs sind UUIDs. Soziale Funktionen sind nicht geplant; falls doch, dann höchstens "sehen, was andere machen". |
| Gilden | Sechs feste Gilden mit 14 Zweigen stehen für Lebensbereiche. Eine Quest kann zu beliebig vielen Zweigen gehören, freiwillig. Zuerst kommt die Zuordnung, dann Punkte und Ränge. Details in Abschnitt 3. |
| Keine Pfade | Die früher geplanten Pfade entfallen: Fortschritt in einem Bereich decken die Gilden mit ihren Rängen ab. |
| Event-Quests (später) | Einmalige Event-Quests, die zum Eventende offen sind, verschwinden. |
| Questreihen (später) | Werden als Folge von Etappen modelliert; eine Etappe kann mehrere Quests enthalten. |

---

## 2. Datenmodell

Notation in Python mit Pydantic, passend zum Backend (FastAPI). Die Varianten sind **Discriminated Unions** – das Python-Gegenstück zu sealed classes. Mit `match` und `assert_never` prüft der Type Checker, dass alle Fälle behandelt werden.

```python
from datetime import date, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID
from pydantic import BaseModel, Field, model_validator


# --- Zeitspannen ---------------------------------------------------------

class TimeUnit(StrEnum):
    DAYS = "days"
    WEEKS = "weeks"
    MONTHS = "months"
    YEARS = "years"

class Timespan(BaseModel):
    amount: int = Field(gt=0)
    unit: TimeUnit
    # fits_into(other): nie länger als other, egal an welchem Datum. Monate und Jahre
    # untereinander exakt (1 Jahr = 12 Monate), sonst zählt der ungünstigste Fall
    # (Monat = 28 bis 31 Tage, Jahr = 365 bis 366 Tage).


# --- Seite (Work / Fun) --------------------------------------------------

class FunKind(StrEnum):
    REST = "rest"
    EXPLORATION = "exploration"

class Work(BaseModel):
    type: Literal["work"] = "work"

class Fun(BaseModel):
    type: Literal["fun"] = "fun"
    kind: FunKind | None = None

Side = Annotated[Work | Fun, Field(discriminator="type")]


# --- Wiederholung --------------------------------------------------------

class Once(BaseModel):
    type: Literal["once"] = "once"

class Cooldown(BaseModel):
    type: Literal["cooldown"] = "cooldown"
    after: Timespan
    due_within: Timespan | None = None   # relative Frist ab Erscheinen, nur mit Always

class Fixed(BaseModel):
    type: Literal["fixed"] = "fixed"
    every: Timespan
    anchor: date                          # Beginn des ersten Zeitraums
    lifespan: Timespan | None = None      # None = gesamter Zeitraum; sonst ≤ every

Recurrence = Annotated[Once | Cooldown | Fixed, Field(discriminator="type")]


# --- Verbindlichkeit -----------------------------------------------------

class NotBinding(BaseModel):
    type: Literal["none"] = "none"         # freiwillig

class Always(BaseModel):
    type: Literal["always"] = "always"     # immer verbindlich

class From(BaseModel):
    type: Literal["from"] = "from"         # ab Datum verbindlich (nur Work, nur Once)
    date: date

Binding = Annotated[NotBinding | Always | From, Field(discriminator="type")]


# --- Gilden --------------------------------------------------------------

class GuildBranch(StrEnum):
    CLEANING = "cleaning"                 # Haushalt
    HOUSE_AND_YARD = "house_and_yard"
    PAPERWORK = "paperwork"               # Ordnung
    DECLUTTERING = "decluttering"
    SPORT = "sport"                       # Körper
    HEALTH = "health"
    SELF_CARE = "self_care"
    CRAFT = "craft"                       # Schaffen
    ART = "art"
    PSYCHE = "psyche"                     # Geist
    SELF_EXPRESSION = "self_expression"
    LEISURE = "leisure"
    FRIENDS = "friends"                   # Gemeinschaft
    FAMILY = "family"

class Guild(StrEnum):                     # nie gespeichert, ergibt sich aus dem Zweig
    HOUSEHOLD = "household"
    ORDER = "order"
    BODY = "body"
    CREATION = "creation"
    MIND = "mind"
    COMMUNITY = "community"


# --- Bauplan ------------------------------------------------------------

class Size(StrEnum):
    S = "s"
    M = "m"
    L = "l"

class Quest(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    side: Side
    recurrence: Recurrence
    binding: Binding
    visible_from: date | None = None      # erscheint ab
    due_date: date | None = None          # absolute Frist, nur mit Once und Always oder From
    size: Size                            # Gewicht für Punkte und Balance
    branches: set[GuildBranch] = set()    # Zweige der Gilden, siehe Abschnitt 3
    event_id: UUID | None = None          # später: Events
    chain_stage_id: UUID | None = None    # später: Questreihen
    is_active: bool = True

    @model_validator(mode="after")
    def check_rules(self) -> "Quest": ...  # Regeln siehe "Validierungsregeln"


# --- Instanz ------------------------------------------------------------

class Status(StrEnum):
    OFFERED = "offered"
    ACCEPTED = "accepted"
    DONE = "done"
    EXPIRED = "expired"
    RETURNED = "returned"

class Origin(StrEnum):
    BOARD = "board"                        # vom Board angenommen
    AUTO_LOGBOOK = "auto_logbook"          # automatisch ins Logbuch (Main)
    LOGGED_AFTERWARDS = "logged_afterwards"  # nachgetragen

class QuestInstance(BaseModel):
    id: UUID
    user_id: UUID
    quest_id: UUID
    logical_day: date                     # Tag, an dem die Instanz erschienen ist
    shown_from: datetime                  # erschienen auf Board bzw. im Logbuch
    expires_at: datetime | None           # nur bei Fixed (Ende der Lebensspanne)
    due_at: datetime | None               # konkrete Frist (aus due_date oder due_within)
    accepted_at: datetime | None
    completed_at: datetime | None
    logged_at: datetime | None            # nur nachgetragen: wann eingetragen
    status_before_logging: Status | None  # nur nachgetragen: Stand davor (None = neu)
    status: Status
    origin: Origin | None                 # steht ab der Annahme fest
    snapshot: "QuestSnapshot | None"      # wird bei Erledigung geschrieben


# Enthält alles, was Balance, Chronik, Erfolge und Gilden brauchen,
# damit spätere Änderungen am Bauplan die Historie nicht verändern.
class QuestSnapshot(BaseModel):
    name: str
    side: Side                            # inkl. Fun-Art
    size: Size
    points: int
    completed_at: datetime
    was_main: bool
    was_escalated: bool
    branches: set[GuildBranch]            # leer bei allem, was vor den Gilden erledigt wurde
    balance_at_completion: float          # Stand der Waage vor dieser Quest
```

In der Datenbank werden die Varianten als flache Spalten gespeichert (z. B. `side`, `fun_kind`, `recurrence_type`, `every_amount`, …) und über CHECK-Constraints abgesichert. Die Felder für Gilden, Events und Questreihen bekommen ihre Spalten erst mit dem jeweiligen Feature. Die Regel `lifespan ≤ every` braucht Kalenderrechnung und wird nur im Code geprüft. Das Mapping zwischen Tabellen und Pydantic-Modellen ist die einzige Stelle, an der beide Welten aufeinandertreffen.

### Abgeleitete Werte

```python
def is_binding_at(quest: Quest, day: date) -> bool:
    match quest.binding:
        case NotBinding():
            return False
        case Always():
            return True
        case From(date=d):
            return day >= d
        case _ as unreachable:
            assert_never(unreachable)

is_main          = is_binding_at(quest, heute)
can_return       = not is_binding_at(quest, heute)
is_fixed_on_board = isinstance(quest.recurrence, Fixed)
times_skipped    = Anzahl EXPIRED-Instanzen seit der letzten DONE-Instanz
times_offered    = Anzahl nicht angenommener Angebote seit der letzten Annahme (ohne das heutige)
```

### Validierungsregeln

- `From` nur bei `Work` und nur bei `Once`.
- Bei `Fun` ist Verbindlichkeit nur als Termin (`Once` + `Always`) oder Ritual (`Fixed` + `Always`) erlaubt; `Cooldown` + `Always` nicht.
- `due_date` nur mit `Always` oder `From` und nur bei `Once`. Wiederkehrende Quests haben stattdessen `due_within` (Cooldown) oder verfallen am Ende ihrer Lebensspanne (Fixed).
- `due_date` nicht vor `visible_from` und bei `From` nicht vor dem Main-Datum: Sonst wäre die Quest schon überfällig, wenn sie erscheint oder verbindlich wird. Derselbe Tag ist erlaubt, eine Frist in der Vergangenheit auch (Liegengebliebenes eintragen). Geprüft wird nur beim Speichern, nicht beim Lesen: Ältere Quests bleiben nutzbar.
- `due_within` nur bei `Cooldown` mit `Always`.
- `lifespan ≤ every` bei `Fixed`.
- Pro Quest gibt es höchstens eine offene Instanz (Status `OFFERED` oder `ACCEPTED`). In der Datenbank als partieller Unique-Index abgesichert.

---

## 3. Quest-Arten

Die Arbeitstitel beschreiben nur Kombinationen, sie sind keine eigenen Namen in der App. Sichtbar ist nur **Main** oder **Side**.

| In der App | Seite | Wiederholung | Verbindlichkeit | visible_from | Frist | Beispiele | Verhalten |
|---|---|---|---|---|---|---|---|
| **Side** · Turnus | Work | Fixed | None | – | – | Kühlschrank checken (täglich), Bad putzen (wöchentlich), Keller fegen (6-Wochen-Rotation) | Liegt für die Lebensspanne auf der festen Board-Seite, muss angenommen werden. Verfällt am Ende, nicht erledigt = übersprungen, Badge sichtbar. |
| **Main** · Turnus | Work | Fixed | Always | – | – | Miete prüfen, Mülltonne rausstellen | Jede Instanz landet automatisch im Logbuch. Verfällt am Ende und wird als verpasst markiert. |
| **Side** · einmalig ("Iwann") | Work | Once | None | optional | – | Kram aussortieren, Glas wegbringen | Wird aus dem Pool gezogen, `times_offered`-Badge. Zurücklegbar, verschwindet nach Erledigung. |
| **Side** · wiederkehrend | Work | Cooldown | None | – | – | Haare schneiden, Auto waschen | Wie einmalig, kehrt nach Erledigung mit Cooldown in den Pool zurück. |
| **Main** · wiederkehrend | Work | Cooldown | Always | optional (erste Instanz) | optional `due_within` | Zahnarztkontrolle, Reifendruck prüfen | Nach Ablauf des Cooldowns automatisch im Logbuch. Überfällig nur mit Frist. |
| **Side → Main** · eskalierend | Work | Once | From(Datum) | optional | optional `due_date` | Steuererklärung, Kleiderschrank aussortieren | Bis zum Datum normale Side Quest im Pool, danach Main (Siegel). Wird häufiger gezogen, je näher das Datum rückt, kurz vorher garantiert. |
| **Main** · einmalig | Work | Once | Always | – | optional `due_date` | Auto in die Werkstatt, Geschenk besorgen | Sofort im Logbuch, nicht zurücklegbar. Nach Frist überfällig markiert, bleibt stehen. |
| **Main** · Termin | Work oder Fun | Once | Always | gesetzt | `due_date` | Arzttermin, Konzert, Geburtstagsfeier | Erscheint ab `visible_from` direkt im Logbuch. |
| **Side** · wiederkehrend | Fun | Cooldown | None | – | – | Serie schauen, Puzzle, Freundin schreiben, Linolschnitt | Wird aus dem Pool gezogen, keine Badges. Bleibt im Logbuch, bis abgehakt oder zurückgelegt; kehrt danach in den Pool zurück (nach Abhaken mit Cooldown). |
| **Side** · einmalig | Fun | Once | None | optional | – | Neues Restaurant testen, Kletterhalle ausprobieren | Wie wiederkehrend, verschwindet nach Erledigung. Typischerweise Erkundung. |
| **Side** · Ritual | Fun | Fixed | None | – | – | Sonntagsspaziergang | Erscheint regelmäßig auf der festen Board-Seite, nie ein Skip-Badge. |
| **Main** · Ritual | Fun | Fixed | Always | – | – | Spieleabend freitags | Fester wiederkehrender Termin im Logbuch. |

Für alle Arten gilt: `size` ist immer gesetzt, Fun-Quests haben optional eine Fun-Art.

### Gilden und Zweige

Eine **Gilde** steht für einen Lebensbereich: Work/Fun sagt, wie sich eine Quest anfühlt, die Gilde, wofür sie gut ist. Jede Gilde hat zwei oder drei **Zweige**. Zugeordnet werden nur Zweige, die Gilde ergibt sich daraus. Gedacht sind sie zum Filtern und Gruppieren in "Alle Quests", Punkte und Ränge sind Spaß. Ob das Leben ausgeglichen ist, sagt die Waage, nicht der Vergleich der Gilden.

| Gilde | Bereich | Zweige | Beispiele |
|---|---|---|---|
| **Die Burgwacht** | Haushalt | Putzen | Bad putzen, Wäsche, Müll, Backofen reinigen |
| | | Haus und Hof | Regenrinne, Terrasse kärchern, Garten, Auto waschen |
| **Die Vogtei** | Ordnung | Papierkram | Rechnungen, Steuererklärung, Geld |
| | | Ausmisten und Organisieren | Kleiderschrank ausmisten, Negative einscannen, Kleinanzeigen |
| **Die Waldläufer** | Körper | Sport | Klettern, Pole Dance, Schwimmen, Wandern |
| | | Gesundheit | Arzttermine |
| | | Selbstpflege | Haare schneiden, Baden, Kochen |
| **Die Kunstschmiede** | Schaffen | Handwerk | Häkeln nach Anleitung, Programmierprojekte |
| | | Kunst | Malen, Linolschnitt, Harfe |
| **Der Mystikerzirkel** | Geist | Psyche | Therapie, Psychologie |
| | | Entfaltung | freies Malen, Tagebuch, Meditation, Spirituelles |
| | | Muße | Zocken, Serien, Lesen, Konzert |
| **Der Lindenbund** | Gemeinschaft | Freunde | Spieleabend, Freundin schreiben, Geschenke |
| | | Familie | Familie besuchen |

**Regeln:**
- Die Zuordnung ist freiwillig und geht mit beliebig vielen Zweigen: Schwimmen mit Freunden ist Sport und Freunde. Die Schnellanlage fragt nicht danach.
- Jede Gilde ist für Work und Fun offen.
- Die Zweige hängen am Bauplan, nicht am einzelnen Mal. Bei "Häkeln" zählt, was meistens zutrifft.
- Gilden und Zweige sind eine feste Liste im Code, ohne eigene Verwaltung. Gespeichert werden nur Schlüssel (`cleaning`), Namen kommen aus der Übersetzung. Ein Zweig kann später zu einer anderen Gilde umziehen, ohne dass Quests angefasst werden; seine Punkte ziehen dann mit um.
- Vergangenes bleibt: Der Snapshot hält die Zweige bei der Erledigung fest. Was vor der Einführung erledigt wurde, hat keine und zählt für keine Gilde.
- **Punkte:** Jede beteiligte Gilde bekommt die vollen Punkte der Quest, auch bei mehreren ihrer Zweige aber nur einmal. Level und Waage zählen jede Quest weiterhin einmal.

**Abgrenzung in Grenzfällen:** Handwerk wird benutzt, Kunst wird genossen. Kunst und Handwerk sagen, was man tut, Entfaltung, was es einem gibt; ein frei gemaltes Bild ist beides. Was man genießt, ohne selbst etwas zu schaffen, ist Muße. Lernen ist kein eigener Zweig, weil es bei fast jedem Hobby nebenbei geschieht.

In der App steht der Bereich beim Auswählen und Gruppieren neben dem Gildennamen, z. B. "Die Burgwacht · Haushalt". An der Quest selbst stehen auf Board, im Logbuch und in der Übersicht nur die Gilden. Im Formular ist die Auswahl eingeklappt, damit es kurz bleibt. Zweige heißen schlicht, damit beim Anlegen und Filtern niemand übersetzen muss.

---

## 4. Lebenszyklus

| | Abhaken | Zurücklegen | Ende der Lebensspanne |
|---|---|---|---|
| **Side, Fixed** | erledigt bis zum nächsten Zeitraum | zurück aufs Board | verfällt, übersprungen +1 |
| **Main, Fixed** | erledigt bis zum nächsten Zeitraum | nicht möglich | verfällt, als verpasst markiert |
| **Side, Once** | verschwindet komplett | zurück aufs Board oder in den Pool (siehe unten) | – |
| **Side, Cooldown** | zurück in den Pool mit Cooldown | zurück aufs Board oder in den Pool (siehe unten) | – |
| **Main, Once** | erledigt | nicht möglich | – (bleibt, ggf. überfällig) |
| **Main, Cooldown** | neue Instanz nach Cooldown | nicht möglich | – (bleibt, ggf. überfällig) |

Beim Zurücklegen einer Turnus-Quest geht dieselbe Instanz zurück aufs Board, sie zählt also höchstens einmal als übersprungen. Während eines Cooldowns lässt sich eine Quest nicht annehmen, wohl aber nachtragen.

Wohin eine **Pool-Quest** (Once oder Cooldown) beim Zurücklegen geht, hängt davon ab, woher sie kam:

| Angenommen | Zurücklegen |
|---|---|
| heute, und sie lag im heutigen Angebot | zurück auf ihren Platz im Angebot. Bleibt sie dort bis zum Tagesende, zählt sie als angeboten, als wäre sie nie angenommen worden. |
| an einem früheren logischen Tag | zurück in den Pool, das heutige Angebot ist schon gezogen |
| aus der Übersicht, ohne im Angebot zu liegen | zurück in den Pool |

Geht sie in den Pool, sagt der Hinweis, dass man sie in der Übersicht findet.

### Nachtragen

Im Dialog wählt man zuerst den Tag und dann genau eine Quest: eine vorhandene aus der Liste oder den eingetippten Namen als neue Quest für Work oder Fun. Das Textfeld durchsucht zugleich die Liste. Eingetragen wird erst mit "Nachtragen", und die Bestätigung nennt den Tag.

Gewählt wird nur der Tag, keine Uhrzeit: heute oder einer der 7 logischen Tage davor. Vorausgewählt ist gestern, denn was man heute erledigt hat, holt man besser ins Logbuch und hakt es dort ab. Alles, was von der Erledigung abhängt, rechnet mit diesem Tag:

- **Cooldown** läuft ab dem gewählten Tag. Ist er schon vorbei, ist die Quest sofort wieder verfügbar, eine Main Quest liegt gleich wieder im Logbuch.
- **Balance** und Fun-Mischung zählen den Eintrag an diesem Tag. Der Snapshot zeigt den Stand am Ende des Tages, später Erledigtes zählt nicht mit. Snapshots späterer Quests ändern sich nicht mehr.
- **Fester Turnus:** Der Eintrag zählt für die Instanz, in deren Zeitraum der Tag liegt. Ist sie verfallen, gilt sie als erledigt statt übersprungen, und die aktuelle bleibt offen. Liegt der Tag vor der ersten Instanz, ist es ein zusätzlicher Eintrag.
- **Offene Instanz:** Sie wird mit erledigt. Ausnahme bei Cooldown: Ist sie erst nach dem gewählten Tag erschienen und wäre die Quest inzwischen ohnehin zurück, bleibt sie offen.

Bis zum Tageswechsel steht der Eintrag unter "Heute erledigt", bei einem früheren Tag mit diesem Tag.

### Rückgängig machen

- Direkt nach dem Abhaken erscheint kurz ein Hinweis mit **"Rückgängig"**.
- Direkt nach dem **Nachtragen** macht "Rückgängig" alles ungeschehen: Eine dabei neu angelegte Quest ist wieder weg, eine vorhandene ist wieder dort, wo sie vorher war (Board, Pool, Pause, offen im Logbuch oder verfallen).
- Zusätzlich kann eine erledigte Quest **bis zum Tageswechsel** im Bereich "Heute erledigt" des Logbuchs wieder geöffnet werden. Danach ist sie festgeschrieben. Für einen früheren Tag Nachgetragenes steht dort mit "Rückgängig" statt "Wieder öffnen": Es war heute nicht offen, also wird der Eintrag zurückgenommen.
- Da Punkte, Balance, Level und Erfolge aus den Instanzen abgeleitet werden, korrigiert sich beim Rückgängigmachen alles automatisch. Eine einmalige Quest, die verschwunden war, ist wieder da; ein begonnener Cooldown wird aufgehoben.
- Kein Sicherheitsdialog beim Abhaken: Er würde den Abhak-Moment stören und wird erfahrungsgemäß reflexartig weggeklickt.

---

## 5. Quests anlegen

### Dialog

Die Fragen werden in dieser Reihenfolge gestellt, weil die Optionen voneinander abhängen:

1. **Pflicht oder Spaß?** → Work / Fun
2. **Wie oft?** → einmalig / zu festen Zeiten / wieder nach einer Pause
3. **Main Quest oder Side Quest?** Die Optionen hängen von 1 und 2 ab:
   - Work, einmalig: Side / Main sofort / Main ab Datum
   - Work, wiederholend: Side / Main
   - Fun: Side / Main (fester Termin bzw. Ritual)

Danach folgt ein Formular mit den vorausgefüllten Antworten und den restlichen Details (Name, Größe, Zeitangaben, Fun-Art usw.).

### Schnellanlage (Brain-Dump)

Nur der Name wird eingegeben. Default: **Side Quest, Work, einmalig, nicht verbindlich, Größe M**. Details können später ergänzt werden.

Mit dem Haken **"Direkt ins Logbuch"** ist die Quest sofort angenommen. Sie bleibt eine Side Quest, belegt keinen Platz auf dem Board und geht beim Zurücklegen in den Pool. Der Haken ist beim Öffnen aus und bleibt danach so, wie man ihn setzt, bis der Dialog geschlossen wird: So lassen sich mehrere Ideen nacheinander ins Logbuch legen.

Welche Wege tatsächlich genutzt werden, wird getestet und danach verfeinert.

---

## 6. Quests bearbeiten und löschen

**Grundregel:** Änderungen gelten sofort für alles Offene und Zukünftige. Vergangenes bleibt unverändert (über die Snapshots geschützt).

| Änderung | Wirkung |
|---|---|
| Name, Größe, Seite, Fun-Art | Offene Instanzen zeigen sofort den neuen Stand. Punkte und Seite werden erst beim Abhaken im Snapshot festgehalten. |
| Zweige der Gilden | Gelten ab der nächsten Erledigung, auch für die offene Instanz. Bereits Erledigtes behält seine Zweige. |
| Cooldown | Wirkt sofort, weil der nächste mögliche Zeitpunkt aus letzter Erledigung + Cooldown berechnet wird. |
| Lebensspanne | Die offene Instanz wird angepasst: `expires_at = shown_from + neue Lebensspanne`. Verkürzen und Verlängern funktionieren gleich. |
| Turnus | Der Anker wird auf das Erscheinungsdatum der offenen Instanz gesetzt (bzw. der letzten, falls keine offen ist). Die nächste Instanz erscheint bei `Anker + neuer Turnus`. Beispiel: Die Quest erschien Montag mit 2-Wochen-Turnus, Umstellung auf wöchentlich → nächste Instanz kommenden Montag. Wer im selben Schritt selbst einen neuen Anker wählt, behält diesen. Ohne eigene Lebensspanne endet die offene Instanz mit dem neuen Turnus. |
| Starttag (Anker) | Die offene Instanz zieht in den Zeitraum um, der nach dem neuen Start gerade läuft, und bleibt auf dem Board bzw. im Logbuch. Beispiel: Sie erschien Sonntag, der Start wird auf den Freitag davor geändert → sie gilt von Freitag bis Donnerstag, die nächste kommt am Freitag. Liegt der neue Start in der Zukunft, endet die offene Instanz wie bisher, spätestens aber, wenn die neue erscheint. |
| Verbindlichkeit | Ergibt sich aus der abgeleiteten Regel: Wird eine Quest verbindlich, wandert sie ins Logbuch; wird sie freiwillig, darf sie zurückgelegt werden. |
| Erscheint ab | Liegt der neue Tag in der Zukunft, verschwindet die offene Instanz (auch aus dem Logbuch) und die Quest kommt an diesem Tag wieder. Das zählt nicht als übersprungen. |
| Frist | Die offene Instanz bekommt sofort die neue Frist, bzw. keine mehr. |
| Wiederholungsart | Die offene Instanz bleibt bestehen; die neue Art gilt ab der nächsten Instanz. Ausnahme fester Turnus: Ein noch nicht angenommenes Pool-Angebot weicht sofort, eine Instanz im Logbuch zieht in den laufenden Zeitraum um (wie beim Starttag) und kann ab dann verfallen. |

**Randfälle:**
- Liegt die neu berechnete Lebensspanne bereits in der Vergangenheit, endet die Instanz beim nächsten Tageswechsel statt sofort, damit sie heute noch erledigt werden kann.
- Es gibt nie zwei offene Instanzen derselben Quest. Eine neue Instanz entsteht erst, wenn die vorherige beendet ist.
- Gibt es keine offene Instanz und ist die Quest durch die Änderung jetzt fällig, erscheint sie sofort, nicht erst beim nächsten Tageswechsel. Eine schon erledigte oder verfallene Instanz kommt dadurch nicht zurück.
- Passt eine Änderung nicht zum Rest der Quest (z. B. Frist bei einer Quest, die freiwillig wird, oder Verschieben hinter die Frist), wird sie abgelehnt. Es fällt nie stillschweigend etwas weg, und eine Frist wandert nicht von selbst mit.

**Löschen:**
- Wurde die Quest nie erledigt, wird sie mitsamt offenen Instanzen gelöscht.
- Andernfalls wird sie archiviert (`is_active = false`), damit Snapshots und Verweise erhalten bleiben. Offene Instanzen werden entfernt.
- Für den Nutzer sieht beides gleich aus. Was heute erledigt wurde, bleibt unter "Heute erledigt" sichtbar, lässt sich nach dem Löschen aber nicht wieder öffnen.

---

## 7. Board und Logbuch

### Zwei Hauptansichten

- **Quest Board:** das Angebot. Hier nimmt man Side Quests bewusst an.
- **Logbuch:** alles, wozu man sich verpflichtet hat: automatisch gesetzte Main Quests und angenommene Side Quests. Zeigt offene und heute erledigte Quests. Wenn das Logbuch abgehakt ist, ist der Tag geschafft, auch wenn das Board nicht leer ist.

Daneben gibt es eine **Übersicht aller Quests** zum Annehmen, Bearbeiten und Löschen. Sie lässt sich nach Wiederholungsart, Work/Fun, Gilde und Zweig filtern, auch kombiniert: Putzen und Turnus ergeben den Putzplan. Nach Gilde gruppiert zeigt sie, wo etwas fehlt; eine Quest mit mehreren Gilden steht dann unter jeder davon. Lässt sich eine Quest gerade nicht annehmen, steht der Grund dabei:

| Grund | Tag dazu |
|---|---|
| liegt schon im Logbuch | – |
| "Erscheint ab" liegt in der Zukunft | dieser Tag |
| Cooldown läuft noch | erster Tag danach (gilt auch "Erscheint ab", zählt der spätere Tag) |
| Turnus-Quest ist gerade nicht auf dem Board | Beginn des nächsten Zeitraums |

**Filtern und sortieren** lässt sich die Übersicht so:

- **Filter:** nach Wiederholungsart, nach Work/Fun und nach Gilde, auch kombiniert. Bei der Gilde wählt man eine ganze Gilde, einen Zweig oder "Ohne Gilde", um noch nicht Zugeordnetes zu finden.
- **Gruppieren nach Gilde:** Auch leere Gilden stehen da, außer es ist schon nach einer Gilde gefiltert. Quests ohne Gilde kommen zuletzt.
- **Sortierung:** nach Anlegedatum, Name oder Rhythmus, jeweils auf- und absteigend. Rhythmus heißt aufsteigend: erst einmalige Quests, dann Cooldown, dann Turnus, die beiden letzten jeweils vom kürzesten zum längsten Abstand.
- **Standard** ist alles, neueste zuerst. Die Auswahl bleibt beim Wechsel der Ansicht erhalten und ist nach einem Neustart der App oder dem Abmelden zurückgesetzt, damit niemand wegen eines alten Filters Quests vermisst.

**Zurück** (Zurück-Geste am Handy oder Taste im Browser) führt aus jeder anderen Ansicht zum Quest Board und von dort aus der App, egal wie oft man vorher gewechselt hat. Bei offenem Dialog schließt es nur den Dialog; Eingaben darin gehen verloren, wie beim Abbrechen.

### Aufbau des Boards

**Linke Seite: feste Quests.** Alle Side Quests mit festem Turnus, die gerade fällig sind, werden vollständig angezeigt (Work und Fun, also auch Rituale).

**Rechte Seite: Pool-Quests.** 6 Slots, einmal beim Tageswechsel gezogen und für den Tag stabil.

- Die Aufteilung auf Work und Fun richtet sich nach der Balance der letzten Tage und berücksichtigt, was auf der festen Seite schon an Work liegt.
- Mindestens 2 Slots pro Seite sind garantiert; die übrigen werden nach Balance verteilt (bei 6 Slots: ausgeglichen 3 Work / 3 Fun, Work-lastig 2 / 4, Fun-lastig 4 / 2).
- Innerhalb einer Seite wird gewichtet zufällig aus allen passenden Quests gezogen; Once und Cooldown landen im selben Topf.
- Hat eine Seite zu wenige Quests, wird mit der anderen aufgefüllt.
- Angenommene Slots werden nicht neu gefüllt. Wird die Quest am selben Tag zurückgelegt, liegt sie wieder dort.
- Neu angelegte Quests füllen sofort freie Slots, solange für den Tag noch nicht alle vergeben sind. So ist das Board auch am ersten Tag nicht leer. Hier zählt die Reihenfolge des Anlegens, nicht die Aufteilung auf Work und Fun.
- Nicht angenommene Angebote gehen am Tagesende still zurück in den Pool.

**Gewichtung Work:**
- Alter bzw. `times_offered` erhöht das Gewicht.
- Eskalierende Quests werden umso häufiger gezogen, je näher das Datum rückt, und in den letzten 3 Tagen davor garantiert angezeigt. Sind das mehr, als Work Slots hat, wächst das Board, statt Fun zu verdrängen.
- Das Gewicht durch `times_offered` ist begrenzt (höchstens dreifach), damit eine lange ignorierte Quest nicht jeden Tag erscheint.

**Gewichtung Fun:**
- Die Fun-Arten werden gemischt (nach viel Rast eher Erkundung).
- `times_offered` wird gezählt, aber nicht angezeigt. In v1 beeinflusst es das Gewicht nicht: Fun soll nicht drängeln.

### Gestaltung

Das Quest Board ist ein **Holzbrett mit angepinnten Zetteln**, ein Aushang für Abenteurer. Die Stimmung ist mittelalterlich, ritterlich und magisch. Das Logbuch ist ein aufgeschlagenes Buch auf demselben Holz.

**Logbuch als Buch:** Es füllt immer den Platz bis zum unteren Fensterrand, egal wie viele Quests darin stehen.
- Auf breiten Bildschirmen liegen "Offen" und "Heute erledigt" nebeneinander und scrollen getrennt, die Seite selbst scrollt nicht. Nur in sehr niedrigen Fenstern scrollt stattdessen die ganze Seite.
- Auf dem Handy liegen die Seiten untereinander. Passt der Inhalt nicht hinein, wächst das Buch und die ganze Seite scrollt.

**Hinweise** stehen auf einem hellen Streifen, überall gleich:
- In den Ansichten liegt er über dem unteren Fensterrand und verschiebt nichts. Am Ende jeder Ansicht ist genug Platz, um auch den letzten Knopf darüber zu scrollen.
- In Dialogen steht er bei den Knöpfen. Hinweise zu einem einzelnen Feld stehen rot am Feld.

**Knöpfe in Dialogen** stehen in einer Reihe unten rechts, auf Handy und Desktop gleich:
- Ganz rechts steht die Hauptaktion, direkt links daneben der Knopf, der den Dialog ohne sie verlässt ("Abbrechen", "Fertig", "Behalten").
- Ist die Hauptaktion noch nicht möglich, ist sie ausgegraut statt versteckt. So springt nichts, und man sieht, worauf der Dialog hinausläuft.
- In die Reihe gehört nur, was speichert oder den Dialog schließt. "Zurück" führt nur einen Schritt zurück und steht deshalb darüber, als Text ohne Rahmen.

**Ein Tipp neben den Dialog** schließt ihn nur, solange nichts verloren geht. Ist etwas eingegeben, gewählt oder geändert, passiert nichts, dann führt der Knopf hinaus. Beim Löschen bedeutet der Tipp daneben "Behalten". Es zählt nur ein Tipp oder Klick, der außerhalb beginnt und endet: Wer Text markiert und dabei über den Rand gerät, schließt nichts.

**Login-Seite:** ein angepinnter Bogen auf dem Holz, darüber der Name der App. Die Begrüßung ist verspielt ("Halt! Wer da?"), Knöpfe und Fehlermeldungen sind sachlich. Sie erscheint anstelle der gewünschten Ansicht, danach geht es dort weiter. Endet die Sitzung, sagt sie das, und auch, wenn dadurch eine Änderung nicht gespeichert wurde. Groß- und Kleinschreibung ist beim Namen egal.

**Heldenbogen:** eine eigene Ansicht über dich. Oben stehen die Gilden mit Rang, Punkten und dem Weg zum nächsten Rang (später auch Heldenlevel und Chronik), darunter die Einstellungen des Profils mit "Abmelden" und "Von allen Geräten abmelden", beides ohne Rückfrage. Auf dem Handy führt ein Symbol oben rechts dorthin.

| Element | Darstellung |
|---|---|
| Work / Fun | Schwert / Laute, dazu das Wort und eine eigene Papierfarbe. Zettel und Knöpfe sind gleich groß, keine Seite wirkt wichtiger. |
| Fun-Art | Lagerfeuer für Rast, Kompass für Erkundung |
| Gilden | Je ein Wappen: Turm (Burgwacht), Schlüssel (Vogtei), Tanne (Waldläufer), Hammer (Kunstschmiede), Mond (Mystikerzirkel), Lindenblatt (Lindenbund) |
| Fester Turnus | Kreispfeile mit Text, z. B. "wöchentlich" |
| Cooldown | Sanduhr mit Text, z. B. "2 Wochen Pause" |
| Main Quest | Rotes Wachssiegel mit Krone; vor der Eskalation nur eine kleine Krone mit "Main ab …" |
| Badges | Gestrichelt umrandeter Text, z. B. "2× übersprungen", nur bei Work |
| Überfällig | Fahne und Text in Siegelrot |
| Abhak-Moment | Braunes Wachssiegel mit Haken wird auf den Eintrag gedrückt, dazu eine kurze Fanfare. Der Ton lässt sich im Logbuch abschalten. |

Kein Symbol und keine Farbe steht allein: Die Bedeutung steht immer auch als Text da (sichtbar oder für Screenreader). Text erreicht den Kontrast nach WCAG AA.

**Grafiken kommen später.** M2 startet mit einfarbigen Flächen und einfachen Symbolen. Holztextur, vergilbtes Papier oder ein gemaltes Siegel müssen sich später einsetzen lassen, ohne die Ansichten umzubauen.

---

## 8. Tageswechsel

### Logischer Tag

- Alle Zeitpunkte werden in **UTC** gespeichert.
- Jeder Nutzer hat eine Zeitzone und einen Tagesbeginn (Default 4:00 Uhr).
- `logischer_tag = (jetzt in Nutzer-Zeitzone − Tagesbeginn).date()` – um 2 Uhr nachts ist also noch "gestern".

### Ablauf

Der Tageswechsel ist **eine Funktion**, die:
- **idempotent** ist (mehrfaches Ausführen richtet keinen Schaden an),
- **nachholen** kann (auch wenn mehrere Tage vergangen sind),
- "jetzt" als **Parameter** bekommt (dadurch in Tests beliebig simulierbar).

Schritte je Nutzer, für jeden verpassten logischen Tag in Reihenfolge:

1. Instanzen mit abgelaufener Lebensspanne → `EXPIRED`.
2. Fällige Turnus-Quests erzeugen neue Instanzen (Main → Logbuch, Side → feste Board-Seite).
3. Cooldown-Main-Quests mit abgelaufenem Cooldown → neue Instanz im Logbuch.
4. Side Quests, deren Eskalationsdatum erreicht ist → Main, Instanz im Logbuch (falls nicht schon angenommen).
5. Quests mit erreichtem `visible_from` werden aktiv.
6. Nicht angenommene Pool-Angebote des Vortags gehen zurück in den Pool.
7. Erledigte Instanzen des Vortags werden festgeschrieben (kein Wiederöffnen mehr).

Danach einmalig, **nur für heute**: Ziehung der Pool-Slots. Zuletzt wird `last_rollover_day` des Nutzers auf heute gesetzt.

Beim Nachholen bekommt jede Instanz den Tag, an dem sie eigentlich erschienen wäre. Fristen laufen also ab diesem Tag, auch wenn man die App erst später öffnet. Beim allerersten Tageswechsel eines Nutzers gibt es nichts nachzuholen.

### Auslöser

- **v1:** "faul" – jede API-Anfrage prüft, ob `last_rollover_day < logischer_tag`, und ruft den Tageswechsel vorher auf.
- **Später** (mit Benachrichtigungen): zusätzlich ein geplanter Job, der dieselbe Funktion aufruft.

### Gleichzeitige Anfragen

Schicken zwei Geräte gleichzeitig die erste Anfrage des Tages, darf der Tageswechsel nicht doppelt laufen. Lösung: eine **Sperre pro Nutzer in PostgreSQL** (transaktionsgebundener Advisory Lock oder `SELECT … FOR UPDATE` auf der Nutzerzeile), danach erneute Prüfung von `last_rollover_day`. Erklärung im Lernleitfaden.

### Zeitzone oder Tagesbeginn ändern

Eine Änderung gilt sofort. Der heutige logische Tag wird dadurch einmal kürzer oder länger, aber er wird weder wiederholt noch übersprungen:

- **Der Tag springt vor** (z. B. Reise nach Osten): Der neue Tag beginnt im Moment der Änderung, der Tageswechsel läuft wie sonst auch. Was vorher erledigt wurde, zählt noch zum alten Tag.
- **Der Tag springt zurück** (z. B. Reise nach Westen): Es bleibt so lange heute, bis nach der neuen Einstellung morgen ist.
- Fristen und Lebensspannen behalten ihren Tag und enden zum neuen Tagesbeginn.

### Offener Punkt für später

Bei langer Abwesenheit sammeln Turnus-Quests viele Skips (z. B. 14 nach zwei Wochen Urlaub). Das beeinflusst nur die Gewichtung, ein **Urlaubsmodus** wäre aber eine sinnvolle Ergänzung.

---

## 9. Balance

### Was zählt

- Alle **erledigten Instanzen** (Main und Side, angenommen, automatisch oder nachgetragen), berechnet aus den Snapshots.
- **Punkte nach Größe:** S = 1, M = 2, L = 3 (bei Bedarf später 1 / 2 / 4).
- **Keine Minuspunkte:** Verfallene und zurückgelegte Quests zählen nicht. Die Balance misst, was getan wurde, nicht was liegen blieb.

### Berechnung

Exponentielles Abklingen statt festem Fenster, damit die Balance sich fließend bewegt und nicht springt, wenn ein Tag aus dem Fenster fällt.

```python
def weight(days_ago: float) -> float:
    return 0.5 ** (days_ago / HALF_LIFE_DAYS)

work = sum(i.points * weight(i.days_ago) for i in done if isinstance(i.side, Work))
fun  = sum(i.points * weight(i.days_ago) for i in done if isinstance(i.side, Fun))

# neutraler Grundwert, damit wenig Daten nicht zu Extremwerten führen
balance = (fun + PRIOR) / (work + fun + 2 * PRIOR)   # Fun-Anteil, 0..1
```

Die Berechnung lässt sich auch direkt als eine SQL-Abfrage über die Snapshots formulieren.

| Stellschraube | Wert v1 | Einstellbar |
|---|---|---|
| Punkte pro Größe | S = 1, M = 2, L = 3 | intern |
| Halbwertszeit | 3 Tage | intern |
| Neutraler Grundwert (`PRIOR`) | 4 Punkte pro Seite, damit eine einzelne M-Quest die Waage nicht kippt | intern |
| Zielwert | 50 % Fun | zunächst intern, später im Profil (sobald es Profileinstellungen gibt, direkt mit aufnehmen) |
| Ausgeglichene Zone | Ziel ± 10 Prozentpunkte, Grenzen eingeschlossen | intern |
| Volle Schale | ab 10 Punkten auf ihrer Seite (abgeklungen) | intern |
| Leere Waage | unter 0,5 Punkten auf beiden Seiten zusammen (abgeklungen) | intern |

Zonen: **ausgeglichen**, **Work-lastig**, **Fun-lastig**. Dazu kommt **leer**, wenn lange nichts erledigt wurde. Alle Bewertungen beziehen sich auf die Abweichung vom Zielwert, nicht von der Mitte.

### Wirkung auf das Board

```python
deficit         = target - balance                   # positiv = zu wenig Fun
fixed_work_load = min(open_fixed_work / total_slots, 1.0)
fun_share       = clamp(0.5 + deficit * K + fixed_work_load * F, 0.0, 1.0)

free_slots = total_slots - 2 * MIN_PER_SIDE
fun_slots  = MIN_PER_SIDE + round(free_slots * fun_share)   # halbe Slots bleiben bei der ausgeglichenen Aufteilung
work_slots = total_slots - fun_slots
```

- `K` = 2,5 (`POOL_BALANCE_EFFECT`): wie stark die Balance durchschlägt. Bei 6 Slots wechselt damit genau dann ein Slot die Seite, wenn die Waage die ausgeglichene Zone verlässt.
- `F` = 0,4 (`POOL_FIXED_WORK_EFFECT`): wie stark offene Work-Quests auf der festen Board-Seite Slots zu Fun verschieben. Gezählt wird ihre Anzahl, nicht ihr Anteil an der festen Seite: Sonst wöge eine einzelne Pflicht so viel wie zehn. Bei 6 Slots und ausgeglichener Waage wechselt ein Slot ab 4 solchen Quests.
- Gerechnet wird mit dem Stand zu Beginn des Tages. Was heute erledigt wird, wirkt erst auf das Angebot von morgen.
- Konstanten werden in der Testphase angepasst.

### Darstellung

- **Ort:** ein schmaler Streifen mit Waage und Satz unter der Überschrift, gleich auf Board und Logbuch. Auf dem Board hilft er beim Auswählen, im Logbuch bewegt sich die Waage beim Abhaken.
- **Waage:** links die Schale mit dem Schwert (Work), rechts die mit der Laute (Fun), die schwerere sinkt. Jede füllt sich mit den Punkten ihrer Seite und leert sich über die Tage wieder. So sieht eine volle Woche anders aus als eine ruhige, auch wenn beide ausgeglichen sind.
- **Texte statt Prozentwerte**, z. B. "Deine Waage neigt sich zur Arbeit. Zeit für etwas Schönes?", ohne Vorwurf. Gleicht das heutige Angebot die Neigung schon aus, erklärt der Text stattdessen das ("Die Taverne hat heute ein paar Angebote mehr."). Kippt die Waage erst im Lauf des Tages, steht das nicht da, denn das Angebot ändert sich erst morgen. Das Backend liefert dafür nur einen Code (z. B. `balance.work_heavy`), das Frontend übersetzt.

### Später

- Buffs und Debuffs abhängig von der Zone (z. B. "Erschöpft", "Ausgeruht").

---

## 10. Belohnungen

### v1

1. **Abhak-Moment:** Animation, Geräusch, Pergament, Siegel, sichtbare Bewegung der Waage. Hier bewusst viel Designzeit investieren – das trägt die App.
2. **Heldenlevel:** aus der Summe aller Punkte, Work und Fun zählen gleich.
   - **Harmonie-Bonus:** Solange die Waage in der ausgeglichenen Zone ist, bringen Quests mehr Erfahrung (z. B. +20 %). Belohnt wird die Balance selbst, nicht nur die Menge. Nur Bonus, nie Abzug.
   - **Level fixieren:** In der Testphase werden Level aus der Historie abgeleitet, damit die Formel angepasst werden kann. **Später werden erreichte Level festgehalten**, damit Formeländerungen niemanden zurückstufen.
3. **Heldenchronik (schlicht):** Liste pro Tag mit der Waage des Tages, später Wochenrückblick. Belohnt durch Erinnerung statt durch Gegenwert.
4. **Titel und Erfolge:** vollständig aus erledigten Instanzen ableitbar. Beispiele:
   - "Erste Erkundung", "10 Rasten", "Hundert Quests"
   - "Waage der Weisen": 7 Tage in Folge ausgeglichen
   - "Bezwinger der Bürokratie": eine eskalierte Main Quest erledigt
   - "Aufgeräumter Geist": 5 Iwann-Quests in einer Woche

### Ränge der Gilden

Jede Gilde sammelt die Punkte ihrer erledigten Quests (Regeln in Abschnitt 3). Daraus ergibt sich der Rang, mit derselben Leiter für alle:

| Rang | Ab Punkten |
|---|---|
| Noch nicht beigetreten | 0 |
| Neu am Tor | 1 |
| In der Lehre | 10 |
| Auf Wanderschaft | 30 |
| In Meisterschaft | 80 |
| Im Rat der Gilde | 200 |
| Legende | 500 |

- Anfangs steigt man schnell auf, später langsamer. Die Schwellen sind einstellbar (`GUILD_MASTER` usw.) und werden in der Testphase angepasst.
- Punkte und Rang werden nicht gespeichert, sondern aus den Snapshots berechnet. "Rückgängig" nimmt sie deshalb von selbst zurück, auch einen Aufstieg. Auch höhere Schwellen können einen Rang senken, Abzüge gibt es sonst nie.
- Ein Aufstieg erscheint als kurze Meldung nach dem Abhaken oder Nachtragen ("Die Burgwacht: Du bist jetzt in der Lehre."), ohne eigene Animation.
- Der Harmonie-Bonus gilt nur für das Heldenlevel, nicht für die Gilden.

### Bewusst nicht

- **Ingame-Währung und Shop:** bringt Konsum-Logik und Entscheidungsaufwand. Falls überhaupt, später; Freischaltungen dann eher über Level und Erfolge statt über Kauf.
- **Verlust-Mechaniken:** kein Levelverlust, kein Abzug, keine zerbrechenden Streaks.
- **Reale Belohnungen:** höchstens später als optionale "Schatzkammer".

### Hinweis

Quest-Inflation (Aufgaben künstlich zerlegen für mehr Punkte) wird durch Gewichtung nach Größe und den Harmonie-Bonus gedämpft.

---

## 11. Startpaket und Onboarding

### Startpaket

- Eine Datei mit Quest-Vorlagen im Repository (z. B. `backend/app/seed/starter_pack.de.yaml`), pro Sprache eine Datei.
- Beim Onboarding wählt man Vorlagen aus, die als **eigene Quests kopiert** werden. Es gibt keine Verknüpfung zur Vorlage, jede Kopie ist frei anpassbar.
- Inhalt: eine Mischung aus Work-Turnus-Quests (z. B. Bad putzen), Iwann-Quests und Fun-Quests beider Arten (Rast und Erkundung), damit Board und Balance vom ersten Tag an funktionieren.

### Onboarding

Das Onboarding besteht selbst aus kleinen Quests, die die App durch Benutzung erklären:

1. Wähle Quests aus dem Startpaket.
2. Lege deine erste eigene Side Quest an (Dialog).
3. Notiere schnell eine Idee (Schnellanlage).
4. Nimm eine Quest vom Board an.
5. Hake sie im Logbuch ab.

Später, wenn es Questreihen gibt, wird daraus eine Tutorial-Questreihe.

---

## 12. Später

- **Level fixieren**
- **Zielwert der Balance im Profil**
- **Buffs und Debuffs** abhängig von der Balance
- **Tages-Mana:** Energie-Check am Morgen, Kapazität für das Logbuch, Hinweis bei Überbuchung
- **Gilden:** eine Figur pro Gilde als Questgeber (z. B. der Vogt), Briefe vernachlässigter Gilden
- **Eigene Gilden oder freie Schlagwörter**, falls die feste Liste im Alltag nicht reicht
- **Events:** Zeitraum mit eigenem Theme und eigenen Quests; einmalige Event-Quests verschwinden am Eventende
- **Questreihen:** Etappen mit Freischaltung, später auch als Weg zu Rangaufstiegen in einer Gilde
- **Zähl-Quests:** "3× diese Woche" als Quest mit Zielanzahl und Zeitfenster
- **Stimmungs-Check** nach Quests für die Reflexion (Rast vs. Erkundung)
- **"Neu würfeln"** der Pool-Slots einmal pro Tag
- **Jahreszeit und Wetter:** Quests nur vorschlagen, wenn sie gerade passen (Federball nicht im Winter)
- **Urlaubsmodus** gegen Skip-Anhäufung bei Abwesenheit
- **Kalender-Anbindung** (nur lesend), um freie Zeiten zu erkennen
- **Soziale Funktionen:** höchstens "sehen, was andere machen" (Level, Titel, Chronik)

## 13. Offene Fachfragen

- Konstanten der Pool-Formel (Testphase)
- Höhe des Harmonie-Bonus und Levelkurve
- Schwellen der Gildenränge (Testphase)
- Ab wann der Hinweis bei lange liegenden Quests erscheint
- Inhalt des Startpakets
- Ob es Fun-Main-Quests (Termin, Ritual) braucht oder ob sie wegfallen (nach dem Testzeitraum entscheiden)
