import type { Page } from '@playwright/test'

import { boardEntry, expect, quest, test } from './fixtures'

/* A tap next to a dialog closes it, but never throws away what was entered. */

const dialog = (page: Page) => page.getByRole('dialog')

test.beforeEach(async ({ page, api }) => {
  await api.board({ pool: [boardEntry()] })
  await api.quests([quest({ name: 'Keller' })])
  await page.goto('/quests')
  await expect(page.getByRole('listitem')).toHaveCount(1)
})

/** At the left edge there is room next to every dialog, also on a phone. */
async function tapOutside(page: Page, isMobile: boolean) {
  await (isMobile ? page.touchscreen.tap(6, 300) : page.mouse.click(6, 300))
}

const DIALOGS: [open: string, enter: ((page: Page) => Promise<unknown>)[]][] = [
  ['Neue Quest', [(page) => dialog(page).getByRole('button', { name: /^Pflicht/ }).click()]],
  [
    'Neue Idee',
    [
      (page) => page.getByLabel('Was hast du im Kopf?').fill('Drachen'),
      (page) => page.getByRole('dialog').getByRole('checkbox').check(),
    ],
  ],
  [
    'Nachtragen',
    [
      (page) => page.getByLabel('Was hast du erledigt?').fill('Eis'),
      (page) => dialog(page).getByRole('radio', { name: /^Keller/ }).check(),
      (page) => page.getByLabel('Wann?').selectOption('Heute'),
    ],
  ],
  ['Bearbeiten', [(page) => page.getByLabel('L', { exact: true }).check()]],
  ['Löschen', []],
]

for (const [open, inputs] of DIALOGS) {
  test(`"${open}" closes as long as nothing was entered`, async ({ page, isMobile }) => {
    await page.getByRole('button', { name: open }).click()
    await expect(dialog(page)).toBeVisible()
    await tapOutside(page, isMobile)
    await expect(dialog(page)).toBeHidden()

    // Like every other way to close it, this leaves nothing behind.
    await expect(page.getByRole('button', { name: open })).toBeFocused()
    await expect
      .poll(() => page.evaluate(() => JSON.stringify(history.state)))
      .not.toContain('isDialog')
    await expect(page.getByRole('listitem')).toHaveCount(1)
  })

  for (const [index, enter] of inputs.entries()) {
    test(`"${open}" stays open with input ${index + 1}`, async ({ page, isMobile }) => {
      await page.getByRole('button', { name: open }).click()
      await enter(page)
      await tapOutside(page, isMobile)
      await page.waitForTimeout(200) // it would close at once
      await expect(dialog(page)).toBeVisible()

      await page.keyboard.press('Escape')
      await expect(dialog(page)).toBeHidden()
    })
  }
}

test('ideas that are saved are not lost, so it closes', async ({ page, isMobile }) => {
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await page.getByRole('dialog').getByRole('checkbox').check()
  await page.getByLabel('Was hast du im Kopf?').fill('Drachen')
  await page.keyboard.press('Enter')
  await expect(dialog(page)).toContainText('„Drachen“ liegt jetzt im Logbuch.')
  await tapOutside(page, isMobile)
  await expect(dialog(page)).toBeHidden()
})

test('dragging over the edge closes nothing, in no direction', async ({ page }) => {
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  const field = (await page.getByLabel('Was hast du im Kopf?').boundingBox())!
  const inside = [field.x + field.width / 2, field.y + field.height / 2] as const
  const outside = [6, 300] as const

  for (const [from, to] of [
    [inside, outside],
    [outside, inside],
  ]) {
    await page.mouse.move(...from)
    await page.mouse.down()
    await page.mouse.move(...to, { steps: 5 })
    await page.mouse.up()
    await page.waitForTimeout(200)
    await expect(dialog(page)).toBeVisible()
  }
})
