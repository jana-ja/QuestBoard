import type { Locator, Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, quest, test, type Quest } from './fixtures'

type Reason = NonNullable<Quest['blocked']>['reason']

const cellar = quest({ name: 'Keller aufräumen' })
const tax = quest({
  name: 'Steuer',
  size: 'l',
  binding: { type: 'from', date: '2027-05-01' },
  visible_from: '2027-01-10',
  due_date: '2027-07-31',
  can_accept: false,
  blocked: { reason: 'postponed', until: '2027-01-10' },
})
const walk = quest({
  name: 'Spaziergang',
  side: { type: 'fun', kind: 'rest' },
  recurrence: {
    type: 'fixed',
    every: { amount: 1, unit: 'weeks' },
    anchor: '2026-12-20',
    lifespan: { amount: 2, unit: 'days' },
  },
  can_accept: false,
  blocked: { reason: 'next_occurrence', until: '2027-01-03' },
})

test.beforeEach(async ({ api }) => {
  await api.board({})
  await api.logbook({})
})

function row(page: Page, name: string) {
  return page.getByRole('listitem').filter({ hasText: name })
}

function button(page: Page, name: string, label: string) {
  return row(page, name).getByRole('button', { name: label })
}

const editor = (page: Page) => page.getByRole('dialog', { name: 'Quest bearbeiten' })
const question = (page: Page) => page.getByRole('dialog', { name: 'Quest löschen?' })
const save = (page: Page) => editor(page).getByRole('button', { name: 'Speichern' }).click()

test('lists all quests with their details', async ({ page, api }) => {
  await api.quests([cellar, tax, walk, quest({ name: 'Miete', is_main: true })])
  await page.goto('/board')
  await page.getByRole('link', { name: 'Alle Quests' }).click()

  await expect(page).toHaveTitle('Alle Quests · Quest Board')
  await expect(page.getByRole('listitem')).toHaveCount(4)
  await expect(row(page, 'Keller')).toContainText('Side Quest')
  await expect(row(page, 'Miete')).toContainText('Main Quest')
  for (const fact of ['Main ab 1. Mai', 'Erscheint ab 10. Januar', 'Frist: 31. Juli']) {
    await expect(row(page, 'Steuer').getByText(fact, { exact: true })).toBeVisible()
  }
  for (const fact of ['Fun', 'Rast', 'wöchentlich']) {
    await expect(row(page, 'Spaziergang').getByText(fact, { exact: true })).toBeVisible()
  }
})

test('says why a quest cannot be accepted', async ({ page, api }) => {
  const blocked = (name: string, reason: Reason, until: string | null) =>
    quest({ name, can_accept: false, blocked: { reason, until } })
  await api.quests([
    cellar,
    blocked('Bad', 'accepted', null),
    blocked('Auto', 'cooldown', '2027-01-04'),
    walk,
    tax,
  ])
  await page.goto('/quests')

  for (const [name, reason] of [
    ['Bad', 'Liegt im Logbuch'],
    ['Auto', 'Wieder da ab 4. Januar'],
    ['Spaziergang', 'Nächstes Mal am 3. Januar'],
    ['Steuer', 'Erscheint ab 10. Januar'],
  ] as const) {
    await expect(row(page, name).getByText(reason, { exact: true })).toBeVisible()
    await expect(button(page, name, 'Annehmen')).toHaveCount(0)
  }
  await expect(row(page, 'Keller').getByText(/Logbuch|ab |am /)).toHaveCount(0)
})

test('accepts only what the API allows', async ({ page, api }) => {
  await api.quests([cellar, tax])
  const accepted = await api.acceptQuest(cellar.id)
  await page.goto('/quests')
  await expect(button(page, 'Keller', 'Annehmen')).toBeVisible()
  await expect(button(page, 'Steuer', 'Annehmen')).toHaveCount(0)

  await api.quests([
    { ...cellar, can_accept: false, blocked: { reason: 'accepted', until: null } },
    tax,
  ])
  await button(page, 'Keller', 'Annehmen').click()
  await expect(page.getByRole('status')).toContainText('„Keller aufräumen“ liegt jetzt im Logbuch.')
  await expect(button(page, 'Keller', 'Annehmen')).toHaveCount(0)
  await expect(row(page, 'Keller')).toContainText('Liegt im Logbuch')
  expect(accepted()).toBe(1)
})

