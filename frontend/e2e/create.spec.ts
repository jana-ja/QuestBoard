import type { Locator, Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, quest, test } from './fixtures'

const car = quest({ name: 'Auto waschen', can_accept: false }) // still in its cooldown
const tea = quest({ name: 'Tee trinken', side: { type: 'fun', kind: 'rest' } })
const done = { can_return: false, completed_at: '2026-12-27T10:00:00Z' }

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
    expect(created).toEqual([{ name: 'Keller aufräumen' }, { name: 'Glas wegbringen' }])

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
  await dialog(page, 'Nachtragen').getByRole('button', { name: 'Erledigt' }).click()

  await expect(dialog(page, 'Nachtragen')).toBeHidden()
  await expect(doneToday(page)).toContainText('Auto waschen')
  await expect(page.getByRole('status')).toContainText('„Auto waschen“ ist nachgetragen.')
  expect(logged).toEqual([{ type: 'existing', quest_id: car.id }])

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
    await page.getByRole('button', { name: button, exact: true }).click()

    await expect(dialog(page, 'Nachtragen')).toBeHidden()
    await expect(page.getByRole('status')).toContainText('„Eis essen“ ist nachgetragen.')
    expect(logged).toEqual([
      { type: 'new', quest: { name: 'Eis essen', side: { type: side } } },
    ])
  })
}

test('a double click logs and saves only once', async ({ page, api }) => {
  const created = await api.quests([car])
  const logged = await api.logAfterwards(logbookEntry({ name: 'Auto waschen', ...done }))
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await twice(page.getByRole('button', { name: 'Erledigt' }))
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
  await api.error('log-afterwards', 409, 'quest.already_done')
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  await page.getByRole('button', { name: 'Erledigt' }).click()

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
  await page.getByRole('button', { name: 'Erledigt' }).click()

  await expect(page.getByRole('button', { name: 'Rückgängig' })).toHaveCount(1)
  await expect(page.getByRole('status')).toContainText('„Tee trinken“ ist nachgetragen.')
})
