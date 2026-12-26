import styles from './fields.module.css'

/** What is wrong with a field, right below it. */
export function FieldError({ id, children }: { id: string; children?: string }) {
  return (
    children && (
      <p id={id} className={styles.error}>
        {children}
      </p>
    )
  )
}