test('editing shows the quest as it is and sends the result', async ({ page, api }) => {
  await api.quests([tax])
  const sent = await api.editQuest(tax)
  await page.goto('/quests')
  await button(page, 'Steuer', 'Bearbeiten').click()

  await expect(page.getByLabel('Name')).toHaveValue('Steuer')
  await expect(page.getByLabel('L', { exact: true })).toBeChecked()
  await expect(page.getByLabel('Einmalig')).toBeChecked()
  await expect(page.getByLabel('Main Quest ab einem Datum')).toBeChecked()
  await expect(page.getByLabel('Wird zur Main Quest am')).toHaveValue('2027-05-01')
  await expect(page.getByLabel('Frist (optional)')).toHaveValue('2027-07-31')
  await expect(page.getByLabel('Erscheint ab (optional)')).toHaveValue('2027-01-10')

  await page.getByLabel('Name').fill('Steuererklärung')
  await page.getByLabel('Frist (optional)').fill('')
  await api.quests([{ ...tax, name: 'Steuererklärung', due_date: null }])
  await save(page)

  await expect(editor(page)).toBeHidden()
  await expect(row(page, 'Steuererklärung')).toBeVisible()
  await expect(page.getByRole('status')).toHaveText('„Steuererklärung“ ist geändert.')
  expect(sent).toEqual([
    {
      name: 'Steuererklärung',
      side: { type: 'work' },
      recurrence: { type: 'once' },
      binding: { type: 'from', date: '2027-05-01' },
      size: 'l',
      visible_from: '2027-01-10',
      due_date: null,
      branches: [],
    },
  ])
})

test('postpones a regular quest and changes nothing else', async ({ page, api }) => {
  await api.quests([walk])
  const sent = await api.editQuest(walk)
  await page.goto('/quests')
  await button(page, 'Spaziergang', 'Bearbeiten').click()
  await page.getByLabel('Erscheint ab (optional)').fill('2027-01-17')
  await save(page)
  await expect(editor(page)).toBeHidden()

  const { name, side, recurrence, binding, size, due_date, branches } = walk
  expect(sent).toEqual([
    { name, side, recurrence, binding, size, due_date, branches, visible_from: '2027-01-17' },
  ])
})

test('becomes another kind of quest', async ({ page, api }) => {
  await api.quests([tax])
  const sent = await api.editQuest(tax)
  await page.goto('/quests')
  await button(page, 'Steuer', 'Bearbeiten').click()

  // Fun never becomes a main quest later on, so this answer is gone.
  await editor(page).getByLabel('Spaß', { exact: true }).check()
  await expect(page.getByLabel('Main Quest ab einem Datum')).toHaveCount(0)
  await expect(page.getByLabel('Side Quest')).toBeChecked()
  await page.getByLabel('Zu festen Zeiten').check()
  await expect(page.getByLabel('Zum ersten Mal am')).toHaveValue('2026-12-27') // today
  await save(page)
  await expect(editor(page)).toBeHidden()
  expect(sent).toEqual([
    expect.objectContaining({
      side: { type: 'fun', kind: null },
      recurrence: {
        type: 'fixed',
        every: { amount: 1, unit: 'weeks' },
        anchor: '2026-12-27',
        lifespan: null,
      },
      binding: { type: 'none' },
      due_date: null,
    }),
  ])
})

test('explains at the field why a change was refused', async ({ page, api }) => {
  await api.quests([walk])
  await api.answer(`quests/${walk.id}`, 422, {
    detail: [{ loc: ['body', 'recurrence', 'fixed'], type: 'quest.lifespan_too_long', msg: '' }],
  })
  await page.goto('/quests')
  await button(page, 'Spaziergang', 'Bearbeiten').click()
  await page.getByLabel('Bleibt verfügbar für (optional)', { exact: true }).fill('9')
  await save(page)
  await expect(page.getByLabel('Bleibt verfügbar für (optional)', { exact: true })).toHaveAccessibleDescription(
    /nicht länger verfügbar/,
  )
})

test('explains at the deadline why a quest cannot be postponed', async ({ page, api }) => {
  await api.quests([tax])
  await api.answer(`quests/${tax.id}`, 422, {
    detail: [{ loc: ['body'], type: 'quest.due_date_before_visible', msg: '' }],
  })
  await page.goto('/quests')
  await button(page, tax.name, 'Bearbeiten').click()
  await page.getByLabel('Erscheint ab (optional)').fill('2027-08-01')
  await save(page)
  await expect(page.getByLabel('Frist (optional)')).toHaveAccessibleDescription(
    /Die Frist liegt vor dem Tag, an dem die Quest erscheint/,
  )
})

