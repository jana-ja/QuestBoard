import type { ReactNode } from 'react'

import { Icon, type IconName } from './Icon'
import styles from './Button.module.css'

interface ButtonProps {
  onClick: () => void
  children: ReactNode
  icon?: IconName
  /** For everything that is not the main thing to do. */
  quiet?: boolean
  /** As wide as the paper it is on. */
  wide?: boolean
  disabled?: boolean
}

/** A button on paper, large enough for a thumb. */
export function Button({ onClick, children, icon, quiet = false, wide = false, disabled = false }: ButtonProps) {
  const classes = [styles.button, quiet && styles.quiet, wide && styles.wide]
  return (
    <button
      type="button"
      className={classes.filter(Boolean).join(' ')}
      disabled={disabled}
      onClick={onClick}
    >
      {icon && <Icon name={icon} />}
      {children}
    </button>
  )
}
