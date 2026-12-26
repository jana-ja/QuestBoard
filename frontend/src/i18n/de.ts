import type { ErrorCode, QuestRuleCode } from '../api/client'

// The keys are flat: the dots are only part of the name.
export const texts = {
  'app.name': 'Quest Board',
  'app.title': '{{view}} · Quest Board',

  'nav.label': 'Hauptnavigation',
  'nav.board': 'Quest Board',
  'nav.logbook': 'Logbuch',

  'side.work': 'Work',
  'side.fun': 'Fun',

  'board.loading': 'Neue Quests werden ans Brett gehängt …',
  'board.fixed': 'Regelmäßig',
  'board.pool': 'Heute im Angebot',
  'board.empty': 'Hier hängt gerade nichts.',

  'logbook.loading': 'Das Logbuch wird aufgeschlagen …',
  'logbook.open': 'Offen',
  'logbook.open_empty': 'Nichts offen.',
  'logbook.done': 'Heute erledigt',
  'logbook.done_count_zero': 'Heute noch nichts erledigt.',
  'logbook.done_count_one': '{{count, number}} Quest erledigt',
  'logbook.done_count_other': '{{count, number}} Quests erledigt',
  'logbook.main': 'Main Quest',
  'logbook.due': 'Frist: {{day}}',

  'not_found.title': 'Hier endet der Weg',
  'not_found.text': 'Diese Seite gibt es nicht.',
  'not_found.back': 'Zurück zum Quest Board',

  'problem.title': 'Das hat nicht geklappt',
  'problem.retry': 'Erneut versuchen',
  'problem.connection': 'Der Server ist nicht erreichbar. Prüf deine Internetverbindung und versuch es noch einmal.',
  'problem.unexpected': 'Etwas Unerwartetes ist passiert. Versuch es in ein paar Minuten noch einmal.',
}

// Every code of the API. "satisfies" makes the type check fail if one is missing here.
export const errors = {
  'health.database_unavailable': 'Der Server erreicht seine Datenbank gerade nicht. Versuch es in ein paar Minuten noch einmal.',
  'user.not_set_up': 'Für dieses Quest Board ist noch kein Nutzer eingerichtet.',

  'instance.not_found': 'Diese Quest gibt es nicht mehr.',
  'instance.not_offered': 'Diese Quest hängt nicht mehr am Brett.',
  'instance.not_accepted': 'Diese Quest liegt nicht mehr offen im Logbuch.',
  'instance.not_done': 'Diese Quest ist nicht erledigt.',
  'instance.done_on_another_day': 'Nur heute erledigte Quests lassen sich wieder öffnen.',

  'quest.not_found': 'Diese Quest gibt es nicht mehr.',
  'quest.not_available': 'Diese Quest ist gerade nicht verfügbar.',
  'quest.already_accepted': 'Diese Quest liegt schon im Logbuch.',
  'quest.already_done': 'Diese Quest ist schon erledigt.',
  'quest.already_open': 'Diese Quest ist schon wieder offen.',
  'quest.cannot_return_main': 'Main Quests lassen sich nicht zurücklegen.',
  'quest.deleted': 'Diese Quest wurde gelöscht.',

  'quest.due_date_requires_binding': 'Nur Main Quests haben eine Frist.',
  'quest.due_date_requires_once': 'Nur einmalige Quests haben ein festes Fristdatum.',
  'quest.due_within_requires_always': 'Nur Main Quests haben eine Frist.',
  'quest.from_requires_once': 'Nur einmalige Quests können später zur Main Quest werden.',
  'quest.from_requires_work': 'Nur Work-Quests können später zur Main Quest werden.',
  'quest.fun_cooldown_not_binding': 'Fun mit Pause kann keine Main Quest sein.',
  'quest.lifespan_too_long': 'Eine Quest kann nicht länger verfügbar sein als bis zum nächsten Mal.',
} satisfies Record<ErrorCode | QuestRuleCode, string>
