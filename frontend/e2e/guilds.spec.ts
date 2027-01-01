import type { Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, quest, test, type Quest } from './fixtures'

const weekly: Quest['recurrence'] = {
  type: 'fixed',
  every: { amount: 1, unit: 'weeks' },
  anchor: '2026-12-20',
  lifespan: null,
}

const bath = quest({
  name: 'Bad putzen',
  recurrence: weekly,
  branches: ['cleaning'],
  guilds: ['household'],
})
const oven = quest({ name: 'Backofen', branches: ['cleaning'], guilds: ['household'] })
const garden = quest({
  name: 'Garten',
  recurrence: weekly,
  branches: ['house_and_yard'],
  guilds: ['household'],
})
const swim = quest({
  name: 'Schwimmen',
  side: { type: 'fun', kind: null },
  branches: ['sport', 'friends'],
  guilds: ['body', 'community'],
})
const parcel = quest({ name: 'Paket' })
const QUESTS = [bath, oven, garden, swim, parcel]

test.beforeEach(async ({ api }) => {
  await api.board({})
  await api.logbook({})
  await api.quests(QUESTS)
})

const names = (page: Page) => page.getByRole('listitem').getByRole('heading')
const pickGuild = (page: Page, option: string) =>
  page.getByLabel('Gilde', { exact: true }).selectOption({ label: option })
const openGuilds = (page: Page) => page.getByText('Gilden (optional)').click()
const row = (page: Page, name: string) => page.getByRole('listitem').filter({ hasText: name })

async function newQuest(page: Page) {
  await page.getByRole('button', { name: 'Neue Quest' }).click()
  for (const answer of ['Pflicht', 'Einmalig', 'Side Quest']) {
    await page.getByRole('button', { name: answer }).click()
  }
}

// --- Choosing -----------------------------------------------------------------

test('a new quest can have branches of several guilds', async ({ page, api }) => {
  const created = await api.quests([])
  await page.goto('/board')
  await newQuest(page)
  await page.getByLabel('Name').fill('Schwimmen')
  await expect(page.getByText('noch keine')).toBeVisible()
  await openGuilds(page)
  await expect(page.getByRole('group', { name: 'Die Waldläufer · Körper' })).toBeVisible()
  for (const branch of ['Sport', 'Kunst', 'Freunde']) {
    await page.getByRole('checkbox', { name: branch }).check()
  }
  await page.getByRole('checkbox', { name: 'Kunst' }).uncheck()
  await expect(page.getByText('Sport, Freunde')).toBeVisible()
  await page.getByRole('button', { name: 'Anlegen', exact: true }).click()

  await expect(page.getByRole('dialog')).toBeHidden()
  expect(created).toEqual([expect.objectContaining({ branches: ['sport', 'friends'] })])
})

test('editing starts with the branches of the quest', async ({ page, api }) => {
  const sent = await api.editQuest(swim)
  await page.goto('/quests')
  await row(page, 'Schwimmen').getByRole('button', { name: 'Bearbeiten' }).click()
  await openGuilds(page)
  await expect(page.getByRole('checkbox', { name: 'Sport' })).toBeChecked()
  await expect(page.getByRole('checkbox', { name: 'Familie' })).not.toBeChecked()
  await page.getByRole('checkbox', { name: 'Freunde' }).uncheck()
  await page.getByRole('button', { name: 'Speichern' }).click()

  await expect(page.getByRole('dialog')).toBeHidden()
  expect(sent).toEqual([expect.objectContaining({ branches: ['sport'] })])
})

test('a quest can be saved even if the guilds cannot be loaded', async ({ page, api }) => {
  await api.error('guilds', 503, 'health.database_unavailable')
  const sent = await api.editQuest(swim)
  await page.goto('/quests')
  await row(page, 'Schwimmen').getByRole('button', { name: 'Bearbeiten' }).click()
  await openGuilds(page)
  await expect(page.getByText(/Der Server erreicht seine Datenbank/)).toBeVisible()
  await page.getByRole('button', { name: 'Speichern' }).click()

  await expect(page.getByRole('dialog')).toBeHidden()
  expect(sent).toEqual([expect.objectContaining({ branches: ['sport', 'friends'] })])
})

