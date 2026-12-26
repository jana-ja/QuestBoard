import { useId } from 'react'

import styles from './fields.module.css'

interface OptionsProps<Value extends string> {
  label: string
  value: Value
  options: { value: Value; label: string }[]
  onChange: (value: Value) => void
}

/** Pick one of a few short options, all of them in view. */
export function Options<Value extends string>({
  label,
  value,
  options,
  onChange,
}: OptionsProps<Value>) {
  const name = useId()
  return (
    <fieldset className={styles.options}>
      <legend>{label}</legend>
      {options.map((option) => (
        <label key={option.value}>
          <input
            type="radio"
            name={name}
            checked={option.value === value}
            onChange={() => onChange(option.value)}
          />
          {option.label}
        </label>
      ))}
    </fieldset>
  )
}
