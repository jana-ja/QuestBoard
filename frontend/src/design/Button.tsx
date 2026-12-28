import type { ReactNode } from 'react'

import { Icon, type IconName } from './Icon'
import styles from './Button.module.css'

interface ButtonProps {
  /** Not needed for a button that sends its form. */
  onClick?: () => void
  children: ReactNode
  icon?: IconName
  /** For everything that is not the main thing to do. */
  quiet?: boolean
  /** Only text, even quieter. For moving around inside of a dialog. */
  bare?: boolean
  /** As wide as the paper it is on. */
  wide?: boolean
  /** Not on paper, but directly on the wood. */
  onWood?: boolean
  /** Sends the form it is in. */
  submit?: boolean
  disabled?: boolean
  /** For screen readers, if the text alone does not say enough. */
  label?: string
  /** Makes it a switch that is on or off. */
  checked?: boolean
}

/** A button, large enough for a thumb. */
export function Button({
  onClick,
  children,
  icon,
  quiet = false,
  bare = false,
  wide = false,
  onWood = false,
  submit = false,
  disabled = false,
  label,
  checked,
}: ButtonProps) {
  const classes = [
    styles.button,
    quiet && styles.quiet,
    bare && styles.bare,
    wide && styles.wide,
    onWood && styles.onWood,
  ]
  return (
    <button
      type={submit ? 'submit' : 'button'}
      className={classes.filter(Boolean).join(' ')}
      disabled={disabled}
      role={checked === undefined ? undefined : 'switch'}
      aria-label={label}
      aria-checked={checked}
      onClick={onClick}
    >
      {icon && <Icon name={icon} />}
      {children}
    </button>
  )
}
