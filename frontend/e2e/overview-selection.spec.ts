import type { Page } from '@playwright/test'

import { expect, quest, test, type Quest } from './fixtures'

type Timespan = Extract<Quest['recurrence'], { type: 'fixed' }>['every']

const fixed = (amount: number, unit: Timespan['unit']): Quest['recurrence'] => ({
  type: 'fixed',
  every: { amount, unit },
  anchor: '2026-12-20',
  lifespan: null,
})
const cooldown = (amount: number, unit: Timespan['unit']): Quest['recurrence'] => ({
  type: 'cooldown',
  after: { amount, unit },
  due_within: null,
})
const fun: Quest['side'] = { type: 'fun', kind: null }

// Newest first, as the API sends them
const QUESTS = [
  quest({ name: 'Zelten', side: fun }),
  quest({ name: 'Backofen', recurrence: fixed(3, 'months') }),
  quest({ name: 'Puzzle', side: fun, recurrence: cooldown(3, 'days') }),
  quest({ name: 'Küche', recurrence: fixed(1, 'days') }),
  quest({ name: 'Ölwechsel', recurrence: cooldown(1, 'years') }),
  quest({ name: 'Bad', recurrence: fixed(1, 'weeks') }),
  quest({ name: 'Spieleabend', side: fun, recurrence: fixed(10, 'days') }),
  quest({ name: 'Keller' }),
]
const NEWEST_FIRST = QUESTS.map(({ name }) => name)

test.beforeEach(async ({ page, api }) => {
  await api.board({})
  await api.logbook({})
  await api.quests(QUESTS)
  await page.goto('/quests')
})

const names = (page: Page) => page.getByRole('listitem').getByRole('heading')
const pick = (page: Page, label: string, option: string) =>
  page.getByLabel(label).selectOption({ label: option })

test('shows everything at first, newest first', async ({ page }) => {
  await expect(names(page)).toHaveText(NEWEST_FIRST)
})

test('filters by how often, and by work and fun', async ({ page }) => {
  await pick(page, 'Wie oft?', 'Einmalig')
  await expect(names(page)).toHaveText(['Zelten', 'Keller'])
  await pick(page, 'Wie oft?', 'Nach Pause')
  await expect(names(page)).toHaveText(['Puzzle', 'Ölwechsel'])
  await pick(page, 'Wie oft?', 'Feste Zeiten')
  await expect(names(page)).toHaveText(['Backofen', 'Küche', 'Bad', 'Spieleabend'])

  await pick(page, 'Work oder Fun?', 'Work')
  await expect(names(page)).toHaveText(['Backofen', 'Küche', 'Bad'])
  await pick(page, 'Wie oft?', 'Alle')
  await pick(page, 'Work oder Fun?', 'Fun')
  await expect(names(page)).toHaveText(['Zelten', 'Puzzle', 'Spieleabend'])
})

for (const [sorting, ascending] of [
  ['Anlegedatum', NEWEST_FIRST.toReversed()],
  ['Name', ['Backofen', 'Bad', 'Keller', 'Küche', 'Ölwechsel', 'Puzzle', 'Spieleabend', 'Zelten']],
  // One-time, then fixed times from short to long, then breaks from short to long
  ['Rhythmus', ['Keller', 'Zelten', 'Küche', 'Bad', 'Spieleabend', 'Backofen', 'Puzzle', 'Ölwechsel']],
] as const) {
  test(`sorts in both directions: ${sorting}`, async ({ page }) => {
    await pick(page, 'Sortieren nach', sorting)
    await pick(page, 'Reihenfolge', 'Aufsteigend')
    await expect(names(page)).toHaveText([...ascending])
    await pick(page, 'Reihenfolge', 'Absteigend')
    await expect(names(page)).toHaveText(ascending.toReversed())
  })
}

test('starts each sorting in its usual direction', async ({ page }) => {
  const direction = page.getByLabel('Reihenfolge').locator('option:checked')
  await expect(direction).toHaveText('Absteigend')
  await pick(page, 'Sortieren nach', 'Rhythmus')
  await expect(direction).toHaveText('Aufsteigend')
  await pick(page, 'Sortieren nach', 'Anlegedatum')
  await expect(names(page)).toHaveText(NEWEST_FIRST)
})

test('leads back to all quests if none fits, and keeps the sorting', async ({ page, api }) => {
  await api.quests(QUESTS.filter(({ side }) => side.type === 'work'))
  await page.reload()
  await pick(page, 'Sortieren nach', 'Name')
  await pick(page, 'Work oder Fun?', 'Fun')
  await expect(page.getByText('Keine deiner Quests passt dazu.')).toBeVisible()
  await expect(names(page)).toHaveCount(0)

  await page.getByRole('button', { name: 'Alle zeigen' }).click()
  await expect(names(page)).toHaveText(['Backofen', 'Bad', 'Keller', 'Küche', 'Ölwechsel'])
})

test('remembers the selection until the app starts again', async ({ page }) => {
  await pick(page, 'Wie oft?', 'Einmalig')
  await pick(page, 'Sortieren nach', 'Name')
  await page.getByRole('link', { name: 'Quest Board', exact: true }).click()
  await expect(page).toHaveTitle('Quest Board')
  await page.getByRole('link', { name: 'Alle Quests' }).click()
  await expect(names(page)).toHaveText(['Keller', 'Zelten'])

  await page.reload()
  await expect(names(page)).toHaveText(NEWEST_FIRST)
})

test('there is nothing to filter without quests', async ({ page, api }) => {
  await api.quests([])
  await page.reload()
  await expect(page.getByRole('heading', { name: 'Du hast noch keine Quests.' })).toBeVisible()
  await expect(page.getByRole('combobox')).toHaveCount(0)
})
