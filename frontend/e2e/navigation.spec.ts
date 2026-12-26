import { boardEntry, expect, logbookEntry, test } from './fixtures'

test.beforeEach(async ({ api }) => {
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' })] })
  await api.logbook({
    open: [logbookEntry({ name: 'Steuer', is_main: true, due_date: '2026-12-30' })],
  })
})

test('starts with the board and switches to the logbook and back', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveURL('/board')
  await expect(page).toHaveTitle('Quest Board')
  await expect(page.getByRole('heading', { name: 'Bad putzen' })).toBeVisible()

  await page.getByRole('link', { name: 'Logbuch' }).click()
  await expect(page).toHaveURL('/logbook')
  await expect(page).toHaveTitle('Logbuch · Quest Board')
  await expect(page.getByRole('link', { name: 'Logbuch' })).toHaveAttribute('aria-current', 'page')

  await page.goBack()
  await expect(page.getByRole('heading', { level: 1, name: 'Quest Board' })).toBeVisible()
})

test('a view survives reloading', async ({ page }) => {
  await page.goto('/logbook')
  await page.reload()

  await expect(page.getByRole('heading', { level: 1, name: 'Logbuch' })).toBeVisible()
  await expect(page.getByRole('img', { name: 'Main Quest' })).toBeVisible()
  await expect(page.getByText('Frist: Mittwoch, 30. Dezember')).toBeVisible()
})

test('an unknown address leads back to the board', async ({ page }) => {
  await page.goto('/taverne')
  await expect(page.getByRole('heading', { name: 'Hier endet der Weg' })).toBeVisible()

  await page.getByRole('link', { name: 'Zurück zum Quest Board' }).click()
  await expect(page).toHaveURL('/board')
})

// West of Greenwich, midnight in UTC is still the day before.
test.describe('in another time zone', () => {
  test.use({ timezoneId: 'America/New_York' })

  test('a day stays the same day', async ({ page }) => {
    await page.goto('/logbook')
    await expect(page.getByText('Frist: Mittwoch, 30. Dezember')).toBeVisible()
  })
})
