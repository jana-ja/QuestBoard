import type { Page } from '@playwright/test'

import { expect, logbookEntry, test, TODAY } from './fixtures'

const tax = logbookEntry({ name: 'Steuer', is_main: true, can_return: false })
const tea = logbookEntry({ name: 'Tee trinken', side: { type: 'fun', kind: 'rest' } })
const teaDone = {
  ...tea,
  can_return: false,
  completed_at: '2026-12-27T10:00:00Z',
  done_on: TODAY,
  undo: 'reopen' as const,
}

function part(page: Page, name: 'Offen' | 'Heute erledigt') {
  return page.locator('section').filter({ has: page.getByRole('heading', { name }) })
}

function quest(page: Page, name: string) {
  return page.getByRole('listitem').filter({ hasText: name })
}

test('completes a quest and takes it back', async ({ page, api }) => {
  await api.logbook({ open: [tax, tea] })
  const completed = await api.action(tea.instance_id, 'complete')
  const reopened = await api.action(tea.instance_id, 'reopen')
  await page.goto('/logbook')
  await expect(part(page, 'Offen').getByRole('listitem')).toHaveCount(2)

  await api.logbook({ open: [tax], done_today: [teaDone] })
  await quest(page, 'Tee trinken').getByRole('button', { name: 'Abhaken' }).click()

  await expect(part(page, 'Heute erledigt')).toContainText('Tee trinken')
  await expect(part(page, 'Offen').getByRole('listitem')).toHaveCount(1)
  await expect(page.getByRole('status')).toContainText('„Tee trinken“ ist erledigt.')
  expect(completed()).toBe(1)

  await api.logbook({ open: [tax, tea] })
  await page.getByRole('button', { name: 'Rückgängig' }).click()

  // The seal can still keep it in "Offen", only the other list shows that the server has answered.
  await expect(part(page, 'Heute erledigt')).not.toContainText('Tee trinken')
  await expect(part(page, 'Offen')).toContainText('Tee trinken')
  // Not toBeEmpty(): that only looks at the text and would miss an empty strip.
  await expect(page.getByRole('status')).toBeHidden()
  expect(reopened()).toBe(1)
})

test('reopening a quest that is done leaves no message', async ({ page, api }) => {
  await api.logbook({ done_today: [teaDone] })
  const reopened = await api.action(tea.instance_id, 'reopen')
  await page.goto('/logbook')
  await expect(part(page, 'Heute erledigt')).toContainText('Tee trinken')

  await api.logbook({ open: [tea] })
  await page.getByRole('button', { name: 'Wieder öffnen' }).click()

  await expect(part(page, 'Offen')).toContainText('Tee trinken')
  await expect(page.getByRole('status')).toBeHidden()
  expect(reopened()).toBe(1)
})

test('the offer to undo goes away, reopening stays', async ({ page, api }) => {
  await page.clock.install()
  await api.logbook({ open: [tea] })
  await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')
  await expect(quest(page, 'Tee trinken')).toBeVisible()

  await api.logbook({ done_today: [teaDone] })
  await page.getByRole('button', { name: 'Abhaken' }).click()
  await expect(page.getByRole('button', { name: 'Rückgängig' })).toBeVisible()

  await page.clock.runFor(10_000)
  await expect(page.getByRole('button', { name: 'Rückgängig' })).toBeHidden()
  await expect(page.getByRole('button', { name: 'Wieder öffnen' })).toBeVisible()
})

test('returns a side quest, a main quest has to stay', async ({ page, api }) => {
  await api.logbook({ open: [tax, tea] })
  const returned = await api.returnQuest(tea.instance_id)
  await page.goto('/logbook')
  await expect(quest(page, 'Steuer')).toContainText('Main Quest')
  await expect(quest(page, 'Tee trinken')).toContainText('Side Quest')
  await expect(quest(page, 'Steuer').getByRole('button', { name: 'Zurücklegen' })).toHaveCount(0)

  await api.logbook({ open: [tax] })
  await quest(page, 'Tee trinken').getByRole('button', { name: 'Zurücklegen' }).click()

  await expect(quest(page, 'Tee trinken')).toHaveCount(0)
  await expect(page.getByRole('status')).toHaveText('„Tee trinken“ ist zurückgelegt.')
  expect(returned()).toBe(1)
})

