import { Navigate, Route, Routes } from 'react-router'

import { BoardView } from './board/BoardView'
import { Layout } from './layout/Layout'
import { NotFound } from './layout/NotFound'
import { LogbookView } from './logbook/LogbookView'
import { OverviewView } from './overview/OverviewView'

/** Which address shows which view. */
export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Navigate to="/board" replace />} />
        <Route path="board" element={<BoardView />} />
        <Route path="logbook" element={<LogbookView />} />
        <Route path="quests" element={<OverviewView />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
