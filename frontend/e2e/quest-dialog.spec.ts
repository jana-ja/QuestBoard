import type { Page } from '@playwright/test'

import type { Schemas } from '../src/api/client'
import { boardEntry, expect, test, TODAY } from './fixtures'

type Request = Schemas['CreateQuestRequest']

test.beforeEach(async ({ api }) => {
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' })] })
})

function dialog(page: Page) {
  return page.getByRole('dialog', { name: 'Neue Quest' })
}

/** Opens the dialog and answers its questions. */
async function answer(page: Page, ...answers: string[]) {
  await page.goto('/board')
  await expect(page.getByRole('listitem')).toBeVisible()
  await page.getByRole('button', { name: 'Neue Quest' }).click()
  for (const name of answers) {
    await choose(page, name)
  }
}

async function choose(page: Page, name: string) {
  // The accessible name also holds the explanation.
  await dialog(page)
    .getByRole('button')
    .filter({ has: page.getByText(name, { exact: true }) })
    .click()
}

const save = (page: Page) => dialog(page).getByRole('button', { name: 'Anlegen' }).click()

const weeks = (amount: number) => ({ amount, unit: 'weeks' }) as const
const once = { type: 'once' } as const
const weekly = { type: 'fixed', every: weeks(1), anchor: TODAY, lifespan: null } as const
const work = { type: 'work' } as const
const fun = { type: 'fun', kind: null } as const
const side = { type: 'none' } as const
const main = { type: 'always' } as const
const cooldown = { type: 'cooldown', after: weeks(2), due_within: null } as const

interface Kind {
  answers: string[]
  fill?: Record<string, string>
  pick?: string
  expected: Partial<Request>
}

// The table in section 3 of the concept, in the same order.
const kinds: Record<string, Kind> = {
  'Side · Turnus': {
    answers: ['Pflicht', 'Zu festen Zeiten', 'Side Quest'],
    expected: { side: work, recurrence: weekly, binding: side },
  },
  'Main · Turnus': {
    answers: ['Pflicht', 'Zu festen Zeiten', 'Main Quest'],
    fill: { 'Zum ersten Mal am': '2027-01-01', 'Bleibt verfügbar für (optional)': '3' },
    expected: {
      side: work,
      recurrence: { ...weekly, anchor: '2027-01-01', lifespan: { amount: 3, unit: 'days' } },
      binding: main,
    },
  },
  'Side · einmalig': {
    answers: ['Pflicht', 'Einmalig', 'Side Quest'],
    expected: { side: work, recurrence: once, binding: side },
  },
  'Side · wiederkehrend': {
    answers: ['Pflicht', 'Wieder nach einer Pause', 'Side Quest'],
    fill: { Pause: '2' },
    expected: { side: work, recurrence: cooldown, binding: side },
  },
  'Main · wiederkehrend': {
    answers: ['Pflicht', 'Wieder nach einer Pause', 'Main Quest'],
    fill: { Pause: '2', 'Frist (optional)': '10', 'Erscheint ab (optional)': '2027-02-01' },
    expected: {
      side: work,
      recurrence: { ...cooldown, due_within: { amount: 10, unit: 'days' } },
      binding: main,
      visible_from: '2027-02-01',
    },
  },
  'Side → Main · eskalierend': {
    answers: ['Pflicht', 'Einmalig', 'Main Quest ab einem Datum'],
    fill: { 'Wird zur Main Quest am': '2027-05-01', 'Frist (optional)': '2027-07-31' },
    expected: {
      side: work,
      recurrence: once,
      binding: { type: 'from', date: '2027-05-01' },
      due_date: '2027-07-31',
    },
  },
  'Main · einmalig': {
    answers: ['Pflicht', 'Einmalig', 'Main Quest'],
    expected: { side: work, recurrence: once, binding: main },
  },
  'Main · Termin': {
    answers: ['Spaß', 'Einmalig', 'Main Quest'],
    fill: { 'Erscheint ab (optional)': '2027-01-10', 'Frist (optional)': '2027-01-12' },
    expected: {
      side: fun,
      recurrence: once,
      binding: main,
      visible_from: '2027-01-10',
      due_date: '2027-01-12',
    },
  },
  'Side · wiederkehrend, Fun': {
    // No third question: this is never a main quest.
    answers: ['Spaß', 'Wieder nach einer Pause'],
    fill: { Pause: '2' },
    pick: 'Rast',
    expected: { side: { type: 'fun', kind: 'rest' }, recurrence: cooldown, binding: side },
  },
  'Side · einmalig, Fun': {
    answers: ['Spaß', 'Einmalig', 'Side Quest'],
    pick: 'Erkundung',
    expected: { side: { type: 'fun', kind: 'exploration' }, recurrence: once, binding: side },
  },
  'Side · Ritual': {
    answers: ['Spaß', 'Zu festen Zeiten', 'Side Quest'],
    expected: { side: fun, recurrence: weekly, binding: side },
  },
  'Main · Ritual': {
    answers: ['Spaß', 'Zu festen Zeiten', 'Main Quest'],
    expected: { side: fun, recurrence: weekly, binding: main },
  },
}

