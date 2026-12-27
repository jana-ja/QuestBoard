import type { Locator, Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, quest, test, TODAY } from './fixtures'

/* The logbook as a book, and the message on top of everything. */

const many = (count: number) =>
  Array.from({ length: count }, (_, n) => logbookEntry({ name: `Quest ${n + 1}` }))

const manyDone = (count: number) =>
  Array.from({ length: count }, (_, n) =>
    logbookEntry({
      name: `Erledigt ${n + 1}`,
      can_return: false,
      completed_at: '2026-12-27T10:00:00Z',
      done_on: TODAY,
      undo: 'reopen',
    }),
  )

const section = (page: Page, name: 'Offen' | 'Heute erledigt') => page.getByRole('region', { name })

const book = (page: Page) =>
  page.locator('div').filter({ has: section(page, 'Offen') }).filter({ has: section(page, 'Heute erledigt') }).last()

/** How far the page itself can be scrolled. */
const pageScroll = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollHeight - window.innerHeight)

async function box(locator: Locator) {
  const found = await locator.boundingBox()
  if (!found) {
    throw new Error('not visible')
  }
  return { top: found.y, bottom: found.y + found.height, height: found.height }
}

const status = (page: Page) => page.getByRole('status')

test.describe('on a desktop', () => {
  test.skip(({ isMobile }) => isMobile, 'the pages lie below each other')

  test('the book always has the same size and the page does not scroll', async ({ page, api }) => {
    const sizes = []
    for (const count of [0, 1, 20]) {
      await api.logbook({ open: many(count), done_today: manyDone(count) })
      await page.goto('/logbook')
      await expect(section(page, 'Offen').getByRole('listitem')).toHaveCount(count)
      sizes.push(await box(book(page)))
      expect(await pageScroll(page)).toBe(0)
    }
    expect(sizes[1]).toEqual(sizes[0])
    expect(sizes[2]).toEqual(sizes[0])
    const { height } = page.viewportSize()!
    expect(height - sizes[0].bottom).toBeLessThanOrEqual(24)
    expect(height - sizes[0].bottom).toBeGreaterThan(0)
  })

  test('both pages scroll on their own below their headings', async ({ page, api }) => {
    await api.logbook({ open: many(20), done_today: manyDone(20) })
    await page.goto('/logbook')
    const last = section(page, 'Offen').getByRole('listitem').last()
    await expect(last).not.toBeInViewport()

    await section(page, 'Offen').getByText('Quest 1', { exact: true }).hover()
    await page.mouse.wheel(0, 5000)

    await expect(last).toBeInViewport({ ratio: 1 })
    await expect(section(page, 'Offen').getByRole('heading', { name: 'Offen' })).toBeInViewport({ ratio: 1 })
    await expect(section(page, 'Heute erledigt').getByText('Erledigt 1', { exact: true })).toBeInViewport()
  })

  for (const [name, button] of [
    ['Offen', 'Abhaken'],
    ['Heute erledigt', 'Wieder öffnen'],
  ] as const) {
    test(`"${name}" scrolls with the keyboard`, async ({ page, api }) => {
      await api.logbook({ open: many(20), done_today: manyDone(20) })
      await page.goto('/logbook')
      await section(page, name).getByRole('button', { name: button }).first().focus()

      await page.keyboard.press('End')

      await expect(section(page, name).getByRole('listitem').last()).toBeInViewport({ ratio: 1 })
    })
  }

  test('in a very low window the whole page scrolls instead', async ({ page, api }) => {
    await page.setViewportSize({ width: 1280, height: 400 })
    await api.logbook({ open: many(20) })
    await page.goto('/logbook')
    await expect(section(page, 'Offen').getByRole('listitem')).toHaveCount(20)

    expect(await pageScroll(page)).toBeGreaterThan(500)
  })
})

test.describe('on a phone', () => {
  test.skip(({ isMobile }) => !isMobile, 'the pages lie side by side')

  for (const count of [0, 1]) {
    test(`with ${count} quests the book reaches the bottom without scrolling`, async ({ page, api }) => {
      await api.logbook({ open: many(count) })
      await page.goto('/logbook')
      await expect(section(page, 'Offen').getByRole('listitem')).toHaveCount(count)

      expect(await pageScroll(page)).toBe(0)
      const space = page.viewportSize()!.height - (await box(book(page))).bottom
      expect(space).toBeCloseTo(16, 0)
    })
  }

  test('with many quests the book grows and the page scrolls', async ({ page, api }) => {
    await api.logbook({ open: many(20) })
    await page.goto('/logbook')
    await expect(section(page, 'Offen').getByRole('listitem')).toHaveCount(20)

    expect(await pageScroll(page)).toBeGreaterThan(1000)
    const { bottom } = await box(book(page))
    const last = await box(page.getByText('Heute noch nichts erledigt.'))
    expect(last.bottom).toBeLessThan(bottom)
  })
})

