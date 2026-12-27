import type { Page } from '@playwright/test'

import { expect, logbookEntry, test, TODAY, type FakeApi } from './fixtures'

const bath = logbookEntry({ name: 'Bad putzen' })
const tea = logbookEntry({ name: 'Tee trinken', side: { type: 'fun', kind: 'rest' } })
const walk = logbookEntry({ name: 'Spaziergang' })
const teaDone = {
  ...tea,
  can_return: false,
  completed_at: '2026-12-27T10:00:00Z',
  done_on: TODAY,
  undo: 'reopen' as const,
}

test.beforeEach(async ({ page, api }) => {
  // Counts the tones, nobody can hear them here.
  await page.addInitScript(() => {
    Object.assign(window, { tones: 0 })
    window.OscillatorNode.prototype.start = () => {
      ;(window as unknown as { tones: number }).tones += 1
    }
    window.OscillatorNode.prototype.stop = () => undefined // it was never started
  })
  await api.logbook({ open: [bath, tea, walk] })
})

const tones = (page: Page) =>
  page.evaluate(() => (window as unknown as { tones: number }).tones)

/** The quest that shows the seal. Screen readers skip it, so it has no role. */
const sealed = (page: Page) => page.locator('li[aria-hidden=true]')

const soundSwitch = (page: Page) => page.getByRole('switch', { name: 'Ton' })

const done = (page: Page) => page.getByRole('button', { name: 'Rückgängig' })

async function complete(page: Page, api: FakeApi) {
  await api.logbook({ open: [bath, walk], done_today: [teaDone] })
  await page
    .getByRole('listitem')
    .filter({ hasText: 'Tee trinken' })
    .getByRole('button', { name: 'Abhaken' })
    .click()
}

/** Makes the seal stay, so there is time to look at it. */
const slowDown = (page: Page) =>
  page.addStyleTag({ content: '* { animation-duration: 60s !important }' })

test('a completed quest gets a seal at its place and is then gone', async ({ page, api }) => {
  const calls = await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')
  await slowDown(page)
  await complete(page, api)

  await expect(sealed(page)).toContainText('Tee trinken')
  await expect(page.locator('section').first().locator('li')).toContainText([
    'Bad putzen',
    'Tee trinken',
    'Spaziergang',
  ])
  await expect(done(page)).toBeVisible()
  // The rest of the logbook does not wait for the seal.
  await expect(page.getByRole('button', { name: 'Wieder öffnen' })).toBeVisible()
  await expect(page.getByRole('button', { name: 'Abhaken' })).toHaveCount(2)

  await sealed(page).evaluate((row) =>
    row.getAnimations({ subtree: true }).forEach((animation) => animation.finish()),
  )
  await expect(sealed(page)).toHaveCount(0)
  expect(calls()).toBe(1)
})

test('it can be undone while the seal is still there', async ({ page, api }) => {
  await api.action(tea.instance_id, 'complete')
  await api.action(tea.instance_id, 'reopen')
  await page.goto('/logbook')
  await slowDown(page)
  await complete(page, api)
  await expect(sealed(page)).toHaveCount(1)

  await api.logbook({ open: [bath, tea, walk] })
  await done(page).click()

  await expect(sealed(page)).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Abhaken' })).toHaveCount(3)
})

test('the last quest is sealed before the day is done', async ({ page, api }) => {
  await api.logbook({ open: [tea] })
  await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')
  await expect(page.getByRole('button', { name: 'Abhaken' })).toBeVisible()
  await api.logbook({ done_today: [teaDone] })
  await page.getByRole('button', { name: 'Abhaken' }).click()
  await expect(page.getByText('Alles abgehakt!')).toBeVisible()
  await expect(sealed(page)).toHaveCount(0)
})

test('no seal and no fanfare if it did not work', async ({ page, api }) => {
  await api.error(`instances/${tea.instance_id}/complete`, 409, 'instance.not_accepted')
  await page.goto('/logbook')
  await slowDown(page)
  await complete(page, api)
  await expect(page.getByRole('status')).not.toBeEmpty()
  await expect(sealed(page)).toHaveCount(0)
  expect(await tones(page)).toBe(0)
})

test('returning a quest is no reason to celebrate', async ({ page, api }) => {
  await api.returnQuest(tea.instance_id)
  await page.goto('/logbook')
  await slowDown(page)
  await page.getByRole('button', { name: 'Zurücklegen' }).nth(1).click()
  await expect(page.getByRole('status')).toContainText('zurückgelegt')
  await expect(sealed(page)).toHaveCount(0)
  expect(await tones(page)).toBe(0)
})

test('plays the fanfare', async ({ page, api }) => {
  await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')
  await expect(soundSwitch(page)).toBeChecked()
  await complete(page, api)
  await expect.poll(() => tones(page)).toBe(9) // three notes, three horns
})

test('the sound can be turned off and stays off', async ({ page, api }) => {
  await api.action(tea.instance_id, 'complete')
  await page.goto('/logbook')
  await soundSwitch(page).click()
  await expect(soundSwitch(page)).not.toBeChecked()

  await page.reload()
  await expect(soundSwitch(page)).not.toBeChecked()
  await complete(page, api)
  await expect(done(page)).toBeVisible()
  expect(await tones(page)).toBe(0)

  await soundSwitch(page).click()
  await page.reload()
  await expect(soundSwitch(page)).toBeChecked()
})

for (const [reducedMotion, grows] of [
  ['no-preference', true],
  ['reduce', false],
] as const) {
  test(`the seal with reduced motion set to ${reducedMotion}`, async ({ page, api }) => {
    await page.emulateMedia({ reducedMotion })
    await api.action(tea.instance_id, 'complete')
    await page.goto('/logbook')
    await slowDown(page)
    await complete(page, api)
    await expect(sealed(page)).toHaveCount(1)
    const steps = await sealed(page).evaluate((row) =>
      row
        .getAnimations({ subtree: true })
        .flatMap((animation) => (animation.effect as KeyframeEffect).getKeyframes())
        .map((step) => String(step.transform)),
    )
    expect(steps.length).toBeGreaterThan(0)
    expect(steps.some((step) => step.includes('scale'))).toBe(grows)
  })
}
