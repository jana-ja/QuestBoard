import { boardEntry, expect, test } from './fixtures'

const LONG = 'Donaudampfschifffahrtsgesellschaftskapitänsmütze zurückbringen'

test.beforeEach(async ({ api }) => {
  await api.board({
    fixed: [boardEntry({ name: LONG }), boardEntry({ side: { type: 'fun', kind: 'rest' } })],
    pool: [boardEntry(), boardEntry({ side: { type: 'fun', kind: null } })],
  })
})

test('long names do not make the page wider than the screen', async ({ page }) => {
  await page.goto('/board')
  await expect(page.getByRole('heading', { name: LONG })).toBeVisible()
  const tooWide = await page.evaluate(
    () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
  )
  expect(tooWide).toBeLessThanOrEqual(0)
})

// Pictures come later. This keeps the promise that only a design token has to change.
test('a picture for the notes needs nothing but its token', async ({ page }) => {
  await page.goto('/board')
  const note = page.getByRole('listitem').first()
  await expect(note).toBeVisible()
  const before = await note.boundingBox()

  await page.addStyleTag({
    content: `:root { --note-cool-image: url("data:image/svg+xml,${encodeURIComponent(
      '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><path fill="tan" d="M0 0h40v40z"/></svg>',
    )}"); }`,
  })

  await expect(note).toHaveCSS('background-image', /^url\("data:image\/svg/)
  await expect(note).toHaveCSS('background-color', 'rgb(217, 228, 234)') // still below it
  expect(await note.boundingBox()).toEqual(before)
})
