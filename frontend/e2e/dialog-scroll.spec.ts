import type { Page } from '@playwright/test'

import { boardEntry, expect, quest, test } from './fixtures'

/* While a dialog is open, only the dialog scrolls and never the page behind it. */

const scrolled = (page: Page) => page.evaluate(() => window.scrollY)

test.beforeEach(async ({ page, api }) => {
  await api.board({ pool: [boardEntry()] })
  await api.quests(Array.from({ length: 30 }, (_, n) => quest({ name: `Quest ${n}` })))
  await page.goto('/quests')
  await expect(page.getByRole('listitem')).toHaveCount(30)
  await page.evaluate(() => window.scrollTo(0, 400))
})

/** With a finger on a phone and with the wheel on a desktop, like a user does it. */
async function scrollAt(page: Page, x: number, y: number, isMobile: boolean) {
  if (isMobile) {
    const client = await page.context().newCDPSession(page)
    const touch = (type: 'touchStart' | 'touchMove' | 'touchEnd', touchPoints: { x: number; y: number }[]) =>
      client.send('Input.dispatchTouchEvent', { type, touchPoints })
    await touch('touchStart', [{ x, y }])
    for (let moved = 20; moved <= 240; moved += 20) {
      await touch('touchMove', [{ x, y: y - moved }])
    }
    await touch('touchEnd', [])
  } else {
    await page.mouse.move(x, y)
    await page.mouse.wheel(0, 250)
  }
  await page.waitForTimeout(300) // scrolling happens a moment later
}

/** Opens a dialog in the middle of the page. */
async function openDialog(page: Page, button: string) {
  await page.getByRole('button', { name: button }).nth(3).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  return page.getByRole('dialog').getByRole('heading', { level: 2 })
}

test('the page stays where it is', async ({ page, isMobile }) => {
  await openDialog(page, 'Löschen')
  const before = await scrolled(page)
  const { width, height } = page.viewportSize()!

  await scrollAt(page, width / 2, height - 60, isMobile) // next to the dialog
  expect(await scrolled(page)).toBe(before)
  await scrollAt(page, width / 2, 130, isMobile) // on the dialog, that has nothing to scroll
  expect(await scrolled(page)).toBe(before)

  await page.getByRole('button', { name: 'Behalten' }).click()
  await expect(page.getByRole('dialog')).toBeHidden()
  expect(await scrolled(page)).toBe(before)
  await scrollAt(page, width / 2, height - 60, isMobile)
  // The same swipe works again, so the ones above were real.
  await expect.poll(() => scrolled(page)).toBeGreaterThan(before)
})

test('a long dialog scrolls, but not the page after it', async ({ page, isMobile }) => {
  await page.setViewportSize({ width: 360, height: 420 })
  await openDialog(page, 'Bearbeiten')
  const before = await scrolled(page)
  const dialogScrolled = () =>
    page.getByRole('dialog').evaluate((dialog) => [
      dialog.scrollTop,
      dialog.scrollHeight - dialog.clientHeight,
    ])

  await scrollAt(page, 180, 300, isMobile)
  await expect.poll(async () => (await dialogScrolled())[0]).toBeGreaterThan(0)
  for (let swipe = 0; swipe < 5; swipe++) {
    await scrollAt(page, 180, 300, isMobile)
  }
  const [position, end] = await dialogScrolled()
  expect(Math.abs(end - position)).toBeLessThan(2)
  expect(await scrolled(page)).toBe(before)
})
