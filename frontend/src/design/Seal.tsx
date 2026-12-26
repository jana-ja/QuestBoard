import { Icon } from './Icon'
import styles from './Seal.module.css'

/** A wax seal with a crown. The label says what it stands for. */
export function Seal({ label }: { label: string }) {
  return (
    <span role="img" aria-label={label} className={styles.seal}>
      <Icon name="crown" />
    </span>
  )
}
