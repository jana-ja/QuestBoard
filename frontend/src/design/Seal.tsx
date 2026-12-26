import { Icon } from './Icon'
import styles from './Seal.module.css'

/** A wax seal with a crown. Decoration only: what it stands for has to be there as text. */
export function Seal() {
  return (
    <span aria-hidden="true" className={styles.seal}>
      <Icon name="crown" />
    </span>
  )
}
