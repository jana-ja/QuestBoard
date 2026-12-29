import { useId, type InputHTMLAttributes, type ReactNode, type Ref } from 'react'

import { FieldError } from './FieldError'
import styles from './fields.module.css'

type InputProps = InputHTMLAttributes<HTMLInputElement>

interface TextFieldProps extends Pick<
  InputProps,
  'name' | 'placeholder' | 'autoComplete' | 'autoCapitalize' | 'spellCheck'
> {
  label: string
  value: string
  onChange: (value: string) => void
  type?: 'text' | 'date' | 'time' | 'password'
  hint?: string
  error?: string
  /** Stands next to the field, like a button that belongs to it. */
  beside?: ReactNode
  maxLength?: number
  readOnly?: boolean
  ref?: Ref<HTMLInputElement>
}

/** One line of text, a date or a time on paper. */
export function TextField({
  label,
  value,
  onChange,
  type = 'text',
  hint,
  error,
  beside,
  ...rest
}: TextFieldProps) {
  const id = useId()
  return (
    <div className={styles.field}>
      <label htmlFor={id}>{label}</label>
      <div className={styles.row}>
        <input
          id={id}
          type={type}
          autoComplete="off"
          aria-invalid={error !== undefined}
          aria-describedby={`${id}-hint ${id}-error`}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          {...rest}
        />
        {beside}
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
