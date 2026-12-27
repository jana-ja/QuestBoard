import { Icon } from './Icon'
import styles from './Seal.module.css'

/**
 * A wax seal with a crown, or a larger one with a check mark. Decoration only: what it
 * stands for has to be there as text.
 */
export function Seal({ done = false }: { done?: boolean }) {
  return (
    <span aria-hidden="true" className={done ? `${styles.seal} ${styles.done}` : styles.seal}>
      <Icon name={done ? 'check' : 'crown'} />
    </span>
  )
}