for (const [kind, { answers, fill = {}, pick, expected }] of Object.entries(kinds)) {
  test(`creates: ${kind}`, async ({ page, api }) => {
    const created = await api.quests([])
    await answer(page, ...answers)
    await page.getByLabel('Name').fill('Quest')
    for (const [label, value] of Object.entries(fill)) {
      await page.getByLabel(label, { exact: true }).fill(value)
    }
    if (pick) {
      await page.getByLabel(pick).check()
    }
    await save(page)

    await expect(dialog(page)).toBeHidden()
    await expect(page.getByRole('status')).toHaveText('„Quest“ ist angelegt.')
    expect(created).toEqual([
      { name: 'Quest', size: 'm', visible_from: null, due_date: null, branches: [], ...expected },
    ])
  })
}

test('a new quest shows up on the board at once', async ({ page, api }) => {
  await api.quests([])
  await answer(page, 'Pflicht', 'Einmalig', 'Side Quest')
  await page.getByLabel('Name').fill('Keller')
  await api.board({ pool: [boardEntry({ name: 'Keller' })] })
  await save(page)
  await expect(page.getByRole('listitem').filter({ hasText: 'Keller' })).toBeVisible()
})

test('going back keeps what was entered, and only sends what fits', async ({ page, api }) => {
  const created = await api.quests([])
  await answer(page, 'Pflicht', 'Einmalig', 'Main Quest ab einem Datum')
  await page.getByLabel('Name').fill('Steuer')
  await page.getByLabel('L', { exact: true }).check()
  await page.getByLabel('Wird zur Main Quest am').fill('2027-05-01')
  await page.getByLabel('Frist (optional)').fill('2027-07-31')

  const back = dialog(page).getByRole('button', { name: 'Zurück', exact: true })
  await back.click()
  await expect(
    dialog(page).getByRole('button', { name: /^Main Quest ab einem Datum/ }),
  ).toHaveAttribute('aria-pressed', 'true')
  await back.click()
  await back.click()
  await expect(dialog(page).getByRole('heading', { name: 'Pflicht oder Spaß?' })).toBeVisible()
  await expect(back).toHaveCount(0)

  await choose(page, 'Pflicht')
  await choose(page, 'Einmalig')
  await choose(page, 'Main Quest ab einem Datum')
  await expect(page.getByLabel('Name')).toHaveValue('Steuer')
  await expect(page.getByLabel('Wird zur Main Quest am')).toHaveValue('2027-05-01')

  await back.click()
  await choose(page, 'Side Quest')
  await expect(page.getByLabel('Wird zur Main Quest am')).toHaveCount(0)
  await save(page)
  await expect(dialog(page)).toBeHidden()
  expect(created).toEqual([
    expect.objectContaining({
      name: 'Steuer',
      size: 'l',
      binding: { type: 'none' },
      due_date: null,
    }),
  ])
})

test('only offers what fits together', async ({ page }) => {
  const answers = dialog(page).locator('button[aria-pressed] strong')
  await answer(page, 'Pflicht', 'Einmalig')
  await expect(answers).toHaveText(['Side Quest', 'Main Quest', 'Main Quest ab einem Datum'])
  await answer(page, 'Pflicht', 'Zu festen Zeiten')
  await expect(answers).toHaveText(['Side Quest', 'Main Quest'])
  await answer(page, 'Spaß', 'Einmalig')
  await expect(answers).toHaveText(['Side Quest', 'Main Quest'])
})

