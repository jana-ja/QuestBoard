import { Choice } from './Choice'
import styles from './fields.module.css'

interface ManyOptionsProps<Value extends string> {
  label: string
  /** Can hold values that are not among the options: they stay. */
  value: Value[]
  options: { value: Value; label: string }[]
  onChange: (value: Value[]) => void
}

/** Pick any number of a few short options, all of them in view. */
export function ManyOptions<Value extends string>({
  label,
  value,
  options,
  onChange,
}: ManyOptionsProps<Value>) {
  return (
    <fieldset className={styles.options}>
      <legend>{label}</legend>
      {options.map((option) => {
        const checked = value.includes(option.value)
        return (
          <Choice
            key={option.value}
            several
            label={option.label}
            checked={checked}
            onPick={() =>
              onChange(
                checked
                  ? value.filter((other) => other !== option.value)
                  : [...value, option.value],
              )
            }
          />
        )
      })}
    </fieldset>
  )
}
