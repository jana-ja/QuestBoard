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
  const query = useQuery({
    queryKey: ['loggable-days'],
    queryFn: () => request(api.GET('/api/log-afterwards')),
  })
  const days = query.data?.days ?? []
  // Today comes first. Usually it was yesterday: what is done today is ticked off in the
  // logbook.
  const value = picked !== null && days.includes(picked) ? picked : (days[1] ?? '')

  const label = (day: string, daysAgo: number) =>
    daysAgo === 0 ? t('log.today') : daysAgo === 1 ? t('log.yesterday') : formatDay(day)
  const inText = [t('log.today_in_text'), t('log.yesterday_in_text')]

  return {
    query,
    /** Empty until the server has answered. */
    value,
    pick,
    /** By the user, and not just the default. */
    isPicked: picked !== null,
    options: days.map((day, daysAgo) => ({ value: day, label: label(day, daysAgo) })),
    /** The chosen day in the middle of a sentence. */
    inText: value && (inText[days.indexOf(value)] ?? formatDay(value)),
  }
}

/** Whether the API refused the day, and not something else. */
export function isDayRefused(error: Error | null): boolean {
  return error instanceof ApiError && error.invalid.some(({ type }) => type === OUT_OF_RANGE)
}
