import type { Page } from '@playwright/test'

import { expect, test } from './fixtures'

const zone = (page: Page) => page.getByRole('combobox', { name: 'Zeitzone' })
const dayStart = (page: Page) => page.getByLabel('Ein neuer Tag beginnt um')
const save = (page: Page) => page.getByRole('button', { name: 'Speichern' })
const suggestion = (page: Page) => page.getByText('Dein Gerät ist gerade in der Zeitzone')

test.use({ timezoneId: 'Europe/Berlin' })

test('shows and saves the settings', async ({ page, api }) => {
  const sent = await api.profile()
  await page.goto('/profile')
  await expect(zone(page)).toHaveValue('Europe/Berlin')
  await expect(dayStart(page)).toHaveValue('04:00')
  await expect(suggestion(page)).toHaveCount(0)

  await zone(page).selectOption('America/New York')
  await dayStart(page).fill('05:30')
  await save(page).click()

  await expect(page.getByText('Deine Einstellungen sind gespeichert.')).toBeVisible()
  expect(sent).toEqual([{ time_zone: 'America/New_York', day_start: '05:30' }])
  await page.reload()
  await expect(zone(page)).toHaveValue('America/New_York')
  await expect(dayStart(page)).toHaveValue('05:30')
})

test('the board is read again, it can be another day', async ({ page, api }) => {
  await api.board({})
  await page.goto('/board')
  await expect(page.getByText('Das Brett ist leer.')).toBeVisible()
  await page.getByRole('link', { name: 'Heldenbogen' }).click()
  await dayStart(page).fill('05:00')
  await save(page).click()
  await expect(page.getByText('Deine Einstellungen sind gespeichert.')).toBeVisible()

  const again = page.waitForRequest('**/api/board')
  await page.getByRole('link', { name: 'Quest Board' }).click()
  await again
})

test.describe('on a journey', () => {
  test.use({ timezoneId: 'Asia/Tokyo' })

  test('the time zone of the device is only a suggestion', async ({ page, api }) => {
    const sent = await api.profile()
    await page.goto('/profile')
    await expect(suggestion(page)).toContainText('Asia/Tokyo')
    await expect(zone(page)).toHaveValue('Europe/Berlin')

    await page.getByRole('button', { name: 'Diese auswählen' }).click()
    await expect(zone(page)).toHaveValue('Asia/Tokyo')
    await expect(suggestion(page)).toHaveCount(0)
    expect(sent).toEqual([])

    await save(page).click()
    await expect(page.getByText('Deine Einstellungen sind gespeichert.')).toBeVisible()
    expect(sent).toEqual([{ time_zone: 'Asia/Tokyo', day_start: '04:00' }])
  })
})

for (const [field, type, input, text] of [
  ['day_start', 'profile.invalid_day_start', dayStart, 'Gib eine Uhrzeit zwischen 0:00 und 12:00 Uhr ein.'],
  ['day_start', 'time_parsing', dayStart, 'Gib eine Uhrzeit zwischen 0:00 und 12:00 Uhr ein.'],
  ['time_zone', 'profile.unknown_time_zone', zone, 'Diese Zeitzone kennt Quest Board nicht.'],
] as const) {
  test(`explains at the field what is wrong: ${type}`, async ({ page }) => {
    await page.route('**/api/profile', (route) =>
      route.request().method() === 'PUT'
        ? route.fulfill({
            status: 422,
            json: { detail: [{ loc: ['body', field], msg: '', type }] },
          })
        : route.fallback(),
    )
    await page.goto('/profile')
    await dayStart(page).fill('18:00')
    await save(page).click()

    await expect(input(page)).toHaveAccessibleDescription(new RegExp(text))
    await expect(dayStart(page)).toHaveValue('18:00')

    await dayStart(page).fill('06:00')
    await expect(page.getByText(text)).toHaveCount(0)
  })
}

test('says that there is no connection and keeps the changes', async ({ page }) => {
  await page.route('**/api/profile', (route) =>
    route.request().method() === 'PUT' ? route.abort() : route.fallback(),
  )
  await page.goto('/profile')
  await dayStart(page).fill('06:00')
  await save(page).click()
  await expect(page.getByText('Der Server ist nicht erreichbar.')).toBeVisible()
  await expect(dayStart(page)).toHaveValue('06:00')
})
