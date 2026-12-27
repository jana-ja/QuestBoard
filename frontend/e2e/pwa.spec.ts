import { existsSync, readFileSync } from 'node:fs'
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { extname, join } from 'node:path'

import { expect, test as base, type Page } from '@playwright/test'
import { build } from 'vite'

import type { Schemas } from '../src/api/client'

/*
 * The installed app: these tests run with the service worker and against their own small
 * server, because the fake API of the other tests cannot answer behind a service worker.
 */

const TYPES: Record<string, string> = {
  '.css': 'text/css',
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.png': 'image/png',
  '.svg': 'image/svg+xml',
  '.webmanifest': 'application/manifest+json',
  '.woff2': 'font/woff2',
}

/** Serves a build like Caddy does. `deploy` changes which one. */
class Site {
  signedOut = false
  /** Scripts are missing, everything else is there. */
  isBroken = false
  readonly missed: string[] = []
  private root = 'dist'
  private readonly server: Server

  constructor() {
    this.server = createServer((request, response) => {
      const path = new URL(request.url ?? '/', 'http://site').pathname
      if (path.startsWith('/api/')) {
        response.writeHead(this.signedOut ? 401 : 200, { 'Content-Type': 'application/json' })
        const answer = path === '/api/auth/me' ? ME : BOARD
        response.end(this.signedOut ? '' : JSON.stringify(answer))
      } else if (path === '/login') {
        response.writeHead(200, { 'Content-Type': 'text/html' }).end('asks for the password')
      } else if (this.isBroken && path.startsWith('/assets/') && path.endsWith('.js')) {
        this.missed.push(path)
        response.writeHead(404).end()
      } else {
        const wanted = join(this.root, path)
        const file = extname(path) && existsSync(wanted) ? wanted : join(this.root, 'index.html')
        response.writeHead(200, {
          'Content-Type': TYPES[extname(file)] ?? 'application/octet-stream',
          'Cache-Control': path.startsWith('/assets/') ? 'max-age=31536000, immutable' : 'no-cache',
        })
        response.end(readFileSync(file))
      }
    })
  }

  deploy(root: string) {
    this.root = root
  }
  start() {
    return new Promise<void>((resolve) => this.server.listen(0, resolve))
  }
  stop() {
    this.server.closeAllConnections()
    this.server.close()
  }
  get url() {
    return `http://localhost:${(this.server.address() as AddressInfo).port}`
  }
}

const ME: Schemas['MeResponse'] = { username: 'Alrik' }
const BOARD: Schemas['BoardResponse'] = { today: '2026-12-27', fixed: [], pool: [] }

// Playwright reads the first parameter and only accepts a pattern there.
/* oxlint-disable no-empty-pattern */
const test = base.extend<{ site: Site }, { newVersion: string }>({
  site: async ({}, run) => {
    const site = new Site()
    await site.start()
    await run(site)
    site.stop()
  },
  /** A second, real build in which one text is different. */
  newVersion: [
    async ({}, run, { project, workerIndex }) => {
      const outDir = join(project.outputDir, `new-version-${workerIndex}`)
      await build({
        logLevel: 'silent',
        build: { outDir, emptyOutDir: true },
        plugins: [
          {
            name: 'new-version',
            enforce: 'pre',
            transform: (code, id) =>
              id.endsWith('/i18n/de.ts')
                ? code.replace('Das Brett ist leer.', 'Das neue Brett ist leer.')
                : undefined,
          },
        ],
      })
      await run(outDir)
    },
    { scope: 'worker' },
  ],
})
/* oxlint-enable no-empty-pattern */

test.use({ serviceWorkers: 'allow' })

const OLD = 'Das Brett ist leer.'
const NEW = 'Das neue Brett ist leer.'
const board = (page: Page, name: string) => page.getByRole('heading', { name })
const loadNew = (page: Page) => page.getByRole('button', { name: 'Jetzt laden' })

/** Opens the app like on any day after the first one: from its own storage. */
async function openInstalled(page: Page, site: Site) {
  await page.goto(`${site.url}/board`)
  await page.evaluate(() => navigator.serviceWorker.ready)
  await page.reload()
  await expect.poll(() => page.evaluate(() => navigator.serviceWorker.controller !== null)).toBe(true)
  await expect(board(page, OLD)).toBeVisible()
}

/** Coming back to the app, for example from another one. */
const comeBack = (page: Page) => page.evaluate(() => window.dispatchEvent(new Event('focus')))

