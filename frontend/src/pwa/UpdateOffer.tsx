import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'

/** Says that there is a newer version of the app. */
export function UpdateOffer({ onLoad }: { onLoad: () => void }) {
  const { t } = useTranslation()
  return (
    <>
      <span>{t('update.ready')}</span>
      <Button onClick={onLoad}>{t('update.load')}</Button>
    </>
  )
}
