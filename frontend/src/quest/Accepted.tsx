import { useTranslation } from 'react-i18next'

import { ViewLink } from '../layout/ViewLink'

/** Tells where an accepted quest is now. */
export function Accepted({ entry }: { entry: { name: string } }) {
  const { t } = useTranslation()
  return (
    <>
      {t('board.accepted', { name: entry.name })}
      <ViewLink to="/logbook">{t('board.to_logbook')}</ViewLink>
    </>
  )
}
