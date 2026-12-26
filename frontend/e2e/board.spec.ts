import type { Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, test } from './fixtures'

const cellar = boardEntry({ name: 'Keller aufräumen' })
const tea = boardEntry({ name: 'Tee trinken', side: { type: 'fun', kind: 'rest' } })

function part(page: Page, name: 'Regelmäßig' | 'Heute im Angebot') {
  return page.locator('section').filter({ has: page.getByRole('heading', { name }) })
}

function offer(page: Page, name: string) {
  return page.getByRole('listitem').filter({ hasText: name })
}

test('an accepted quest moves to the logbook without loading the page again', async ({
  page,
  api,
}) => {
  await api.board({ pool: [cellar, tea] })
  await api.logbook({})
  const accepted = await api.action(tea.instance_id, 'accept')
  await page.goto('/logbook') // so that an old logbook is already in the cache
  await expect(page.getByText('Dein Logbuch ist noch leer.')).toBeVisible()
  await page.getByRole('link', { name: 'Quest Board', exact: true }).click()
  await expect(offer(page, 'Tee trinken')).toBeVisible()
  let pageLoads = 0
  page.on('load', () => (pageLoads += 1))

  await api.board({ pool: [cellar] })
  await api.logbook({ open: [logbookEntry({ name: 'Tee trinken' })] })
  await offer(page, 'Tee trinken').getByRole('button', { name: 'Annehmen' }).click()

  await expect(offer(page, 'Tee trinken')).toHaveCount(0)
  await expect(offer(page, 'Keller aufräumen')).toBeVisible()
  await expect(page.getByRole('status')).toContainText('„Tee trinken“ liegt jetzt im Logbuch.')
  expect(accepted()).toBe(1)

  await page.getByRole('link', { name: 'Zum Logbuch' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Logbuch' })).toBeVisible()
  await expect(page.getByRole('listitem').filter({ hasText: 'Tee trinken' })).toBeVisible()
  expect(pageLoads).toBe(0)
})

test('shows why accepting was refused and what the server says now', async ({ page, api }) => {
  await api.board({ pool: [tea] })
  await api.error(`instances/${tea.instance_id}/accept`, 409, 'instance.not_offered')
  await page.goto('/board')
  await expect(offer(page, 'Tee trinken')).toBeVisible()

  await api.board({ pool: [cellar] })
  await page.getByRole('button', { name: 'Annehmen' }).click()

  await expect(page.getByRole('status')).toHaveText('Diese Quest hängt nicht mehr am Brett.')
  await expect(offer(page, 'Tee trinken')).toHaveCount(0)
})

test('regular quests come first: on the left, or above on a phone', async ({
  page,
  api,
  isMobile,
}) => {
  await api.board({ fixed: [cellar], pool: [tea] })
  await page.goto('/board')
  await expect(part(page, 'Regelmäßig')).toContainText('Keller aufräumen')
  await expect(part(page, 'Heute im Angebot')).toContainText('Tee trinken')

  const fixed = (await part(page, 'Regelmäßig').boundingBox())!
  const pool = (await part(page, 'Heute im Angebot').boundingBox())!
  if (isMobile) {
    expect(pool.y).toBeGreaterThanOrEqual(fixed.y + fixed.height)
  } else {
    expect(pool.x).toBeGreaterThanOrEqual(fixed.x + fixed.width)
    expect(pool.y).toBe(fixed.y)
  }
})

test('shows a badge only if the API sends a number', async ({ page, api }) => {
  await api.board({
    fixed: [{ ...cellar, times_passed: 2 }, tea],
    pool: [boardEntry({ name: 'Glas wegbringen', times_passed: 5 })],
  })
  await page.goto('/board')
  await expect(offer(page, 'Keller aufräumen')).toContainText('2× übersprungen')
  await expect(offer(page, 'Glas wegbringen')).toContainText('5× angeboten')
  await expect(offer(page, 'Tee trinken')).not.toContainText('×')
})

const every = (amount: number, unit: 'days' | 'weeks' | 'months' | 'years') =>
  ({ type: 'fixed', every: { amount, unit }, anchor: '2026-12-01' }) as const

for (const [text, changes] of [
  ['Main ab 2. Januar', { main_from: '2027-01-02' }],
  ['Nur noch heute', { available_until: '2026-12-27' }],
  ['Noch bis Mittwoch, 30. Dezember', { available_until: '2026-12-30' }],
  ['Größe L', { size: 'l' }],
  ['täglich', { recurrence: every(1, 'days') }],
  ['alle 6 Wochen', { recurrence: every(6, 'weeks') }],
  ['1 Monat Pause', { recurrence: { type: 'cooldown', after: { amount: 1, unit: 'months' } } }],
  ['3 Tage Pause', { recurrence: { type: 'cooldown', after: { amount: 3, unit: 'days' } } }],
] as const) {
  test(`a note says "${text}"`, async ({ page, api }) => {
    await api.board({ fixed: [boardEntry(changes)] })
    await page.goto('/board')
    const note = page.getByRole('listitem')
    await expect(
      note.getByText(text, { exact: true }).or(note.getByRole('img', { name: text })),
    ).toBeVisible()
  })
}

test('an empty board leads to the logbook', async ({ page, api }) => {
  await api.board({})
  await api.logbook({})
  await page.goto('/board')
  await expect(page.getByRole('heading', { name: 'Das Brett ist leer.' })).toBeVisible()
  await page.getByRole('link', { name: 'Zum Logbuch' }).click()
  await expect(page).toHaveURL('/logbook')
})
