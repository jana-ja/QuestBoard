import { createHash } from 'node:crypto'
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join, relative, sep } from 'node:path'

import type { Plugin } from 'vite'

const TEMPLATE = join(import.meta.dirname, 'service-worker.js')

/** Adds the service worker to the build: it has to know all the files and a version. */
export function serviceWorker(): Plugin {
  return {
    name: 'service-worker',
    apply: 'build',
    writeBundle({ dir }) {
      if (dir === undefined) {
        throw new Error('The build has no output directory')
      }
      const files = readdirSync(dir, { recursive: true, withFileTypes: true })
        .filter((entry) => entry.isFile())
        .map((entry) => join(entry.parentPath, entry.name))
        .toSorted()

      // Also the names: a file that moves is a change as well.
      const template = readFileSync(TEMPLATE, 'utf8')
      const hash = createHash('sha256').update(template)
      for (const file of files) {
        hash.update(relative(dir, file)).update(readFileSync(file))
      }

      const paths = files
        .map((file) => `/${relative(dir, file).split(sep).join('/')}`)
        .map((path) => (path === '/index.html' ? '/' : path))
      writeFileSync(
        join(dir, 'sw.js'),
        template
          .replace('__FILES__', JSON.stringify(paths))
          .replace('__VERSION__', JSON.stringify(hash.digest('hex').slice(0, 12))),
      )
    },
  }
}