test('says where a quest is that does not go back on the board', async ({ page, api }) => {
  await api.logbook({ open: [tea] })
  await api.returnQuest(tea.instance_id, 'pool')
  await page.goto('/logbook')

  await page.getByRole('button', { name: 'Zurücklegen' }).click()

  await expect(page.getByRole('status')).toHaveText(
    '„Tee trinken“ ist zurück im Vorrat. Du findest sie unter „Alle Quests“.',
  )
})

test('shows why an action was refused and what the server says now', async ({ page, api }) => {
  await api.logbook({ open: [tea] })
  await api.error(`instances/${tea.instance_id}/return`, 409, 'quest.cannot_return_main')
  await page.goto('/logbook')
  await expect(quest(page, 'Tee trinken')).toContainText('Side Quest')

  // It has become a main quest in the meantime.
  await api.logbook({ open: [{ ...tea, is_main: true, can_return: false }] })
  await page.getByRole('button', { name: 'Zurücklegen' }).click()

  await expect(page.getByRole('status')).toHaveText('Main Quests lassen sich nicht zurücklegen.')
  await expect(quest(page, 'Tee trinken')).toContainText('Main Quest')
})

test('does not pretend that something was completed while offline', async ({
  page,
  api,
  context,
}) => {
  await api.logbook({ open: [tea] })
  await page.goto('/logbook')
  await expect(quest(page, 'Tee trinken')).toBeVisible()

  await context.setOffline(true)
  await page.getByRole('button', { name: 'Abhaken' }).click()

  await expect(page.getByRole('status')).toContainText('Der Server ist nicht erreichbar.')
  await expect(part(page, 'Offen')).toContainText('Tee trinken')
})

test('a double click completes only once', async ({ page, api }) => {
  await api.logbook({ open: [tea] })
  const completed = await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')

  // Both clicks come before the page is drawn again.
  await page.getByRole('button', { name: 'Abhaken' }).evaluate((button: HTMLElement) => {
    button.click()
    button.click()
  })

  await expect(page.getByRole('button', { name: 'Rückgängig' })).toBeVisible()
  expect(completed()).toBe(1)
})

for (const [what, changes, text] of [
  ['overdue for days', { due_date: '2026-12-25', is_overdue: true }, 'Überfällig seit 2 Tagen'],
  ['overdue since yesterday', { due_date: '2026-12-26', is_overdue: true }, 'Überfällig seit gestern'],
  ['due today', { due_date: '2026-12-27' }, 'Frist: heute'],
  ['due tomorrow', { due_date: '2026-12-28' }, 'Frist: morgen'],
  ['due later', { due_date: '2026-12-30' }, 'Frist: Mittwoch, 30. Dezember'],
  ['gone tomorrow', { available_until: '2026-12-27' }, 'Nur noch heute'],
  ['gone later', { available_until: '2026-12-30' }, 'Noch bis Mittwoch, 30. Dezember'],
  ['old', { accepted_on: '2026-12-22' }, 'Seit 5 Tagen im Logbuch'],
  ['from yesterday', { accepted_on: '2026-12-26' }, 'Seit gestern im Logbuch'],
] as const) {
  test(`marks a quest that is ${what}`, async ({ page, api }) => {
    await api.logbook({ open: [logbookEntry(changes)] })
    await page.goto('/logbook')
    await expect(page.getByRole('listitem').getByText(text, { exact: true })).toBeVisible()
  })
}

test('an empty logbook leads to the board', async ({ page, api }) => {
  await api.logbook({})
  await api.board({})
  await page.goto('/logbook')
  await expect(page.getByRole('heading', { name: 'Dein Logbuch ist noch leer.' })).toBeVisible()
  await page.getByRole('link', { name: 'Zum Quest Board' }).click()
  await expect(page).toHaveURL('/board')
})

test('a logbook without open quests says that the day is done', async ({ page, api }) => {
  await api.logbook({ done_today: [teaDone] })
  await page.goto('/logbook')
  await expect(page.getByText('Dein Tag ist geschafft.')).toBeVisible()
})
