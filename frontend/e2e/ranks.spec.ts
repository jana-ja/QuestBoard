import type { Page } from '@playwright/test'

import { expect, logbookEntry, quest, test } from './fixtures'

const guild = (page: Page, name: string) => page.getByRole('listitem').filter({ hasText: name })

test('the hero sheet shows the rank in every guild', async ({ page, api }) => {
  await api.hero({
    household: { points: 12, rank: 'apprentice', next: { rank: 'journeyman', at: 30, missing: 18 } },
    body: { points: 1, rank: 'newcomer', next: { rank: 'apprentice', at: 10, missing: 9 } },
    mind: { points: 1234, rank: 'legend', next: null },
  })
  await page.goto('/board')
  await page.getByRole('link', { name: 'Heldenbogen' }).click()
  await expect(page.getByRole('heading', { level: 1, name: 'Heldenbogen' })).toBeVisible()
  await expect(page.getByRole('listitem')).toHaveCount(6)

  const watch = guild(page, 'Die Burgwacht')
  await expect(watch).toContainText('Haushalt')
  await expect(watch).toContainText('In der Lehre')
  await expect(watch).toContainText('12 Punkte · noch 18 bis „Auf Wanderschaft“')
  await expect(watch.getByRole('progressbar', { name: 'Die Burgwacht' })).toHaveAttribute(
    'value',
    '12',
  )
  await expect(guild(page, 'Die Waldläufer')).toContainText('1 Punkt · noch 9')
  await expect(guild(page, 'Der Mystikerzirkel')).toContainText('1.234 Punkte')
  await expect(guild(page, 'Der Mystikerzirkel')).not.toContainText('noch')
  await expect(guild(page, 'Die Vogtei')).toContainText('Noch nicht beigetreten')
  await expect(guild(page, 'Die Vogtei')).not.toContainText('bis')
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(overflow).toBeLessThanOrEqual(0)
})

test('the settings stay usable if the ranks cannot be loaded', async ({ page, api }) => {
  await api.error('hero', 503, 'health.database_unavailable')
  await page.goto('/profile')
  await expect(page.getByText(/Der Server erreicht seine Datenbank/)).toBeVisible()
  await expect(page.getByLabel('Ein neuer Tag beginnt um')).toBeVisible()
})

test('completing tells about a new rank, and undoing says nothing', async ({ page, api }) => {
  const swim = logbookEntry({ name: 'Schwimmen', guilds: ['body', 'community'] })
  await api.logbook({ open: [swim] })
  await api.action(swim.instance_id, 'complete', [
    { guild: 'body', rank: 'apprentice' },
    { guild: 'community', rank: 'newcomer' },
  ])
  await api.action(swim.instance_id, 'reopen')
  await page.goto('/logbook')
  await page.getByRole('button', { name: 'Abhaken' }).click()

  const news = page.getByRole('status')
  await expect(news).toContainText('„Schwimmen“ ist erledigt.')
  await expect(news).toContainText('Die Waldläufer: Du bist jetzt in der Lehre.')
  await expect(news).toContainText('Der Lindenbund: Du bist jetzt neu am Tor.')

  await news.getByRole('button', { name: 'Rückgängig' }).click()
  await expect(news).toBeEmpty()
})

test('logging afterwards tells about a new rank', async ({ page, api }) => {
  await api.board({})
  await api.quests([quest({ name: 'Klettern' })])
  await api.logAfterwards(logbookEntry({ name: 'Klettern', done_on: '2026-12-27' }), [
    { guild: 'body', rank: 'legend' },
  ])
  await page.goto('/board')
  await page.getByRole('button', { name: 'Nachtragen' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByRole('radio', { name: 'Klettern' }).check()
  await dialog.getByRole('button', { name: 'Nachtragen' }).click()
  await expect(page.getByText('Die Waldläufer: Du bist jetzt eine Legende.')).toBeVisible()
})
