import { QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router'

import '@fontsource/grenze-gotisch/600.css'
import '@fontsource/grenze/400.css'
import '@fontsource/grenze/600.css'
import './design/tokens.css'
import './design/base.css'
import './i18n'
import { queryClient } from './api/queryClient'
import { App } from './App'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
    </QueryClientProvider>
  </StrictMode>,
)
