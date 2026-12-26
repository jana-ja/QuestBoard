import type { errors, texts } from './de'

// Lets the type check find keys that do not exist.
declare module 'i18next' {
  interface CustomTypeOptions {
    defaultNS: 'texts'
    keySeparator: false
    resources: { texts: typeof texts; errors: typeof errors }
  }
}
