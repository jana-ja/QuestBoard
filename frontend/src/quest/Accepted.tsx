import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

/** Tells where an accepted quest is now. */
export function Accepted({ entry }: { entry: { name: string } }) {
  const { t } = useTranslation()
  return (
    <>
      {t('board.accepted', { name: entry.name })}
      <Link to="/logbook">{t('board.to_logbook')}</Link>
    </>
  )
}
