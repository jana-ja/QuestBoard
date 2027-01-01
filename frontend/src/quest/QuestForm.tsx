import { useEffect, useRef, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { ApiError } from '../api/request'
import { Actions } from '../design/Actions'
import { AmountField } from '../design/AmountField'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import { Options } from '../design/Options'
import { TextField } from '../design/TextField'
import { ProblemText } from '../state/ProblemText'
import { fieldsFor, type Draft, type Field, type TimeUnit } from './draft'
import { GuildsField } from './GuildsField'
import { invalidField } from './invalidFields'
import { NAME_LENGTH } from './nameLength'
import styles from './QuestForm.module.css'

const UNITS: TimeUnit[] = ['days', 'weeks', 'months', 'years']

type DateField = 'binding_from' | 'visible_from' | 'due_date' | 'anchor'
type TimespanField = 'every' | 'lifespan' | 'after' | 'due_within'

interface QuestFormProps {
  draft: Draft
  onChange: (changes: Partial<Draft>) => void
  onSubmit: () => void
  onCancel: () => void
  submitLabel: string
  busy: boolean
  error: Error | null
  /** Fields for the answers, if they were not asked before. */
  answers?: ReactNode
  /** The button that leads one step back, if there is one. */
  back?: ReactNode
}

/** All details of a quest, as far as they fit to its side, recurrence and binding. */
export function QuestForm({
  draft,
  onChange,
  onSubmit,
  onCancel,
  submitLabel,
  busy,
  error,
  answers,
  back,
}: QuestFormProps) {
  const { t } = useTranslation(['texts', 'errors'])
  const form = useRef<HTMLFormElement>(null)
  const shown = fieldsFor(draft)
  const { atField, elsewhere } = useErrors(error, shown)

  useEffect(() => form.current?.querySelector('input')?.focus(), [])
  useEffect(() => {
    form.current?.querySelector<HTMLElement>("[aria-invalid='true']")?.focus()
  }, [error])

  const date = (field: DateField, hint?: string) =>
    shown.has(field) && (
      <TextField
        type="date"
        label={t(`form.${field}`)}
        hint={hint}
        value={draft[field]}
        error={atField.get(field)}
        onChange={(value) => onChange({ [field]: value })}
      />
    )

  const timespan = (field: TimespanField, hint?: string) => {
    const { amount, unit } = draft[field]
    return (
      shown.has(field) && (
        <AmountField
          label={t(`form.${field}`)}
          unitLabel={t('form.unit', { field: t(`form.${field}`) })}
          hint={hint}
          amount={amount}
          unit={unit}
          units={UNITS.map((value) => ({
            value,
            label: t(`unit.${value}`, { count: Number(amount) || 0 }),
          }))}
          error={atField.get(field)}
          onChange={(value) => onChange({ [field]: value })}
        />
      )
    )
  }

  return (
    <form
      ref={form}
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        onSubmit()
      }}
    >
      <TextField
        label={t('form.name')}
        value={draft.name}
        maxLength={NAME_LENGTH}
        error={atField.get('name')}
        onChange={(name) => onChange({ name })}
      />
      <Options
        label={t('form.size')}
        value={draft.size}
        options={[
          { value: 's', label: 'S' },
          { value: 'm', label: 'M' },
          { value: 'l', label: 'L' },
        ]}
        onChange={(size) => onChange({ size })}
      />
      {shown.has('fun_kind') && (
        <Options
          label={t('form.fun_kind')}
          value={draft.fun_kind}
          options={[
            { value: 'none', label: t('form.fun_kind_none') },
            { value: 'rest', label: t('fun.rest') },
            { value: 'exploration', label: t('fun.exploration') },
          ]}
          onChange={(fun_kind) => onChange({ fun_kind })}
        />
      )}
      {answers}
      {timespan('every')}
      {date('anchor', t('form.anchor_hint'))}
      {timespan('lifespan', t('form.lifespan_hint'))}
      {timespan('after', t('form.after_hint'))}
      {timespan('due_within', t('form.due_within_hint'))}
      {date('binding_from')}
      {date('due_date', t('form.due_date_hint'))}
      {date('visible_from', t('form.visible_from_hint'))}
      <GuildsField value={draft.branches} onChange={(branches) => onChange({ branches })} />
      {back}
      <Notice inPlace>{elsewhere}</Notice>
      <Actions>
        <Button quiet onClick={onCancel}>
          {t('create.cancel')}
        </Button>
        <Button submit disabled={busy}>
          {submitLabel}
        </Button>
      </Actions>
    </form>
  )
}

/** Sorts what the API complains about to the fields, the rest goes below the form. */
function useErrors(error: Error | null, shown: Set<Field>) {
  const { t } = useTranslation(['texts', 'errors'])
  const atField = new Map<Field, string>()
  if (error === null) {
    return { atField, elsewhere: null }
  }
  let elsewhere: ReactNode = null
  const invalid = error instanceof ApiError ? error.invalid : []
  if (invalid.length === 0) {
    elsewhere = <ProblemText error={error} />
  }
  for (const input of invalid) {
    const { field, rule } = invalidField(input, shown)
    if (field) {
      atField.set(field, rule ? t(`errors:${rule}`) : t(`invalid.${field}`))
    } else {
      elsewhere = rule ? t(`errors:${rule}`) : <ProblemText error={error} />
    }
  }
  return { atField, elsewhere }
}
