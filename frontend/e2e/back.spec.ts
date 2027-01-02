import type { Page } from '@playwright/test'

import { boardEntry, expect, PASSWORD, quest, test, USERNAME } from './fixtures'

/*
 * What "back" does: the button of the browser, and the gesture in the installed app. The
 * tests come from another page, so that they can see when somebody leaves the app.
 */
const OUTSIDE = 'data:text/html,<title>Outside</title>'

const goTo = (page: Page, view: string) =>
  page.getByRole('navigation').getByRole('link', { name: view, exact: true }).click()
const title = (page: Page, name: string) => page.getByRole('heading', { level: 1, name })
const dialog = (page: Page) => page.getByRole('dialog')

test.beforeEach(async ({ page, api }) => {
  await api.board({})
  await api.logbook({})
  await api.quests([quest({ name: 'Bad putzen' })])
  await page.goto(OUTSIDE)
})

async function leavesTheApp(page: Page) {
  await page.goBack()
  await expect(page).toHaveTitle('Outside')
}

async function hasNoLeftoverEntry(page: Page) {
  const state = () => page.evaluate(() => JSON.stringify(history.state))
  await expect.poll(state).not.toContain('isDialog')
}

test('leads to the board first, however many views one has seen', async ({ page }) => {
  await page.goto('/')
  for (const view of ['Logbuch', 'Alle Quests', 'Heldenbogen', 'Logbuch', 'Alle Quests']) {
    await goTo(page, view)
    await expect(title(page, view)).toBeVisible()
  }
  await page.goBack()
  await expect(title(page, 'Quest Board')).toBeVisible()
  await leavesTheApp(page)
})

test('leaves the app from the board, also after coming back to it', async ({ page }) => {
  await page.goto('/')
  for (const view of ['Logbuch', 'Quest Board', 'Alle Quests', 'Quest Board']) {
    await goTo(page, view)
    await expect(title(page, view)).toBeVisible()
  }
  await leavesTheApp(page)
})

test('links inside of the views do the same', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Zum Logbuch' }).click()
  await expect(title(page, 'Logbuch')).toBeVisible()
  await page.getByRole('link', { name: 'Zum Quest Board' }).click()
  await expect(title(page, 'Quest Board')).toBeVisible()
  await leavesTheApp(page)
})

test('still knows the way after loading the page again', async ({ page }) => {
  await page.goto('/')
  await goTo(page, 'Logbuch')
  await expect(title(page, 'Logbuch')).toBeVisible()
  await page.reload()
  await goTo(page, 'Quest Board')
  await expect(title(page, 'Quest Board')).toBeVisible()
  await leavesTheApp(page)
})

test('a view that was opened directly is left directly', async ({ page }) => {
  await page.goto('/logbook')
  await goTo(page, 'Alle Quests')
  await expect(title(page, 'Alle Quests')).toBeVisible()
  await leavesTheApp(page)
})

test('a link can still be opened in a new tab', async ({ page, context }) => {
  await page.goto('/')
  const opened = context.waitForEvent('page')
  const link = page.getByRole('link', { name: 'Logbuch', exact: true })
  await link.click({ modifiers: ['ControlOrMeta'] })
  await opened
  await expect(title(page, 'Quest Board')).toBeVisible()
})

test.describe('with a dialog', () => {
  for (const [name, open] of [
    ['Neue Quest', (page: Page) => page.getByRole('button', { name: 'Neue Quest' }).click()],
    ['Neue Idee', (page: Page) => page.getByRole('button', { name: 'Neue Idee' }).click()],
    ['Nachtragen', (page: Page) => page.getByRole('button', { name: 'Nachtragen' }).click()],
    ['Quest bearbeiten', (page: Page) => page.getByRole('button', { name: 'Bearbeiten' }).click()],
    ['Quest löschen?', (page: Page) => page.getByRole('button', { name: 'Löschen' }).click()],
  ] as const) {
    test(`closes only "${name}"`, async ({ page }) => {
      await page.goto('/')
      await goTo(page, 'Alle Quests')
      await expect(title(page, 'Alle Quests')).toBeVisible()
      // Twice: the first time must not leave anything behind.
      for (let time = 0; time < 2; time++) {
        await open(page)
        await expect(dialog(page)).toHaveAccessibleName(name)
        await page.goBack()
        await expect(dialog(page)).toBeHidden()
        await expect(title(page, 'Alle Quests')).toBeVisible()
      }
      await page.goBack()
      await expect(title(page, 'Quest Board')).toBeVisible()
      await leavesTheApp(page)
    })
  }

  for (const [how, close] of [
    ['its button', (page: Page) => page.getByRole('button', { name: 'Fertig' }).click()],
    ['Escape', (page: Page) => page.keyboard.press('Escape')],
  ] as const) {
    test(`after closing it with ${how}, "back" works as before`, async ({ page }) => {
      await page.goto('/')
      await page.getByRole('button', { name: 'Neue Idee' }).click()
      await expect(dialog(page)).toBeVisible()
      await close(page)
      await expect(dialog(page)).toBeHidden()
      await hasNoLeftoverEntry(page)
      await leavesTheApp(page)
    })
  }

  test('loading the page again leaves no trace of it', async ({ page }) => {
    await page.goto('/')
    await page.getByRole('button', { name: 'Neue Idee' }).click()
    await expect(dialog(page)).toBeVisible()
    await page.reload()
    await expect(title(page, 'Quest Board')).toBeVisible()
    await hasNoLeftoverEntry(page)
    await leavesTheApp(page)
  })

  test('neither does a session that ends meanwhile', async ({ page, api }) => {
    await page.goto('/')
    await page.getByRole('button', { name: 'Neue Idee' }).click()
    await dialog(page).getByRole('textbox').fill('Drachen zähmen')
    await page.route('**/api/quests', (route) =>
      route.fulfill({ status: 401, json: { detail: 'auth.signed_out' } }),
    )
    api.isSignedIn = false
    await page.getByRole('button', { name: 'Festhalten' }).click()
    await page.getByRole('textbox', { name: 'Name' }).fill(USERNAME)
    await page.getByLabel('Passwort', { exact: true }).fill(PASSWORD)
    await page.getByRole('button', { name: 'Anmelden' }).click()
    await expect(title(page, 'Quest Board')).toBeVisible()
    await hasNoLeftoverEntry(page)
    await leavesTheApp(page)
  })
})

test('a link in a message leads back to the board as well', async ({ page, api }) => {
  const offer = boardEntry({ name: 'Bad putzen' })
  await api.board({ pool: [offer] })
  await api.action(offer.instance_id, 'accept')
  await page.goto('/')
  await page.getByRole('button', { name: 'Annehmen' }).click()
  await page.getByRole('link', { name: 'Zum Logbuch' }).click()
  await expect(title(page, 'Logbuch')).toBeVisible()
  await page.goBack()
  await expect(title(page, 'Quest Board')).toBeVisible()
  await leavesTheApp(page)
})
