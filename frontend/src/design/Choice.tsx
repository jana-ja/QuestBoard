import styles from './Choice.module.css'

interface ChoiceProps {
  /** All choices with the same name belong together: only one of them can be picked. */
  name?: string
  /** Several can be picked, and picking one again takes it back. */
  several?: boolean
  label: string
  checked: boolean
  onPick: () => void
  disabled?: boolean
  /** The id of a text that says more, for screen readers. */
  describedBy?: string
}

/** One of a few short options, large enough for a thumb. */
export function Choice({
  name,
  several = false,
  label,
  checked,
  onPick,
  disabled,
  describedBy,
}: ChoiceProps) {
  return (
    <label className={styles.choice}>
      <input
        type={several ? 'checkbox' : 'radio'}
        name={name}
        checked={checked}
        disabled={disabled}
        aria-describedby={describedBy}
        onChange={onPick}
      />
      {label}
    </label>
  )
}
