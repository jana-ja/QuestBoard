import { useId } from 'react'

import { FieldError } from './FieldError'
import styles from './fields.module.css'

interface SelectOption {
  value: string
  label: string
}

interface SelectFieldProps {
  label: string
  value: string
  options: SelectOption[]
  /** More options, below a heading each. */
  groups?: { label: string; options: SelectOption[] }[]
  onChange: (value: string) => void
  error?: string
}

const toOption = ({ value, label }: SelectOption) => (
  <option key={value} value={value}>
    {label}
  </option>
)

/** Pick one of several options, only the chosen one is in view. */
export function SelectField({
  label,
  value,
  options,
  groups = [],
  onChange,
  error,
}: SelectFieldProps) {
  const id = useId()
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      <select
        id={id}
        aria-invalid={error !== undefined}
        aria-describedby={`${id}-error`}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {options.map(toOption)}
        {groups.map((group) => (
          <optgroup key={group.label} label={group.label}>
            {group.options.map(toOption)}
          </optgroup>
        ))}
      </select>
      <FieldError id={`${id}-error`}>{error}</FieldError>
    </div>
  )
}
