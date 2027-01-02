import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'

/** Tells in which guilds somebody has just reached a new rank. */
export function Promotions({ promotions }: { promotions: Schemas['PromotionResponse'][] }) {
  const { t } = useTranslation()
  return promotions.map(({ guild, rank }) => (
    <p key={guild}>
      <strong>
        {t('guild.promoted', { guild: t(`guild.${guild}`), news: t(`rank.${rank}.reached`) })}
      </strong>
    </p>
  ))
}
