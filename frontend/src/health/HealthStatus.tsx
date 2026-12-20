import { useQuery } from '@tanstack/react-query'

import { api, type Schemas } from '../api/client'

// Temporary status line until the board replaces it in M2.
// The backend sends codes, the frontend translates them. A proper i18n setup follows in M2.
const statusText: Record<Schemas['HealthResponse']['status'], string> = {
  ok: 'ok',
}

async function fetchHealth(): Promise<Schemas['HealthResponse']> {
  const { data, error } = await api.GET('/api/health')
  if (data === undefined) {
    throw new Error('health check failed', { cause: error })
  }
  return data
}

export function HealthStatus() {
  const health = useQuery({ queryKey: ['health'], queryFn: fetchHealth, retry: false })

  let text: string
  if (health.isPending) {
    text = 'wird geprüft …'
  } else if (health.isError) {
    text = 'nicht erreichbar'
  } else {
    text = statusText[health.data.status]
  }

  return <p role="status">Verbindung zum Server: {text}</p>
}
