import { useQuery } from '@tanstack/react-query'
import { useId } from 'react'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Icon } from '../design/Icon'
import { Sheet } from '../design/Sheet'
import { crests } from '../quest/crests'
import { Loaded } from '../state/Loaded'
import styles from './GuildRanks.module.css'

/** How far the user has come in every guild. */
export function GuildRanks() {
  const { t } = useTranslation()
  const hero = useQuery({
    queryKey: ['hero'],
    queryFn: () => request(api.GET('/api/hero')),
  })
  return (
    <Loaded query={hero} loading={t('hero.loading')}>
      {({ guilds }) => (
        <Sheet>
          <h2>{t('hero.guilds')}</h2>
          <ul className={styles.guilds}>
            {guilds.map((standing) => (
              <Standing key={standing.guild} standing={standing} />
            ))}
          </ul>
        </Sheet>
      )}
    </Loaded>
  )
}

function Standing({ standing }: { standing: Schemas['GuildStanding'] }) {
  const { t } = useTranslation()
  const id = useId()
  const { guild, points, rank, next } = standing
  return (
    <li className={rank ? styles.guild : `${styles.guild} ${styles.outside}`}>
      <span className={styles.crest}>
        <Icon name={crests[guild]} />
      </span>
      <div className={styles.about}>
        <h3 id={id}>{t(`guild.${guild}`)}</h3>
        <span className={styles.soft}>{t(`guild.${guild}.area`)}</span>
      </div>
      <strong className={styles.rank}>{t(rank ? `rank.${rank}` : 'rank.none')}</strong>
      <div className={styles.progress}>
        {/* Full for the highest rank. */}
        <progress aria-labelledby={id} value={next ? points : 1} max={next ? next.at : 1} />
        <p className={styles.soft}>
          {t('hero.points', { count: points })}
          {next && rank && (
            <> · {t('hero.next', { count: next.missing, rank: t(`rank.${next.rank}`) })}</>
          )}
        </p>
      </div>
    </li>
  )
}
