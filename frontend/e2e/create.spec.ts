import type { Locator, Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, quest, test, TODAY } from './fixtures'

const car = quest({ name: 'Auto waschen', can_accept: false }) // still in its cooldown
const tea = quest({ name: 'Tee trinken', side: { type: 'fun', kind: 'rest' } })
const YESTERDAY = '2026-12-26'
const done = {
  can_return: false,
  completed_at: '2026-12-27T10:00:00Z',
  done_on: TODAY,
  undo: 'reopen' as const,
}

function dialog(page: Page, name: 'Neue Idee' | 'Nachtragen') {
  return page.getByRole('dialog', { name })
}

/** Faster than any finger: both clicks come before the page is drawn again. */
async function twice(button: Locator) {
  await button.evaluate((element: HTMLElement) => {
    element.click()
    element.click()
  })
}

/** Picks what was done, and only then logs it. */
async function log(page: Page, name: string | RegExp) {
  await dialog(page, 'Nachtragen').getByRole('radio', { name, exact: true }).check()
  await saveButton(page).click()
}

const saveButton = (page: Page) =>
  dialog(page, 'Nachtragen').getByRole('button', { name: 'Nachtragen' })

function doneToday(page: Page) {
  return page.locator('section').filter({ has: page.getByRole('heading', { name: 'Heute erledigt' }) })
}

test.beforeEach(async ({ api }) => {
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' })] })
  await api.logbook({})
})

for (const view of ['/board', '/logbook']) {
  test(`one idea after the other, starting from ${view}`, async ({ page, api }) => {
    const created = await api.quests([])
    await page.goto(view)
    await page.getByRole('button', { name: 'Neue Idee' }).click()
    const field = page.getByLabel('Was hast du im Kopf?')
    await expect(field).toBeFocused()

    // Only the keyboard from here on.
    await page.keyboard.type('Keller aufräumen')
    await page.keyboard.press('Enter')
    await expect(dialog(page, 'Neue Idee')).toContainText('„Keller aufräumen“ ist festgehalten.')
    await expect(field).toBeFocused()
    await expect(field).toHaveValue('')

    await page.keyboard.type('Glas wegbringen')
    await dialog(page, 'Neue Idee').getByRole('button', { name: 'Festhalten' }).click()
    await expect(dialog(page, 'Neue Idee')).toContainText('„Glas wegbringen“ ist festgehalten.')
    await expect(field).toBeFocused()
    expect(created).toEqual([
      { name: 'Keller aufräumen', accept: false },
      { name: 'Glas wegbringen', accept: false },
    ])

    await page.getByRole('button', { name: 'Fertig' }).click()
    await expect(dialog(page, 'Neue Idee')).toBeHidden()
    await expect(page.getByRole('button', { name: 'Neue Idee' })).toBeFocused()
  })
}

test('a new idea shows up on the board at once', async ({ page, api }) => {
  await api.quests([])
  await page.goto('/board')
  await expect(page.getByRole('listitem')).toHaveCount(1)
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' }), boardEntry({ name: 'Keller' })] })

  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await page.getByLabel('Was hast du im Kopf?').fill('Keller')
  await page.keyboard.press('Enter')
  await expect(dialog(page, 'Neue Idee')).toContainText('festgehalten')
  await page.keyboard.press('Escape')

  await expect(dialog(page, 'Neue Idee')).toBeHidden()
  await expect(page.getByRole('listitem').filter({ hasText: 'Keller' })).toBeVisible()
})

