import type { Schemas } from '../api/client'

type Request = Schemas['CreateQuestRequest']
export type TimeUnit = Schemas['TimeUnit']
export type SideType = 'work' | 'fun'
export type RecurrenceType = 'once' | 'fixed' | 'cooldown'
export type BindingType = 'none' | 'always' | 'from'

export interface TimespanDraft {
  amount: string
  unit: TimeUnit
}

/**
 * A quest while it is being written. It holds every field, also those that do not
 * belong to the current answers: nothing is lost if an answer changes back.
 */
export interface Draft {
  side: SideType
  recurrence: RecurrenceType
  binding: BindingType
  name: string
  size: Schemas['Size']
  fun_kind: Schemas['FunKind'] | 'none'
  binding_from: string
  visible_from: string
  due_date: string
  every: TimespanDraft
  anchor: string
  lifespan: TimespanDraft
  after: TimespanDraft
  due_within: TimespanDraft
}

export type Field = Exclude<keyof Draft, 'side' | 'recurrence' | 'binding'>

export const EMPTY_DRAFT: Draft = {
  side: 'work',
  recurrence: 'once',
  binding: 'none',
  name: '',
  size: 'm',
  fun_kind: 'none',
  binding_from: '',
  visible_from: '',
  due_date: '',
  every: { amount: '1', unit: 'weeks' },
  anchor: '',
  lifespan: { amount: '', unit: 'days' },
  after: { amount: '1', unit: 'weeks' },
  due_within: { amount: '', unit: 'days' },
}

/** Only what fits together is offered. Whether it is allowed is up to the API. */
export function bindingsFor({ side, recurrence }: Draft): BindingType[] {
  if (side === 'fun') {
    return recurrence === 'cooldown' ? ['none'] : ['none', 'always']
  }
  return recurrence === 'once' ? ['none', 'always', 'from'] : ['none', 'always']
}

/** The fields that belong to the answers, for the form as well as for the request. */
export function fieldsFor({ side, recurrence, binding }: Draft): Set<Field> {
  const fields = new Set<Field>(['name', 'size'])
  if (side === 'fun') {
    fields.add('fun_kind')
  }
  switch (recurrence) {
    case 'once':
      fields.add('visible_from')
      if (binding === 'from') {
        fields.add('binding_from')
      }
      if (binding !== 'none') {
        fields.add('due_date')
      }
      break
    case 'fixed':
      fields.add('every').add('anchor').add('lifespan')
      break
    case 'cooldown':
      fields.add('after')
      if (binding === 'always') {
        fields.add('due_within').add('visible_from')
      }
      break
  }
  return fields
}

export function toRequest(draft: Draft): Request {
  const fields = fieldsFor(draft)
  const optional = <Value>(field: Field, value: Value) => (fields.has(field) ? value : null)
  return {
    name: draft.name,
    size: draft.size,
    side: sideOf(draft),
    recurrence: recurrenceOf(draft, optional('due_within', timespanOrNull(draft.due_within))),
    binding:
      draft.binding === 'from'
        ? { type: 'from', date: draft.binding_from }
        : { type: draft.binding },
    visible_from: optional('visible_from', draft.visible_from || null),
    due_date: optional('due_date', draft.due_date || null),
  }
}

function sideOf({ side, fun_kind }: Draft): Request['side'] {
  return side === 'work'
    ? { type: 'work' }
    : { type: 'fun', kind: fun_kind === 'none' ? null : fun_kind }
}

function recurrenceOf(
  draft: Draft,
  due_within: Schemas['Timespan'] | null,
): Request['recurrence'] {
  switch (draft.recurrence) {
    case 'once':
      return { type: 'once' }
    case 'fixed':
      return {
        type: 'fixed',
        every: timespan(draft.every),
        anchor: draft.anchor,
        lifespan: timespanOrNull(draft.lifespan),
      }
    case 'cooldown':
      return { type: 'cooldown', after: timespan(draft.after), due_within }
  }
}

// What is not a number becomes null in JSON, and the API complains about it.
function timespan({ amount, unit }: TimespanDraft): Schemas['Timespan'] {
  return { amount: Number(amount), unit }
}

function timespanOrNull(draft: TimespanDraft): Schemas['Timespan'] | null {
  return draft.amount.trim() === '' ? null : timespan(draft)
}
