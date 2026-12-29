import type { Locator, Page } from '@playwright/test'

import { boardEntry, expect, quest, test } from './fixtures'

test.beforeEach(async ({ page, api }) => {
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' })] })
  await api.quests([quest({ name: 'Keller' })])
  await page.setViewportSize({ width: 360, height: 740 }) // the smallest one we support
})

async function boxOf(dialog: Locator, name: string) {
  return (await dialog.getByRole('button', { name, exact: true }).boundingBox())!
}

/** Both in one row at the right edge, the main thing to do comes last. */
async function expectRow(dialog: Locator, leave: string, main: string) {
  await expect(dialog.getByRole('button', { name: main, exact: true })).toBeVisible()
  const [left, right, paper] = await Promise.all([
    boxOf(dialog, leave),
    boxOf(dialog, main),
    dialog.boundingBox(),
  ])
  expect(left.y).toBe(right.y)
  expect(left.x + left.width).toBeLessThan(right.x)
  expect(paper!.x + paper!.width - (right.x + right.width)).toBeLessThan(20)
}

async function openWizard(page: Page) {
  await page.goto('/board')
  await page.getByRole('button', { name: 'Neue Quest' }).click()
  return page.getByRole('dialog', { name: 'Neue Quest' })
}

test('creating a quest: the goal is in sight, and nothing moves sideways', async ({ page }) => {
  const dialog = await openWizard(page)
  const create = dialog.getByRole('button', { name: 'Anlegen' })
  const back = dialog.getByRole('button', { name: 'Zurück', exact: true })
  const { x } = await boxOf(dialog, 'Abbrechen')

  await expect(back).toHaveCount(0)
  for (const answer of [/^Pflicht/, /^Einmalig/, /^Side Quest/]) {
    await expect(create).toBeDisabled()
    await expectRow(dialog, 'Abbrechen', 'Anlegen')
    expect((await boxOf(dialog, 'Abbrechen')).x).toBe(x)
    await dialog.getByRole('button', { name: answer }).click()
    await expect(back).toBeVisible()
  }

  await expect(create).toBeEnabled()
  await expectRow(dialog, 'Abbrechen', 'Anlegen')
  expect((await boxOf(dialog, 'Abbrechen')).x).toBe(x)
  // Going back is not part of the row.
  const { y, height } = await boxOf(dialog, 'Zurück')
  expect(y + height).toBeLessThanOrEqual((await boxOf(dialog, 'Abbrechen')).y)
})

test('writing down an idea', async ({ page }) => {
  await page.goto('/board')
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await expectRow(page.getByRole('dialog', { name: 'Neue Idee' }), 'Fertig', 'Festhalten')
})

test('logging: nothing moves while typing', async ({ page }) => {
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  const dialog = page.getByRole('dialog', { name: 'Nachtragen' })
  await expect(dialog.getByRole('listitem')).toHaveCount(1)
  await expectRow(dialog, 'Abbrechen', 'Nachtragen')
  const { y } = await boxOf(dialog, 'Nachtragen')

  for (const text of ['Kel', 'Ein ziemlich langer Name, der nicht in die Zeile passt']) {
    await page.getByLabel('Was hast du erledigt?').fill(text)
    await expect(dialog).toContainText(`„${text}“`)
    expect((await boxOf(dialog, 'Nachtragen')).y).toBe(y)
  }
})

for (const [open, title, leave, main] of [
  ['Bearbeiten', 'Quest bearbeiten', 'Abbrechen', 'Speichern'],
  ['Löschen', 'Quest löschen?', 'Behalten', 'Endgültig löschen'],
] as const) {
  test(`${title}`, async ({ page }) => {
    await page.goto('/quests')
    await page.getByRole('button', { name: open }).click()
    await expectRow(page.getByRole('dialog', { name: title }), leave, main)
  })
}
