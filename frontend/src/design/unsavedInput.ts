import { createContext, useContext, useEffect } from 'react'

/** Filled by Dialog, for what is inside of it. */
export const UnsavedInputContext = createContext<(hasInput: boolean) => void>(() => {})

/**
 * Tells the dialog around it whether there is something that would be lost. As long as
 * there is, a tap next to the dialog does not close it.
 */
export function useUnsavedInput(hasInput: boolean) {
  const tellDialog = useContext(UnsavedInputContext)
  useEffect(() => {
    tellDialog(hasInput)
    return () => tellDialog(false)
  }, [tellDialog, hasInput])
}