test('can be installed', async ({ page, site }) => {
  await openInstalled(page, site)
  const browser = await page.context().newCDPSession(page)
  const { errors, data } = await browser.send('Page.getAppManifest')
  expect(errors).toEqual([])
  const manifest = JSON.parse(data ?? '') as {
    name: string
    display: string
    icons: { src: string; sizes: string }[]
  }
  expect(manifest).toMatchObject({ name: 'Quest Board', display: 'standalone', start_url: '/' })

  const touchIcon = await page.locator('link[rel=apple-touch-icon]').getAttribute('href')
  for (const { src, sizes } of [...manifest.icons, { src: touchIcon ?? '', sizes: '180x180' }]) {
    const size = await page.evaluate(async (src) => {
      const image = new Image()
      image.src = src
      await image.decode()
      return `${image.naturalWidth}x${image.naturalHeight}`
    }, src)
    expect(size).toBe(sizes)
  }
})

test('stores the files of the app, but nothing from the API', async ({ page, site }) => {
  await openInstalled(page, site)
  const stored = await page.evaluate(async () => {
    const paths: string[] = []
    for (const key of await caches.keys()) {
      const requests = await (await caches.open(key)).keys()
      paths.push(...requests.map((request) => new URL(request.url).pathname))
    }
    return paths
  })
  expect(stored).toContain('/')
  expect(stored.some((path) => path.endsWith('.js'))).toBe(true)
  expect(stored.filter((path) => path.startsWith('/api'))).toEqual([])
})

test('starts without a connection and says what is wrong', async ({ page, site, context }) => {
  await openInstalled(page, site)
  await context.setOffline(true)
  await page.goto(`${site.url}/logbook`)

  await expect(page.getByRole('heading', { level: 1, name: 'Logbuch' })).toBeVisible()
  await expect(page.getByRole('alert')).toContainText('Der Server ist nicht erreichbar.')

  await context.setOffline(false)
  await page.getByRole('link', { name: 'Quest Board' }).click()
  await expect(board(page, OLD)).toBeVisible()
})

test('offers a new version and loads it only when asked', async ({ page, site, newVersion }) => {
  await openInstalled(page, site)
  site.deploy(newVersion)
  await comeBack(page)
  await expect(page.getByText('Es gibt eine neue Version von Quest Board.')).toBeVisible()
  await expect(board(page, OLD)).toBeVisible()

  await loadNew(page).click()
  await expect(board(page, NEW)).toBeVisible()
  await expect(loadNew(page)).toHaveCount(0)
  await expect.poll(() => page.evaluate(() => caches.keys())).toHaveLength(1)
})

test('a new version does not throw away what is being typed', async ({
  page,
  site,
  newVersion,
  context,
}) => {
  await openInstalled(page, site)
  const other = await context.newPage()
  await other.goto(`${site.url}/board`)
  await page.getByRole('button', { name: 'Neue Idee' }).click()
  await page.getByRole('dialog').getByRole('textbox').fill('Drachen zähmen')

  // Not in this tab, and not if it is loaded in the other one.
  site.deploy(newVersion)
  await comeBack(page)
  await loadNew(other).click()
  await expect(board(other, NEW)).toBeVisible()
  await expect(page.getByRole('dialog').getByRole('textbox')).toHaveValue('Drachen zähmen')

  await page.keyboard.press('Escape')
  await loadNew(page).click()
  await expect(board(page, NEW)).toBeVisible()
})

test('a new version is there after closing the app', async ({ page, site, newVersion, context }) => {
  await openInstalled(page, site)
  site.deploy(newVersion)
  await comeBack(page)
  await expect(loadNew(page)).toBeVisible()

  await page.close()
  const later = await context.newPage()
  await expect(async () => {
    await later.goto(`${site.url}/board`)
    await expect(board(later, NEW)).toBeVisible({ timeout: 500 })
  }).toPass()
})

test('a broken deployment leaves the old version alone', async ({ page, site, newVersion }) => {
  await openInstalled(page, site)
  site.deploy(newVersion)
  site.isBroken = true
  await comeBack(page)
  await expect.poll(() => site.missed).not.toEqual([]) // it has tried

  await page.reload()
  await expect(board(page, OLD)).toBeVisible()
  await expect(loadNew(page)).toHaveCount(0)
})

test('leads to the password if the site asks for it', async ({ page, site }) => {
  await openInstalled(page, site)
  site.signedOut = true
  await page.reload()
  await expect(page.getByRole('alert')).toContainText('braucht noch einmal das Passwort')

  // Has to come from the server, only then the browser asks.
  await page.getByRole('link', { name: 'Anmelden' }).click()
  await expect(page.getByText('asks for the password')).toBeVisible()
})
