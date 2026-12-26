import { boardEntry, expect, test } from './fixtures'

const NO_CONNECTION = 'Der Server ist nicht erreichbar.'

test('says that it is loading', async ({ page }) => {
  await page.route('**/api/board', () => {}) // never answers
  await page.goto('/board')
  await expect(
    page.getByRole('status').filter({ hasText: 'Neue Quests werden ans Brett gehängt …' }),
  ).toBeVisible()
})

test('explains that no user is set up', async ({ page, api }) => {
  await api.error('board', 503, 'user.not_set_up')
  await page.goto('/board')
  await expect(page.getByRole('alert')).toContainText('noch kein Nutzer eingerichtet')
})

test('without a connection it can be tried again', async ({ page, api }) => {
  await page.goto('/board') // the fixture lets every request fail
  await expect(page.getByRole('alert')).toContainText(NO_CONNECTION)

  await api.board({ fixed: [boardEntry({ name: 'Bad putzen' })] })
  await page.getByRole('button', { name: 'Erneut versuchen' }).click()
  await expect(page.getByRole('heading', { name: 'Bad putzen' })).toBeVisible()
})

test('a device that is offline is not left waiting', async ({ page, api, context }) => {
  await api.board({})
  await page.goto('/board')
  await expect(page.getByRole('heading', { name: 'Das Brett ist leer.' })).toBeVisible()

  await context.setOffline(true)
  await page.getByRole('link', { name: 'Logbuch', exact: true }).click()
  await expect(page.getByRole('alert')).toContainText(NO_CONNECTION)
})

test('Caddy without the API counts as no connection', async ({ page }) => {
  await page.route('**/api/board', (route) => route.fulfill({ status: 502 }))
  await page.goto('/board')
  await expect(page.getByRole('alert')).toContainText(NO_CONNECTION)
})

for (const [name, status, body] of [
  ['a crash of the API', 500, 'Internal Server Error'],
  ['a code from a newer API', 409, { detail: 'quest.from_the_future' }],
] as const) {
  test(`does not show ${name} as it is`, async ({ page, api }) => {
    await api.answer('board', status, body)
    await page.goto('/board')
    await expect(page.getByRole('alert')).toContainText('Etwas Unerwartetes ist passiert.')
  })
}
