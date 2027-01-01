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

const date = new Intl.DateTimeFormat(LANGUAGE, { day: 'numeric', month: 'long', timeZone: 'UTC' })

const collator = new Intl.Collator(LANGUAGE, { numeric: true })

/** For sorting: "Öl" comes before "Zaun", and "Kapitel 2" before "Kapitel 10". */
export const compareTexts = collator.compare

// No line break between "30." and "Dezember".
function keepTogether(text: string): string {
  return text.replace('. ', '.\u00a0')
}

/** With the day of the week: "Mittwoch, 30. Dezember". */
export function formatDay(isoDay: string): string {
  return keepTogether(day.format(new Date(isoDay)))
}

/** Shorter: "30. Dezember". */
export function formatDate(isoDay: string): string {
  return keepTogether(date.format(new Date(isoDay)))
}

/** Whole days from one day of the API to another, negative if the second is earlier. */
export function daysBetween(from: string, to: string): number {
  return (Date.parse(to) - Date.parse(from)) / 86_400_000
}
