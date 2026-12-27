import { useTranslation } from 'react-i18next'

import { Sheet } from '../design/Sheet'
import { View } from './View'
import { ViewLink } from './ViewLink'

export function NotFound() {
  const { t } = useTranslation()
  return (
    <View title={t('not_found.title')}>
      <Sheet>
        <p>{t('not_found.text')}</p>
        <ViewLink to="/board">{t('not_found.back')}</ViewLink>
      </Sheet>
    </View>
  )
}