test('ideas go straight into the logbook until the check mark is removed', async ({ page, api }) => {
  const created = await api.quests([])
  await page.goto('/logbook')
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  const idea = dialog(page, 'Neue Idee')
  const field = page.getByLabel('Was hast du im Kopf?')
  const accept = page.getByRole('checkbox', { name: 'Direkt ins Logbuch' })
  await expect(accept).not.toBeChecked()

  await accept.check()
  await api.logbook({ open: [logbookEntry({ name: 'Keller' })] })
  for (const name of ['Keller', 'Glas']) {
    await field.fill(name)
    await page.keyboard.press('Enter')
    await expect(idea).toContainText(`„${name}“ liegt jetzt im Logbuch.`)
    await expect(accept).toBeChecked()
  }
  await accept.uncheck()
  await expect(idea).toContainText('„Glas“ liegt jetzt im Logbuch.') // still true
  await field.fill('Drachen')
  await page.keyboard.press('Enter')
  await expect(idea).toContainText('„Drachen“ ist festgehalten.')
  expect(created).toEqual([
    { name: 'Keller', accept: true },
    { name: 'Glas', accept: true },
    { name: 'Drachen', accept: false },
  ])

  await accept.check()
  await page.getByRole('button', { name: 'Fertig' }).click()
  await expect(page.getByRole('listitem').filter({ hasText: 'Keller' })).toBeVisible()
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await expect(accept).not.toBeChecked()
})

test('an idea is not lost if saving fails, and an empty one is not sent', async ({ page, api }) => {
  await api.error('quests', 503, 'health.database_unavailable')
  await page.goto('/board')
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  const field = page.getByLabel('Was hast du im Kopf?')
  await field.fill('   ')
  await expect(page.getByRole('button', { name: 'Festhalten' })).toBeDisabled()

  await field.fill('Keller')
  await page.keyboard.press('Enter')
  await expect(dialog(page, 'Neue Idee')).toContainText('Der Server erreicht seine Datenbank')
  await expect(field).toHaveValue('Keller')
})

test('logs an existing quest, even in its cooldown, and takes it back', async ({ page, api }) => {
  await api.quests([car, tea])
  const entry = logbookEntry({ name: 'Auto waschen', ...done })
  const logged = await api.logAfterwards(entry)
  const undone = await api.action(entry.instance_id, 'undo-logging')
  await page.goto('/logbook')
  await expect(page.getByText('Heute noch nichts erledigt.')).toBeVisible()

  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await expect(dialog(page, 'Nachtragen').getByRole('listitem')).toHaveCount(2)
  await page.getByLabel('Was hast du erledigt?').fill('auto')
  await expect(dialog(page, 'Nachtragen').getByRole('listitem')).toHaveCount(1)
  await api.logbook({ done_today: [entry] })
  await log(page, /^Auto waschen/)

  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  await expect(doneToday(page)).toContainText('Auto waschen')
  await expect(page.getByRole('status')).toContainText('„Auto waschen“ ist für gestern nachgetragen.')
  expect(logged).toEqual([{ type: 'existing', done_on: YESTERDAY, quest_id: car.id }])

  await api.logbook({})
  await page.getByRole('button', { name: 'Rückgängig' }).click()
  await expect(page.getByText('Heute noch nichts erledigt.')).toBeVisible()
  await expect(page.getByRole('status')).toHaveText('„Auto waschen“ ist doch nicht nachgetragen.')
  expect(undone()).toBe(1)
})

for (const [button, side] of [
  ['Work', 'work'],
  ['Fun', 'fun'],
] as const) {
  test(`logs something new as ${button}`, async ({ page, api }) => {
    await api.quests([tea])
    const logged = await api.logAfterwards(logbookEntry({ name: 'Eis essen', ...done }))
    await page.goto('/board')
    await expect(page.getByRole('listitem')).toBeVisible()
    await page.getByRole('button', { name: 'Nachtragen' }).click()
    await page.getByLabel('Was hast du erledigt?').fill(' Eis essen ')
    await expect(page.getByText('Keine deiner Quests passt dazu.')).toBeVisible()
    await log(page, button)

    await expect(dialog(page, 'Nachtragen')).toBeHidden()
    await expect(page.getByRole('status')).toContainText('„Eis essen“ ist für gestern nachgetragen.')
    expect(logged).toEqual([
      { type: 'new', done_on: YESTERDAY, quest: { name: 'Eis essen', side: { type: side } } },
    ])
  })
}

