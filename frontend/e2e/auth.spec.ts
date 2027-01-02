import type { Page } from '@playwright/test'

import { boardEntry, expect, logbookEntry, PASSWORD, test, USERNAME } from './fixtures'

const login = (page: Page) => page.getByRole('heading', { name: 'Halt! Wer da?' })
const quest = (page: Page) => page.getByRole('heading', { name: 'Bad putzen' })
const submit = (page: Page) => page.getByRole('button', { name: 'Anmelden' })
const username = (page: Page) => page.getByRole('textbox', { name: 'Name' })
const password = (page: Page) => page.getByLabel('Passwort', { exact: true })

async function signIn(page: Page, typed = PASSWORD) {
  await username(page).fill(USERNAME)
  await password(page).fill(typed)
  await submit(page).click()
}

/** Coming back to the app, for example from another one. */
const comeBack = (page: Page) =>
  page.evaluate(() => document.dispatchEvent(new Event('visibilitychange', { bubbles: true })))

test.beforeEach(async ({ api }) => {
  await api.board({ pool: [boardEntry({ name: 'Bad putzen' })] })
  await api.logbook({ open: [logbookEntry({ name: 'Steuer' })] })
})

test.describe('signing in', () => {
  test.beforeEach(({ api }) => {
    api.isSignedIn = false
  })

  test('leads to the view one wanted to see', async ({ page }) => {
    await page.goto('/logbook')
    await expect(login(page)).toBeVisible()
    await expect(page).toHaveTitle('Anmelden · Quest Board')
    await expect(page.getByRole('navigation')).toHaveCount(0)
    // Nobody was signed in before, so there is nothing to explain.
    await expect(page.getByText('Du bist')).toHaveCount(0)

    await signIn(page)
    await expect(page).toHaveURL('/logbook')
    await expect(page.getByRole('heading', { name: 'Steuer' })).toBeVisible()
  })

  test('password managers recognize the form', async ({ page }) => {
    await page.goto('/board')
    await expect(username(page)).toHaveAttribute('autocomplete', 'username')
    await expect(password(page)).toHaveAttribute('autocomplete', 'current-password')
    await expect(password(page)).toHaveAttribute('type', 'password')
  })

  test('the password can be shown', async ({ page }) => {
    await page.goto('/board')
    await password(page).fill(PASSWORD)
    await page.getByRole('button', { name: 'Passwort zeigen' }).click()
    await expect(password(page)).toHaveAttribute('type', 'text')
    await page.getByRole('button', { name: 'Passwort verbergen' }).click()
    await expect(password(page)).toHaveAttribute('type', 'password')
    await expect(password(page)).toHaveValue(PASSWORD)
  })

  test('says which field is empty', async ({ page }) => {
    await page.goto('/board')
    await submit(page).click()
    await expect(username(page)).toHaveAccessibleDescription('Gib deinen Namen ein.')
    await expect(password(page)).toHaveAccessibleDescription('Gib dein Passwort ein.')

    await username(page).fill(USERNAME)
    await expect(page.getByText('Gib deinen Namen ein.')).toHaveCount(0)
  })

  test('explains a wrong password and allows another attempt', async ({ page }) => {
    await page.goto('/board')
    await signIn(page, 'wrong')
    await expect(
      page.getByRole('status').filter({ hasText: 'Name oder Passwort stimmt nicht.' }),
    ).toBeVisible()
    await expect(username(page)).toHaveValue(USERNAME)

    await signIn(page)
    await expect(quest(page)).toBeVisible()
  })

  for (const [seconds, text] of [
    [700, 'In 12 Minuten kannst du es wieder probieren.'],
    [30, 'In einer Minute kannst du es wieder probieren.'],
  ] as const) {
    test(`says how long to wait: ${seconds} seconds`, async ({ page }) => {
      await page.route('**/api/auth/login', (route) =>
        route.fulfill({
          status: 429,
          headers: { 'Retry-After': String(seconds) },
          json: { detail: 'auth.too_many_attempts' },
        }),
      )
      await page.goto('/board')
      await signIn(page)
      await expect(page.getByText(`Zu viele Versuche. ${text}`)).toBeVisible()
    })
  }

  test('says that there is no connection', async ({ page }) => {
    await page.route('**/api/auth/login', (route) => route.abort())
    await page.goto('/board')
    await signIn(page)
    await expect(page.getByText('Der Server ist nicht erreichbar.')).toBeVisible()
  })
})

test('stays signed in after loading the page again', async ({ page }) => {
  await page.goto('/board')
  await page.reload()
  await expect(quest(page)).toBeVisible()
})

