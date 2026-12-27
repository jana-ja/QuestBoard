import { useState } from 'react'

import type { LogbookEntry } from './useLogbookActions'

interface Stamped {
  entry: LogbookEntry
  place: number
}

/**
 * Quests that were just completed. The server no longer lists them as open, but they stay
 * at their place until the seal has been seen.
 */
export function useStamped() {
  const [stamped, setStamped] = useState<Stamped[]>([])

  function remove(entry: LogbookEntry) {
    setStamped((all) => all.filter((one) => one.entry.instance_id !== entry.instance_id))
  }
  function add(entry: LogbookEntry, place: number) {
    setStamped((all) => [...all, { entry, place }].toSorted((a, b) => a.place - b.place))
  }
  /** The open quests with the stamped ones in between. */
  function withStamped(open: LogbookEntry[]) {
    const ids = new Set(stamped.map(({ entry }) => entry.instance_id))
    const rows = open
      .filter((entry) => !ids.has(entry.instance_id))
      .map((entry) => ({ entry, isStamped: false }))
    for (const { entry, place } of stamped) {
      rows.splice(place, 0, { entry, isStamped: true })
    }
    return rows
  }
  return { add, remove, withStamped }
}