test('a double click logs and saves only once', async ({ page, api }) => {
  const created = await api.quests([car])
  const logged = await api.logAfterwards(logbookEntry({ name: 'Auto waschen', ...done }))
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await dialog(page, 'Nachtragen').getByRole('radio', { name: /^Auto waschen/ }).check()
  await twice(saveButton(page))
  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  expect(logged).toHaveLength(1)

  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await page.getByLabel('Was hast du im Kopf?').fill('Keller')
  await twice(page.getByRole('button', { name: 'Festhalten' }))
  await expect(dialog(page, 'Neue Idee')).toContainText('festgehalten')
  expect(created).toHaveLength(1)
})

test('says why logging was refused', async ({ page, api }) => {
  await api.quests([tea])
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await expect(dialog(page, 'Nachtragen').getByRole('listitem')).toHaveCount(1)
  await api.error('log-afterwards', 409, 'quest.already_done')
  await log(page, /^Tee trinken/)

  await expect(dialog(page, 'Nachtragen')).toContainText('Diese Quest ist schon erledigt.')
})

test('there is only one strip of news, about the last action', async ({ page, api }) => {
  await api.quests([tea])
  const entry = logbookEntry({ name: 'Tee trinken', ...done })
  await api.logAfterwards(entry)
  const open = logbookEntry({ name: 'Steuer' })
  await api.logbook({ open: [open] })
  await api.action(open.instance_id, 'complete')
  await page.goto('/logbook')

  await page.getByRole('button', { name: 'Abhaken' }).click()
  await expect(page.getByRole('status')).toContainText('„Steuer“ ist erledigt.')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await log(page, /^Tee trinken/)

  await expect(page.getByRole('button', { name: 'Rückgängig' })).toHaveCount(1)
  await expect(page.getByRole('status')).toContainText('„Tee trinken“ ist für gestern nachgetragen.')
})

test('logs something for a day in the past, and takes it back from the logbook', async ({
  page,
  api,
}) => {
  await api.quests([car])
  const friday = logbookEntry({
    name: 'Auto waschen',
    can_return: false,
    completed_at: '2026-12-26T02:59:59Z',
    done_on: '2026-12-25',
    undo: 'undo_logging',
  })
  const logged = await api.logAfterwards(friday)
  const undone = await api.action(friday.instance_id, 'undo-logging')
  await page.goto('/logbook')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  const day = page.getByLabel('Wann?')
  await expect(day.getByRole('option')).toHaveCount(8)
  await expect(day.locator('option:checked')).toHaveText('Gestern')

  await day.selectOption('Freitag, 25. Dezember')
  await api.logbook({ done_today: [friday] })
  await log(page, /^Auto waschen/)

  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  await expect(page.getByRole('status')).toContainText('ist für Freitag, 25.\u00a0Dezember nachgetragen.')
  await expect(doneToday(page)).toContainText('Erledigt am Freitag, 25. Dezember')
  expect(logged).toEqual([{ type: 'existing', quest_id: car.id, done_on: '2026-12-25' }])

  await api.logbook({})
  await doneToday(page).getByRole('button', { name: 'Rückgängig' }).click()
  await expect(page.getByText('Heute noch nichts erledigt.')).toBeVisible()
  await expect(page.getByRole('status')).toHaveText('„Auto waschen“ ist doch nicht nachgetragen.')
  expect(undone()).toBe(1)
})

test('something new can be logged for today', async ({ page, api }) => {
  await api.quests([])
  const logged = await api.logAfterwards(logbookEntry({ name: 'Eis essen', ...done }))
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await page.getByLabel('Was hast du erledigt?').fill('Eis essen')
  await page.getByLabel('Wann?').selectOption('Heute')
  await log(page, 'Fun')

  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  expect(logged).toEqual([
    { type: 'new', done_on: TODAY, quest: { name: 'Eis essen', side: { type: 'fun' } } },
  ])
})

