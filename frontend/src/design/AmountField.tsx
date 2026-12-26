import { useId } from 'react'

import { FieldError } from './FieldError'
import styles from './fields.module.css'

interface AmountFieldProps<Unit extends string> {
  label: string
  unitLabel: string
  amount: string
  unit: Unit
  units: { value: Unit; label: string }[]
  onChange: (value: { amount: string; unit: Unit }) => void
  hint?: string
  error?: string
}

/** A number with its unit, like "2 weeks". */
export function AmountField<Unit extends string>({
  label,
  unitLabel,
  amount,
  unit,
  units,
  onChange,
  hint,
  error,
}: AmountFieldProps<Unit>) {
  const id = useId()
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      <div className={styles.amount}>
        {/* Not type="number": it hides from us what it cannot read. */}
        <input
          id={id}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          aria-invalid={error !== undefined}
          aria-describedby={`${id}-hint ${id}-error`}
          value={amount}
          onChange={(event) => onChange({ amount: event.target.value, unit })}
        />
        <select
          aria-label={unitLabel}
          value={unit}
          onChange={(event) => onChange({ amount, unit: event.target.value as Unit })}
        >
          {units.map(({ value, label }) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {hint && (
        <p id={`${id}-hint`} className={styles.hint}>
          {hint}
        </p>
      )}
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  )
}
