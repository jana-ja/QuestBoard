import { Navigate, Route, Routes } from 'react-router'

import { Gate } from './auth/Gate'
import { BoardView } from './board/BoardView'
import { Layout } from './layout/Layout'
import { NotFound } from './layout/NotFound'
import { LogbookView } from './logbook/LogbookView'
import { OverviewView } from './overview/OverviewView'
import { ProfileView } from './profile/ProfileView'

/** Which address shows which view. */
export function App() {
  return (
    <Routes>
      <Route element={<Gate />}>
        <Route element={<Layout />}>
          <Route index element={<Navigate to="/board" replace />} />
          <Route path="board" element={<BoardView />} />
          <Route path="logbook" element={<LogbookView />} />
          <Route path="quests" element={<OverviewView />} />
          <Route path="profile" element={<ProfileView />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Route>
    </Routes>
  )
}
