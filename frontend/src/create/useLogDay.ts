import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { ApiError, request } from '../api/request'
import { formatDay } from '../i18n'

const OUT_OF_RANGE = 'log.day_out_of_range'

/** The day on which something was done. The server says which ones can be chosen. */
export function useLogDay() {
  const { t } = useTranslation()
  const [picked, pick] = useState<string | null>(null)
  const { data } = useQuery({
    queryKey: ['loggable-days'],
    queryFn: () => request(api.GET('/api/log-afterwards')),
  })
  // Without an answer there is still today, that needs no date.
  const days = data?.days ?? ['']
  const value = picked !== null && days.includes(picked) ? picked : days[0]

  const label = (day: string, daysAgo: number) =>
    daysAgo === 0 ? t('log.today') : daysAgo === 1 ? t('log.yesterday') : formatDay(day)

  return {
    value,
    pick,
    options: days.map((day, daysAgo) => ({ value: day, label: label(day, daysAgo) })),
    /** For the request: today is the default. */
    body: value === days[0] ? {} : { done_on: value },
  }
}

/** Whether the API refused the day, and not something else. */
export function isDayRefused(error: Error | null): boolean {
  return error instanceof ApiError && error.invalid.some(({ type }) => type === OUT_OF_RANGE)
}
