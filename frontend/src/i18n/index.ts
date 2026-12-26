import i18next from 'i18next'
import { initReactI18next } from 'react-i18next'

import { errors, texts } from './de'

const LANGUAGE = 'de'

// The texts are part of the bundle, so this is done before the first render.
void i18next.use(initReactI18next).init({
  lng: LANGUAGE,
  resources: { [LANGUAGE]: { texts, errors } },
  defaultNS: 'texts',
  keySeparator: false,
  interpolation: { escapeValue: false }, // React already escapes
})

// A day from the API ("2026-12-30") has no time zone. Read and written in UTC, it
// stays the same day everywhere.
const day = new Intl.DateTimeFormat(LANGUAGE, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
})

export function formatDay(isoDay: string): string {
  return day.format(new Date(isoDay))
}
