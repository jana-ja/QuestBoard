// Draws the icons of the installed app from icon.svg: npm run icons
import { copyFileSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

import { chromium } from '@playwright/test'

const source = join(import.meta.dirname, 'icon.svg')
const target = join(import.meta.dirname, '../../public/icons')
const svg = readFileSync(source, 'utf8')

const browser = await chromium.launch()
const page = await browser.newPage()
for (const [name, size, corner] of [
  ['icon-192', 192, '20%'],
  ['icon-512', 512, '20%'],
  ['maskable-512', 512, '0'], // Android cuts out its own shape
  ['apple-touch-icon', 180, '0'], // and so does iOS
]) {
  await page.setViewportSize({ width: size, height: size })
  await page.setContent(
    `<style>body{margin:0}svg{display:block;width:100vw;border-radius:${corner}}</style>${svg}`,
  )
  await page.screenshot({ path: join(target, `${name}.png`), omitBackground: true })
}
await browser.close()
copyFileSync(source, join(target, 'icon.svg'))