test('a day that is too long ago is explained at the field', async ({ page, api }) => {
  await api.quests([car])
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  // The dialog was open while the day changed.
  await page.getByLabel('Wann?').selectOption('Sonntag, 20. Dezember')
  await api.answer('log-afterwards', 422, {
    detail: [{ type: 'log.day_out_of_range', loc: ['body', 'done_on'], msg: '' }],
  })
  await log(page, /^Auto waschen/)

  await expect(page.getByLabel('Wann?')).toHaveAccessibleDescription(
    'Nachtragen geht für heute und die 7 Tage davor.',
  )
  await expect(dialog(page, 'Nachtragen')).toBeVisible()
})

test('only one thing can be picked, and only what is in view', async ({ page, api }) => {
  await api.quests([car, tea])
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  const radio = (name: string | RegExp) =>
    dialog(page, 'Nachtragen').getByRole('radio', { name, exact: true })
  const checked = dialog(page, 'Nachtragen').getByRole('radio', { checked: true })
  const field = page.getByLabel('Was hast du erledigt?')

  await expect(field).toBeFocused()
  await expect(radio(/^Auto waschen/)).toBeEnabled()
  await expect(radio('Work')).toBeDisabled()
  await expect(dialog(page, 'Nachtragen')).toContainText('erst Namen eingeben')
  await expect(saveButton(page)).toBeDisabled()

  await radio(/^Auto waschen/).check()
  await expect(saveButton(page)).toBeEnabled()
  await field.fill('auto') // still in the list
  await expect(radio(/^Auto waschen/)).toBeChecked()
  await radio('Fun').check()
  await expect(checked).toHaveCount(1)
  await field.fill('auto putzen') // the new quest just gets another name
  await expect(radio('Fun')).toBeChecked()

  await field.fill('')
  await expect(checked).toHaveCount(0)
  await expect(saveButton(page)).toBeDisabled()

  await radio(/^Auto waschen/).check()
  await field.fill('tee')
  await expect(saveButton(page)).toBeDisabled()
  await field.fill('') // back in the list, but it has to be picked again
  await expect(radio(/^Auto waschen/)).toBeVisible()
  await expect(checked).toHaveCount(0)
})

test('logs with the keyboard alone', async ({ page, api }) => {
  await api.quests([car])
  const logged = await api.logAfterwards(logbookEntry({ name: 'Eis essen', ...done }))
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await expect(dialog(page, 'Nachtragen').getByRole('listitem')).toHaveCount(1)
  await page.keyboard.type('Eis essen')
  await page.keyboard.press('Enter') // nothing is picked yet
  await expect(dialog(page, 'Nachtragen')).toBeVisible()
  expect(logged).toHaveLength(0)

  await page.keyboard.press('Tab')
  await page.keyboard.press('Space')
  await page.keyboard.press('Enter')
  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  expect(logged).toEqual([
    { type: 'new', done_on: YESTERDAY, quest: { name: 'Eis essen', side: { type: 'work' } } },
  ])
})

test('logs nothing as long as the days are not known', async ({ page, api }) => {
  await api.quests([car])
  await api.error('log-afterwards', 503, 'health.database_unavailable')
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await page.getByLabel('Was hast du erledigt?').fill('Eis essen')
  await dialog(page, 'Nachtragen').getByRole('radio', { name: 'Work', exact: true }).check()
  await expect(saveButton(page)).toBeDisabled()

  await expect(dialog(page, 'Nachtragen').getByRole('alert')).toBeVisible({ timeout: 10_000 })
  await api.loggableDays([TODAY, YESTERDAY])
  await dialog(page, 'Nachtragen').getByRole('button', { name: 'Erneut versuchen' }).click()
  await expect(page.getByLabel('Wann?').locator('option:checked')).toHaveText('Gestern')
  await expect(saveButton(page)).toBeEnabled()
})
