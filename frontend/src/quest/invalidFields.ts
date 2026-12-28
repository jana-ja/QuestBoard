import type { InvalidInput, QuestRuleCode } from '../api/client'
import { errors } from '../i18n/de'
import type { Field } from './draft'

/** The field that has to change so that the rule is kept again. */
const fieldOfRule: Record<QuestRuleCode, Field | null> = {
  'quest.due_date_before_binding': 'due_date',
  'quest.due_date_before_visible': 'due_date',
  'quest.due_date_requires_binding': 'due_date',
  'quest.due_date_requires_once': 'due_date',
  'quest.due_within_requires_always': 'due_within',
  'quest.from_requires_once': 'binding_from',
  'quest.from_requires_work': 'binding_from',
  'quest.fun_cooldown_not_binding': null,
  'quest.lifespan_too_long': 'lifespan',
}

export interface InvalidField {
  field: Field | null
  rule: QuestRuleCode | null
}

/** Finds the field of the form that the API complains about. */
export function invalidField({ loc, type }: InvalidInput, shown: Set<Field>): InvalidField {
  const rule = Object.hasOwn(fieldOfRule, type) && type in errors ? (type as QuestRuleCode) : null
  let field: Field | null = null
  if (rule) {
    field = fieldOfRule[rule]
  } else if (loc.includes('binding')) {
    field = 'binding_from'
  } else {
    // For example body, recurrence, fixed, every, amount
    field = [...shown].find((name) => loc.includes(name)) ?? null
  }
  return { field: field && shown.has(field) ? field : null, rule }
}
