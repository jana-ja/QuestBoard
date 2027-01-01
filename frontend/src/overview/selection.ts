import { createContext, useContext } from 'react'

import type { Schemas } from '../api/client'
import { compareTexts } from '../i18n'
import type { Guild, GuildBranch } from '../quest/useGuilds'
import type { Quest } from '../quest/useQuests'

type Recurrence = Quest['recurrence']

/** Which quests the overview shows, and in which order. */
export interface Selection {
  recurrence: Recurrence['type'] | 'all'
  side: Quest['side']['type'] | 'all'
  /** A whole guild, one of its branches, or the quests without any. */
  guild: Guild | GuildBranch | 'all' | 'none'
  sortBy: 'created' | 'name' | 'rhythm'
  direction: 'ascending' | 'descending'
  /** Shows the quests below their guilds. */
  grouped: boolean
}

export const EVERYTHING = { recurrence: 'all', side: 'all', guild: 'all' } satisfies Partial<Selection>

export const NEWEST_FIRST: Selection = {
  ...EVERYTHING,
  sortBy: 'created',
  direction: 'descending',
  grouped: false,
}

/** Filled by SelectionProvider. */
export const SelectionContext = createContext<{
  selection: Selection
  change: (changes: Partial<Selection>) => void
}>({ selection: NEWEST_FIRST, change: () => {} })

export const useSelection = () => useContext(SelectionContext)

/** Expects the quests as the API sends them: newest first. */
export function select(quests: Quest[], selection: Selection): Quest[] {
  const { recurrence, side, guild, sortBy, direction } = selection
  const ascending = quests
    .filter((quest) => recurrence === 'all' || quest.recurrence.type === recurrence)
    .filter((quest) => side === 'all' || quest.side.type === side)
    .filter((quest) => fitsGuild(quest, guild))
    .toReversed()
  if (sortBy === 'name') {
    ascending.sort(byName)
  } else if (sortBy === 'rhythm') {
    ascending.sort(byRhythm)
  }
  return direction === 'ascending' ? ascending : ascending.toReversed()
}

function fitsGuild({ guilds, branches }: Quest, wanted: Selection['guild']) {
  switch (wanted) {
    case 'all':
      return true
    case 'none':
      return branches.length === 0
    default:
      return [...guilds, ...branches].some((code) => code === wanted)
  }
}

export interface Group {
  guild: Guild | 'none'
  quests: Quest[]
}

/**
 * One group for each guild, also if it is empty: that shows where something is missing.
 * A quest is in the group of every guild it belongs to. Those without one come last.
 */
export function groupByGuild(quests: Quest[], guilds: Guild[]): Group[] {
  const groups: Group[] = guilds.map((guild) => ({
    guild,
    quests: quests.filter((quest) => quest.guilds.includes(guild)),
  }))
  const others = quests.filter((quest) => quest.guilds.length === 0)
  return others.length > 0 ? [...groups, { guild: 'none', quests: others }] : groups
}

const byName = (a: Quest, b: Quest) => compareTexts(a.name, b.name)

const TYPES: Recurrence['type'][] = ['once', 'cooldown', 'fixed']

/** One-time quests, then those with a break, then those with fixed times, each from short to long. */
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