test.describe('signing out', () => {
  for (const [button, call] of [
    ['Abmelden', 'logout'],
    ['Von allen Geräten abmelden', 'logout-everywhere'],
  ] as const) {
    test(`"${button}" leaves no quests behind`, async ({ page, api }) => {
      const calls = await api.auth()
      await page.goto('/board')
      await expect(quest(page)).toBeVisible()
      await page.getByRole('link', { name: 'Logbuch', exact: true }).click()
      await expect(page.getByRole('heading', { name: 'Steuer' })).toBeVisible()
      await page.getByRole('link', { name: 'Heldenbogen' }).click()
      await expect(page.getByRole('heading', { name: 'Angemeldet als Alrik' })).toBeVisible()

      await page.getByRole('button', { name: button, exact: true }).click()
      await expect(page.getByText('Du bist abgemeldet.')).toBeVisible()
      expect(calls).toEqual([call])

      // Neither "forward" to the profile nor "back" to the board brings anything back.
      await expect(page).toHaveURL('/board')
      await page.goForward()
      await expect(page).toHaveURL('/profile')
      await expect(login(page)).toBeVisible()
      await page.goBack()
      await expect(page).toHaveURL('/board')
      await expect(login(page)).toBeVisible()
      await expect(page.getByText('Bad putzen')).toHaveCount(0)
    })
  }

  test('the next one to sign in does not see old quests', async ({ page, api }) => {
    await page.goto('/board')
    await expect(quest(page)).toBeVisible()
    await page.getByRole('link', { name: 'Heldenbogen' }).click()
    await page.getByRole('button', { name: 'Abmelden', exact: true }).click()
    await expect(login(page)).toBeVisible()

    let answerBoard = () => {}
    await page.route('**/api/board', async (route) => {
      await new Promise<void>((resolve) => (answerBoard = resolve))
      await route.fallback()
    })
    await signIn(page)
    await expect(page).toHaveURL('/board')
    await expect(page.getByText('Neue Quests werden ans Brett gehängt …')).toBeVisible()
    await expect(quest(page)).toHaveCount(0)

    await api.board({})
    answerBoard()
  })

  test('a page that the browser brings back is loaded again', async ({ page, api }) => {
    await page.goto('/board')
    await expect(quest(page)).toBeVisible()
    api.isSignedIn = false // signed out on a later page
    await page.evaluate(() =>
      window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })),
    )
    await expect(login(page)).toBeVisible()
  })

  test('works if the session has already ended', async ({ page, api }) => {
    await page.goto('/profile')
    await expect(page.getByRole('heading', { name: 'Angemeldet als Alrik' })).toBeVisible()
    api.isSignedIn = false
    await page.getByRole('button', { name: 'Abmelden', exact: true }).click()
    await expect(page.getByText('Du bist abgemeldet.')).toBeVisible()
  })

  test('says if it did not work', async ({ page }) => {
    await page.route('**/api/auth/logout', (route) => route.abort())
    await page.goto('/profile')
    await page.getByRole('button', { name: 'Abmelden', exact: true }).click()
    await expect(
      page.getByText('du bist noch angemeldet. Prüf deine Internetverbindung.'),
    ).toBeVisible()
    await expect(login(page)).toHaveCount(0)
  })
})

test.describe('a session that has ended', () => {
  const EXPIRED = 'Du bist nicht mehr angemeldet. Melde dich neu an, dann geht es hier weiter.'

  test('leads to the login page when loading a view', async ({ page, api }) => {
    await page.goto('/board')
    await expect(quest(page)).toBeVisible()
    api.isSignedIn = false
    await page.getByRole('link', { name: 'Logbuch', exact: true }).click()
    await expect(page.getByText(EXPIRED)).toBeVisible()
    await expect(page.getByText('nicht gespeichert')).toHaveCount(0)

    await signIn(page)
    await expect(page).toHaveURL('/logbook')
    await expect(page.getByRole('heading', { name: 'Steuer' })).toBeVisible()
  })

  test('is noticed when coming back to the app', async ({ page, api }) => {
    await page.goto('/board')
    await expect(quest(page)).toBeVisible()
    // Only the question who is signed in is refused: nothing else has to be loaded.
    await page.route('**/api/auth/me', (route) =>
      route.fulfill({ status: 401, json: { detail: 'auth.signed_out' } }),
    )
    expect(api.isSignedIn).toBe(true)
    await comeBack(page)
    await expect(page.getByText(EXPIRED)).toBeVisible()
    await expect(quest(page)).toHaveCount(0)
  })

  test('says that the last change was not saved', async ({ page, api }) => {
    await page.route('**/api/quests', (route) =>
      route.fulfill({ status: 401, json: { detail: 'auth.signed_out' } }),
    )
    await page.goto('/board')
    await page.getByRole('button', { name: 'Neue Idee' }).click()
    await page.getByRole('dialog').getByRole('textbox').fill('Drachen zähmen')
    api.isSignedIn = false
    await page.getByRole('button', { name: 'Festhalten' }).click()
    await expect(page.getByText(EXPIRED)).toContainText('wurde nicht gespeichert.')
    await expect(page.getByRole('dialog')).toHaveCount(0)
  })
})
