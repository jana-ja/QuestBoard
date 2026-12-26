import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { Sheet } from '../design/Sheet'
import { View } from './View'

export function NotFound() {
  const { t } = useTranslation()
  return (
    <View title={t('not_found.title')}>
      <Sheet>
        <p>{t('not_found.text')}</p>
        <Link to="/board">{t('not_found.back')}</Link>
      </Sheet>
    </View>
  )
}