test('the quick idea does not ask for guilds', async ({ page }) => {
  await page.goto('/board')
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await expect(page.getByLabel('Was hast du im Kopf?')).toBeVisible()
  await expect(page.getByText('Gilden (optional)')).toHaveCount(0)
})

// --- Showing ------------------------------------------------------------------

test('board, logbook and overview show the guilds', async ({ page, api }) => {
  const guilds: Quest['guilds'] = ['body', 'community']
  await api.board({ pool: [boardEntry({ name: 'Schwimmen', guilds })] })
  await api.logbook({ open: [logbookEntry({ name: 'Schwimmen', guilds })] })
  for (const view of ['board', 'logbook', 'quests']) {
    await page.goto(`/${view}`)
    await expect(row(page, 'Schwimmen')).toContainText('Die Waldläufer')
    await expect(row(page, 'Schwimmen')).toContainText('Der Lindenbund')
  }
})

// --- Filter and groups --------------------------------------------------------

test('filters by guild, by branch, and for quests without a guild', async ({ page }) => {
  await page.goto('/quests')
  await pickGuild(page, 'Die Burgwacht (alles)')
  await expect(names(page)).toHaveText(['Bad putzen', 'Backofen', 'Garten'])
  await pickGuild(page, 'Putzen')
  await expect(names(page)).toHaveText(['Bad putzen', 'Backofen'])
  // The cleaning plan
  await page.getByLabel('Wie oft?').selectOption({ label: 'Feste Zeiten' })
  await expect(names(page)).toHaveText(['Bad putzen'])
  await pickGuild(page, 'Papierkram')
  await page.getByRole('button', { name: 'Alle zeigen' }).click()
  await expect(names(page)).toHaveCount(QUESTS.length)
  await pickGuild(page, 'Ohne Gilde')
  await expect(names(page)).toHaveText(['Paket'])
})

test('groups by guild and shows where something is missing', async ({ page }) => {
  await page.goto('/quests')
  await page.getByLabel('Nach Gilden gruppieren').check()
  const group = (name: string) =>
    page.locator('section').filter({ has: page.getByRole('heading', { name, exact: true }) })

  await expect(page.getByRole('heading', { level: 2 })).toHaveText([
    'Die Burgwacht · Haushalt',
    'Die Vogtei · Ordnung',
    'Die Waldläufer · Körper',
    'Die Kunstschmiede · Schaffen',
    'Der Mystikerzirkel · Geist',
    'Der Lindenbund · Gemeinschaft',
    'Ohne Gilde',
  ])
  await expect(group('Die Burgwacht · Haushalt').getByRole('listitem')).toHaveCount(3)
  await expect(group('Die Vogtei · Ordnung')).toContainText('Hier ist keine Quest dabei.')
  await expect(group('Die Waldläufer · Körper')).toContainText('Schwimmen')
  await expect(group('Der Lindenbund · Gemeinschaft')).toContainText('Schwimmen')
  await expect(group('Ohne Gilde').getByRole('listitem')).toHaveCount(1)

  // With a filter, empty guilds say nothing.
  await pickGuild(page, 'Sport')
  await expect(page.getByRole('heading', { level: 2 })).toHaveText([
    'Die Waldläufer · Körper',
    'Der Lindenbund · Gemeinschaft',
  ])
})

test('fits on a small screen', async ({ page }) => {
  await page.goto('/quests')
  await page.getByLabel('Nach Gilden gruppieren').check()
  const overflow = () =>
    page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(await overflow()).toBeLessThanOrEqual(0)
  await row(page, 'Paket').getByRole('button', { name: 'Bearbeiten' }).click()
  await openGuilds(page)
  await expect(page.getByRole('checkbox', { name: 'Ausmisten und Organisieren' })).toBeVisible()
  const dialog = page.getByRole('dialog')
  expect(await dialog.evaluate((el) => el.scrollWidth - el.clientWidth)).toBe(0)
})
