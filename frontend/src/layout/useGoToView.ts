import { useLocation, useNavigate } from 'react-router'

const BOARD = '/board'

/** What an entry in the history of the browser knows about the one below it. */
interface ViewState {
  isAboveBoard?: boolean
}

/**
 * Switches between the views like between the tabs of an app: "back" leads to the board
 * from everywhere, and from there out of the app. So the history never holds more than
 * the board and one other view, no matter how often somebody switches.
 */
export function useGoToView() {
  const navigate = useNavigate()
  const location = useLocation()
  const state = location.state as ViewState | null

  return (view: string) => {
    if (view === location.pathname) {
      return
    }
    if (view === BOARD) {
      // The board is not below if somebody opened another view directly.
      void (state?.isAboveBoard ? navigate(-1) : navigate(BOARD, { replace: true }))
    } else if (location.pathname === BOARD) {
      void navigate(view, { state: { isAboveBoard: true } satisfies ViewState })
    } else {
      void navigate(view, { replace: true, state })
    }
  }
}
