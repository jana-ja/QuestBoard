import type { Page } from '@playwright/test'

import { boardEntry, expect, quest, test } from './fixtures'

/* What happened in a dialog stands on the same strip as everywhere else. */

const keller = quest({ name: 'Keller' })
const STRIP = 'rgb(255, 250, 240)'
const OFFLINE = 'Der Server ist nicht erreichbar.'

test.beforeEach(async ({ page, api }) => {
  await api.board({ pool: [boardEntry()] })
  await api.quests([keller])
  await page.goto('/quests')
  await expect(page.getByRole('listitem')).toHaveCount(1)
})

const dialog = (page: Page) => page.getByRole('dialog')

/** From now on no request gets through. setOffline would not stop the answers of FakeApi. */
const disconnect = (page: Page) => page.route('**/api/**', (route) => route.abort())

/** The strip with this text inside of the live region of the dialog. */
async function expectStrip(page: Page, text: string) {
  const strip = dialog(page).getByRole('status').locator('> *').filter({ hasText: text })
  await expect(strip).toHaveCSS('background-color', STRIP)
  await expect(strip).toBeInViewport({ ratio: 0.99 }) // positions are fractions of pixels
}

const DIALOGS: [string, (page: Page) => Promise<void>, (page: Page) => Promise<void>][] = [
  [
    'Neue Quest',
    async (page) => {
      await page.getByRole('button', { name: 'Neue Quest' }).click()
      await dialog(page).getByRole('button', { name: /^Pflicht/ }).click()
      await dialog(page).getByRole('button', { name: /^Zu festen Zeiten/ }).click()
      await dialog(page).getByRole('button', { name: /^Main Quest/ }).click()
      await page.getByLabel('Name').fill('Miete')
      await disconnect(page)
      await dialog(page).getByRole('button', { name: 'Anlegen' }).click()
    },
    (page) => expect(page.getByLabel('Name')).toHaveValue('Miete'),
  ],
  [
    'Quest bearbeiten',
    async (page) => {
      await page.getByRole('button', { name: 'Bearbeiten' }).click()
      await page.getByLabel('Name').fill('Dachboden')
      await disconnect(page)
      await dialog(page).getByRole('button', { name: 'Speichern' }).click()
    },
    (page) => expect(page.getByLabel('Name')).toHaveValue('Dachboden'),
  ],
  [
    'Neue Idee',
    async (page) => {
      await page.getByRole('button', { name: 'Neue Idee' }).click()
      await page.getByLabel('Was hast du im Kopf?').fill('Drachen')
      await disconnect(page)
      await dialog(page).getByRole('button', { name: 'Festhalten' }).click()
    },
    (page) => expect(page.getByLabel('Was hast du im Kopf?')).toHaveValue('Drachen'),
  ],
  [
    'Nachtragen',
    async (page) => {
      await page.getByRole('button', { name: 'Nachtragen' }).click()
      await page.getByLabel('Was hast du erledigt?').fill('Kel')
      await page.getByLabel('Wann?').selectOption('Heute')
      await disconnect(page)
      await dialog(page).getByRole('radio', { name: /^Keller/ }).check()
      await dialog(page).getByRole('button', { name: 'Nachtragen' }).click()
    },
    async (page) => {
      await expect(page.getByLabel('Was hast du erledigt?')).toHaveValue('Kel')
      await expect(page.getByLabel('Wann?')).toHaveValue('2026-12-27')
    },
  ],
  [
    'Quest löschen?',
    async (page) => {
      await page.getByRole('button', { name: 'Löschen' }).click()
      await disconnect(page)
      await dialog(page).getByRole('button', { name: 'Endgültig löschen' }).click()
    },
    (page) => expect(dialog(page)).toContainText('„Keller“ verschwindet endgültig'),
  ],
]

for (const [name, submit, expectInput] of DIALOGS) {
  test(`"${name}" shows on a strip that the server cannot be reached`, async ({ page }) => {
    await submit(page)

    await expect(page.getByRole('dialog', { name })).toBeVisible()
    await expectStrip(page, OFFLINE)
    // To try again right away.
    await expect(dialog(page).getByRole('button').last()).toBeInViewport({ ratio: 0.99 })
    await expectInput(page)
  })
}

test('an idea is confirmed on a strip, and before that there is none', async ({ page }) => {
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await expect(dialog(page).getByRole('status')).toBeAttached()
  await expect(dialog(page).getByRole('status')).toBeHidden()

  await page.getByLabel('Was hast du im Kopf?').fill('Drachen')
  await page.keyboard.press('Enter')

  await expectStrip(page, '„Drachen“ ist festgehalten.')
})
