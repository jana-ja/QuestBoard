import { useMemo, useState, type ReactNode } from 'react'

import { NEWEST_FIRST, SelectionContext, type Selection } from './selection'

/**
 * Remembers the selection while one moves between the views. It is gone after signing out
 * or starting the app again, so that nobody misses quests because of an old filter.
 */
export function SelectionProvider({ children }: { children: ReactNode }) {
  const [selection, setSelection] = useState(NEWEST_FIRST)
  const value = useMemo(
    () => ({
      selection,
      change: (changes: Partial<Selection>) =>
        setSelection((before) => ({ ...before, ...changes })),
    }),
    [selection],
  )
  return <SelectionContext value={value}>{children}</SelectionContext>
}
