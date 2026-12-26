import type { ReactNode } from 'react'

import { Icon, type IconName } from './Icon'
import styles from './Button.module.css'

interface ButtonProps {
  onClick: () => void
  children: ReactNode
  icon?: IconName
  /** For everything that is not the main thing to do. */
  quiet?: boolean
  disabled?: boolean
}

/** A button on paper, large enough for a thumb. */
export function Button({ onClick, children, icon, quiet = false, disabled = false }: ButtonProps) {
  return (
    <button
      type="button"
      className={quiet ? `${styles.button} ${styles.quiet}` : styles.button}
      disabled={disabled}
      onClick={onClick}
    >
      {icon && <Icon name={icon} />}
      {children}
    </button>
  )
}
