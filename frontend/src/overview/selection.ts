import { createContext, useContext } from 'react'

import type { Schemas } from '../api/client'
import { compareTexts } from '../i18n'
import type { Quest } from '../quest/useQuests'

type Recurrence = Quest['recurrence']

/** Which quests the overview shows, and in which order. */
export interface Selection {
  recurrence: Recurrence['type'] | 'all'
  side: Quest['side']['type'] | 'all'
  sortBy: 'created' | 'name' | 'rhythm'
  direction: 'ascending' | 'descending'
}

export const EVERYTHING = { recurrence: 'all', side: 'all' } satisfies Partial<Selection>

export const NEWEST_FIRST: Selection = {
  ...EVERYTHING,
  sortBy: 'created',
  direction: 'descending',
}

/** Filled by SelectionProvider. */
export const SelectionContext = createContext<{
  selection: Selection
  change: (changes: Partial<Selection>) => void
}>({ selection: NEWEST_FIRST, change: () => {} })

export const useSelection = () => useContext(SelectionContext)

/** Expects the quests as the API sends them: newest first. */
export function select(quests: Quest[], selection: Selection): Quest[] {
  const { recurrence, side, sortBy, direction } = selection
  const ascending = quests
    .filter((quest) => recurrence === 'all' || quest.recurrence.type === recurrence)
    .filter((quest) => side === 'all' || quest.side.type === side)
    .toReversed()
  if (sortBy === 'name') {
    ascending.sort(byName)
  } else if (sortBy === 'rhythm') {
    ascending.sort(byRhythm)
  }
  return direction === 'ascending' ? ascending : ascending.toReversed()
}

const byName = (a: Quest, b: Quest) => compareTexts(a.name, b.name)

const TYPES: Recurrence['type'][] = ['once', 'fixed', 'cooldown']

/** One-time quests, then those with fixed times, then those with a break, each from short to long. */
function byRhythm(a: Quest, b: Quest) {
  return (
    TYPES.indexOf(a.recurrence.type) - TYPES.indexOf(b.recurrence.type) ||
    roughDays(a.recurrence) - roughDays(b.recurrence) ||
    byName(a, b)
  )
}

// Only good enough to put them in order. Real dates are calculated by the backend.
const DAYS_PER_UNIT: Record<Schemas['TimeUnit'], number> = {
  days: 1,
  weeks: 7,
  months: 365.25 / 12,
  years: 365.25,
}

function roughDays(recurrence: Recurrence) {
  switch (recurrence.type) {
    case 'once':
      return 0
    case 'fixed':
      return recurrence.every.amount * DAYS_PER_UNIT[recurrence.every.unit]
    case 'cooldown':
      return recurrence.after.amount * DAYS_PER_UNIT[recurrence.after.unit]
  }
}
