import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { useLocation } from 'react-router'

import { Notice } from '../design/Notice'
import { NewsContext } from './newsContext'

const NEWS_MILLISECONDS = 8000

interface NewsProps {
  /** Shown while there is no news. */
  standing?: ReactNode
  children: ReactNode
}

/** Shows below its children what the last action did, for a few seconds. */
export function News({ standing, children }: NewsProps) {
  const { pathname } = useLocation()
  const [news, setNews] = useState<{ content: ReactNode; pathname: string } | null>(null)

  const show = useCallback(
    (content: ReactNode) => setNews(content ? { content, pathname } : null),
    [pathname],
  )

  useEffect(() => {
    if (news === null) {
      return
    }
    const timer = setTimeout(() => setNews(null), NEWS_MILLISECONDS)
    return () => clearTimeout(timer)
  }, [news])

  return (
    <NewsContext value={show}>
      {children}
      {/* What happened in one view is no longer news in the next one. */}
      <Notice>{news?.pathname === pathname ? news.content : standing}</Notice>
    </NewsContext>
  )
}