for (const [what, answers, invalid, label, text] of [
  [
    'a missing name',
    ['Pflicht', 'Einmalig', 'Side Quest'],
    { loc: ['body', 'name'], type: 'string_too_short' },
    'Name',
    'Gib der Quest einen Namen.',
  ],
  [
    'a broken rule',
    ['Pflicht', 'Zu festen Zeiten', 'Side Quest'],
    { loc: ['body', 'recurrence', 'fixed'], type: 'quest.lifespan_too_long' },
    'Bleibt verfügbar für (optional)',
    'Eine Quest kann nicht länger verfügbar sein als bis zum nächsten Mal.',
  ],
  [
    'a wrong number',
    ['Spaß', 'Wieder nach einer Pause'],
    { loc: ['body', 'recurrence', 'cooldown', 'after', 'amount'], type: 'greater_than' },
    'Pause',
    'Gib eine ganze Zahl von 1 bis 1000 ein.',
  ],
  [
    'a missing date',
    ['Pflicht', 'Einmalig', 'Main Quest ab einem Datum'],
    { loc: ['body', 'binding', 'from', 'date'], type: 'date_from_datetime_parsing' },
    'Wird zur Main Quest am',
    'Gib ein Datum zwischen 2000 und 2999 ein.',
  ],
  [
    'a deadline before the quest appears',
    ['Spaß', 'Einmalig', 'Main Quest'],
    { loc: ['body'], type: 'quest.due_date_before_visible' },
    'Frist (optional)',
    'Die Frist liegt vor dem Tag, an dem die Quest erscheint.',
  ],
  [
    'a deadline before it is a main quest',
    ['Pflicht', 'Einmalig', 'Main Quest ab einem Datum'],
    { loc: ['body'], type: 'quest.due_date_before_binding' },
    'Frist (optional)',
    'Die Frist liegt vor dem Tag, an dem die Quest zur Main Quest wird.',
  ],
] as const) {
  test(`explains ${what} at the field`, async ({ page, api }) => {
    await api.answer('quests', 422, {
      detail: [{ ...invalid, loc: [...invalid.loc], msg: 'English' }],
    } satisfies Schemas['InvalidQuestResponse'])
    await answer(page, ...answers)
    await save(page)

    const field = page.getByLabel(label, { exact: true })
    await expect(field).toHaveAccessibleDescription(new RegExp(text))
    await expect(field).toHaveAttribute('aria-invalid', 'true')
    await expect(field).toBeFocused()
    await expect(dialog(page).locator('[aria-invalid=true]')).toHaveCount(1)
  })
}

test('nothing is lost if saving fails', async ({ page, api }) => {
  await api.error('quests', 503, 'health.database_unavailable')
  await answer(page, 'Pflicht', 'Einmalig', 'Side Quest')
  await page.getByLabel('Name').fill('Keller')
  await save(page)
  await expect(dialog(page)).toContainText('Der Server erreicht seine Datenbank')
  await expect(page.getByLabel('Name')).toHaveValue('Keller')
})

test('works with the keyboard alone', async ({ page, api }) => {
  const created = await api.quests([])
  await answer(page)
  for (const question of ['Pflicht oder Spaß?', 'Wie oft?', 'Main Quest oder Side Quest?']) {
    await expect(dialog(page).getByRole('heading', { name: question })).toBeFocused()
    await page.keyboard.press('Tab') // the first answer
    await page.keyboard.press('Enter')
  }
  await expect(page.getByLabel('Name')).toBeFocused()
  await page.keyboard.type('Keller')
  await page.keyboard.press('Enter')
  await expect(dialog(page)).toBeHidden()
  await expect(page.getByRole('button', { name: 'Neue Quest' })).toBeFocused()
  expect(created).toHaveLength(1)
})

test('fits on a small screen', async ({ page }) => {
  await answer(page, 'Pflicht', 'Zu festen Zeiten', 'Main Quest')
  const overflow = await dialog(page).evaluate((element) => element.scrollWidth - element.clientWidth)
  expect(overflow).toBeLessThanOrEqual(0)
  const tops = await Promise.all(
    ['Neue Quest', 'Neue Idee', 'Nachtragen'].map(async (name) => {
      const button = page.getByRole('button', { name, includeHidden: true, exact: true })
      return (await button.boundingBox())!.y
    }),
  )
  expect(new Set(tops).size).toBe(1) // all in one row
})
