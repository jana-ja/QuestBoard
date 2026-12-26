import { createContext, useContext, type ReactNode } from 'react'

export const NewsContext = createContext<(content: ReactNode) => void>(() => {})

/** Returns a function that shows something in the strip at the bottom, null clears it. */
export function useShowNews() {
  return useContext(NewsContext)
}
