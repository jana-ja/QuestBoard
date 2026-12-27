import type { MouseEvent } from 'react'
import { NavLink, type NavLinkProps } from 'react-router'

import { useGoToView } from './useGoToView'

interface ViewLinkProps extends Pick<NavLinkProps, 'className' | 'children'> {
  to: string
}

/** A link to one of the views. Use it instead of Link, see useGoToView. */
export function ViewLink({ to, ...rest }: ViewLinkProps) {
  const goToView = useGoToView()

  function go(event: MouseEvent) {
    // With one of these keys the browser opens a new tab or window.
    if (event.button === 0 && !(event.metaKey || event.ctrlKey || event.shiftKey || event.altKey)) {
      event.preventDefault()
      goToView(to)
    }
  }
  return <NavLink to={to} onClick={go} {...rest} />
}