for (const count of [2, 20]) {
  test(`a message moves nothing, with ${count} quests`, async ({ page, api }) => {
    await page.clock.install()
    const open = many(count)
    await api.logbook({ open })
    // Refused: the list stays as it is, so only the message is new.
    await api.error(`instances/${open[0].instance_id}/return`, 409, 'quest.cannot_return_main')
    await page.goto('/logbook')
    await section(page, 'Offen').getByRole('button', { name: 'Zurücklegen' }).nth(1).scrollIntoViewIfNeeded()
    const measure = async () => ({
      scroll: await pageScroll(page),
      position: await page.evaluate(() => window.scrollY),
      book: await box(book(page)),
      entry: await box(section(page, 'Offen').getByRole('listitem').nth(1)),
    })
    const before = await measure()

    await section(page, 'Offen').getByRole('button', { name: 'Zurücklegen' }).first().click()
    await expect(status(page)).toBeVisible()
    expect(await measure()).toEqual(before)
    const { bottom } = await box(status(page))
    expect(bottom).toBeLessThan(page.viewportSize()!.height)

    await page.clock.runFor(10_000)
    await expect(status(page)).toBeHidden()
    expect(await measure()).toEqual(before)
  })
}

test('the last button of every view can be scrolled above a message', async ({ page, api }) => {
  const [offers, entries] = [Array.from({ length: 12 }, () => boardEntry()), many(12)]
  const quests = Array.from({ length: 12 }, () => quest())
  await api.board({ pool: offers })
  await api.logbook({ open: entries, done_today: manyDone(12) })
  await api.quests(quests)
  await api.error(`instances/${offers[0].instance_id}/accept`, 409, 'instance.not_offered')
  await api.error(`instances/${entries[0].instance_id}/return`, 409, 'quest.cannot_return_main')
  await api.error(`quests/${quests[0].id}/accept`, 409, 'quest.not_available')

  for (const [path, first] of [
    ['/board', 'Annehmen'],
    ['/logbook', 'Zurücklegen'],
    ['/quests', 'Annehmen'],
  ]) {
    await page.goto(path)
    await page.getByRole('main').getByRole('button', { name: first }).first().click()
    await expect(status(page)).toBeVisible()

    const button = page.getByRole('main').getByRole('button').last()
    await button.focus()
    await page.keyboard.press('End')

    await expect
      .poll(async () => (await box(button)).bottom - (await box(status(page))).top, { message: path })
      .toBeLessThanOrEqual(0)
  }
})

test('the message stays in its place while the seal is pressed and the quest disappears', async ({
  page,
  api,
}) => {
  const open = many(3)
  await api.logbook({ open })
  await api.action(open[0].instance_id, 'complete')
  await page.goto('/logbook')
  await expect(section(page, 'Offen').getByRole('listitem')).toHaveCount(3)
  await api.logbook({ open: open.slice(1), done_today: manyDone(1) })
  // Every place it ever has, a jump is over too soon to be seen from outside.
  const places = await page.evaluateHandle(() => {
    const seen = new Set<string>()
    const look = () => {
      const strip = document.querySelector('[role=status] > *')?.getBoundingClientRect()
      if (strip) {
        seen.add(`${strip.left} to ${strip.right}, down to ${strip.bottom}`)
      }
      requestAnimationFrame(look)
    }
    look()
    return seen
  })

  await section(page, 'Offen').getByRole('button', { name: 'Abhaken' }).first().click()
  await expect(status(page)).toBeVisible()
  // Not by role: with its seal the quest is already hidden from screen readers.
  await expect(section(page, 'Offen').locator('li')).toHaveCount(3)
  await expect(section(page, 'Offen').locator('li')).toHaveCount(2)

  const { bottom } = await box(status(page))
  expect(page.viewportSize()!.height - bottom).toBeCloseTo(16, 0)
  expect(await places.evaluate((seen) => [...seen])).toHaveLength(1)
})