test('deletes only after asking', async ({ page, api }) => {
  await api.quests([cellar, tax])
  const deleted = await api.deleteQuest(cellar.id)
  await page.goto('/quests')

  // Enter right away does no harm.
  await button(page, 'Keller', 'Löschen').click()
  await expect(question(page)).toContainText('„Keller aufräumen“ verschwindet endgültig')
  await expect(page.getByRole('button', { name: 'Behalten' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(question(page)).toBeHidden()
  await expect(row(page, 'Keller')).toBeVisible()
  expect(deleted()).toBe(0)

  await button(page, 'Keller', 'Löschen').click()
  await api.quests([tax])
  await page.getByRole('button', { name: 'Endgültig löschen' }).click()
  await expect(question(page)).toBeHidden()
  await expect(row(page, 'Keller')).toHaveCount(0)
  await expect(row(page, 'Steuer')).toBeVisible()
  await expect(page.getByRole('status')).toHaveText('„Keller aufräumen“ ist gelöscht.')
  expect(deleted()).toBe(1)
})

test('says why deleting has failed', async ({ page, api }) => {
  await api.quests([cellar])
  await api.error(`quests/${cellar.id}`, 404, 'quest.not_found')
  await page.goto('/quests')
  await button(page, 'Keller', 'Löschen').click()
  await page.getByRole('button', { name: 'Endgültig löschen' }).click()
  await expect(question(page)).toContainText('Diese Quest gibt es nicht mehr.')
})

test('board and logbook show changes without loading the page again', async ({ page, api }) => {
  await api.quests([cellar])
  await api.editQuest(cellar)
  await api.deleteQuest(cellar.id)
  await api.board({ pool: [boardEntry({ name: 'Keller aufräumen' })] })
  await api.logbook({ open: [logbookEntry({ name: 'Keller aufräumen' })] })
  await page.goto('/logbook') // both are in the cache now
  await expect(row(page, 'Keller')).toBeVisible()
  await page.getByRole('link', { name: 'Quest Board', exact: true }).click()
  await expect(row(page, 'Keller')).toBeVisible()
  let pageLoads = 0
  page.on('load', () => (pageLoads += 1))

  await page.getByRole('link', { name: 'Alle Quests' }).click()
  await button(page, 'Keller', 'Bearbeiten').click()
  await page.getByLabel('Name').fill('Dachboden')
  await api.board({ pool: [boardEntry({ name: 'Dachboden' })] })
  await save(page)
  await expect(editor(page)).toBeHidden()
  await page.getByRole('link', { name: 'Quest Board', exact: true }).click()
  await expect(row(page, 'Dachboden')).toBeVisible()

  await page.getByRole('link', { name: 'Alle Quests' }).click()
  await button(page, 'Keller', 'Löschen').click()
  await api.logbook({})
  await page.getByRole('button', { name: 'Endgültig löschen' }).click()
  await expect(question(page)).toBeHidden()
  await page.getByRole('link', { name: 'Logbuch', exact: true }).click()
  await expect(page.getByText('Dein Logbuch ist noch leer.')).toBeVisible()
  expect(pageLoads).toBe(0)
})

test('without quests it says how to start', async ({ page, api }) => {
  await api.quests([])
  await page.goto('/quests')
  await expect(page.getByRole('heading', { name: 'Du hast noch keine Quests.' })).toBeVisible()
})

test('nothing sticks out on a small screen', async ({ page, api }) => {
  await api.quests([cellar, tax, walk])
  await page.goto('/quests')
  await expect(row(page, 'Steuer')).toBeVisible()
  const overflow = () =>
    page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)
  expect(await overflow()).toBeLessThanOrEqual(0) // less with a visible scrollbar
  // The button to accept, or the reason why there is none, is in one row with the others.
  const top = (element: Locator) =>
    element.evaluate((el) => Math.round(el.getBoundingClientRect().top))
  const reason = row(page, 'Spaziergang').getByText('Nächstes Mal am 3. Januar')
  expect(await top(button(page, 'Keller', 'Annehmen'))).toBe(
    await top(button(page, 'Keller', 'Löschen')),
  )
  expect(await top(reason)).toBe(await top(button(page, 'Spaziergang', 'Löschen')))
  await button(page, 'Steuer', 'Bearbeiten').click()
  expect(await editor(page).evaluate((el) => el.scrollWidth - el.clientWidth)).toBe(0)
})
