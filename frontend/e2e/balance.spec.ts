import { boardEntry, expect, logbookEntry, test } from './fixtures'

const TILTED = 'Deine Waage neigt sich zur Arbeit. Zeit für etwas Schönes?'
const EVEN = 'Deine Waage ist im Gleichgewicht.'

test.beforeEach(async ({ api }) => {
  await api.board({ pool: [boardEntry({ name: 'Tee trinken' })] })
  await api.logbook({})
})

test('board and logbook say how the scales are', async ({ page, api }) => {
  await api.balance({ state: 'balance.work_heavy', tilt: -0.4, work: 1, fun: 0.1 })
  for (const view of ['board', 'logbook']) {
    await page.goto(`/${view}`)
    await expect(page.getByText(TILTED)).toBeVisible()
    await expect(page.getByText('%')).toHaveCount(0)
  }
})

for (const [state, text] of [
  ['balance.fun_heavy', 'Deine Waage neigt sich zum Vergnügen. Wie wäre es mit einer Pflicht?'],
  ['balance.empty', 'Deine Waage ist leer. Die nächste Quest bringt sie in Bewegung.'],
] as const) {
  test(`has words for ${state}`, async ({ page, api }) => {
    await api.balance({ state })
    await page.goto('/board')
    await expect(page.getByText(text)).toBeVisible()
  })
}

for (const [state, text] of [
  ['balance.work_heavy', 'Die Taverne hat heute ein paar Angebote mehr.'],
  ['balance.fun_heavy', 'Heute hängen ein paar Pflichten mehr am Brett.'],
] as const) {
  test(`explains the board if it helps: ${state}`, async ({ page, api }) => {
    await api.balance({ state, board_helps: true })
    await page.goto('/board')
    await expect(page.getByText(text)).toBeVisible()
  })
}

test('the scales move when a quest is completed and when that is undone', async ({ page, api }) => {
  const tax = logbookEntry({ name: 'Steuer' })
  await api.logbook({ open: [tax] })
  await api.action(tax.instance_id, 'complete')
  await api.action(tax.instance_id, 'reopen')
  await page.goto('/logbook')
  await expect(page.getByText(EVEN)).toBeVisible()

  await api.balance({ state: 'balance.work_heavy', tilt: -0.4 })
  await page.getByRole('button', { name: 'Abhaken' }).click()
  await expect(page.getByText(TILTED)).toBeVisible()

  await api.balance()
  await page.getByRole('button', { name: 'Rückgängig' }).click()
  await expect(page.getByText(EVEN)).toBeVisible()
})

test('the board works without the scales', async ({ page, api }) => {
  await api.error('balance', 503, 'health.database_unavailable')
  await page.goto('/board')
  await expect(page.getByText('Deine Waage lässt sich gerade nicht ablesen.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Tee trinken' })).toBeVisible()
})

test('fits on a narrow phone', async ({ page, api }) => {
  await page.setViewportSize({ width: 360, height: 700 })
  await api.balance({ state: 'balance.fun_heavy', tilt: 1, work: 0, fun: 1, board_helps: true })
  await page.goto('/board')
  await expect(page.getByText(/zum Vergnügen/)).toBeVisible()
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
})
