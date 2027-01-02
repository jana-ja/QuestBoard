import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'
import { Icon, type IconName } from '../design/Icon'
import { formatDate, formatDay } from '../i18n'
import { crests } from './crests'
import styles from './facts.module.css'
import type { Guild } from './useGuilds'

/** Small facts about a quest: a symbol, and always the word as well. */

/** Holds facts. They wrap if there is not enough space. */
export function Facts({ children }: { children: ReactNode }) {
  return <div className={styles.facts}>{children}</div>
}

type FactTone = 'plain' | 'soft' | 'work' | 'fun' | 'alarm'

interface FactProps {
  children: ReactNode
  icon?: IconName
  tone?: FactTone
}

export function Fact({ children, icon, tone = 'plain' }: FactProps) {
  return (
    <span className={`${styles.fact} ${styles[tone]}`}>
      {icon && <Icon name={icon} />}
      {children}
    </span>
  )
}

type Side = Schemas['LogbookEntry']['side']

export function SideFact({ side }: { side: Side }) {
  const { t } = useTranslation()
  return (
    <Fact tone={side.type} icon={side.type === 'work' ? 'sword' : 'lute'}>
      {t(`side.${side.type}`)}
    </Fact>
  )
}

export function FunKindFact({ side }: { side: Side }) {
  const { t } = useTranslation()
  if (side.type === 'work' || !side.kind) {
    return null
  }
  return (
    <Fact icon={side.kind === 'rest' ? 'campfire' : 'compass'}>{t(`fun.${side.kind}`)}</Fact>
  )
}

/** The last day of a quest that comes back by the calendar. */
export function AvailableFact({ until, today }: { until: string | null; today: string }) {
  const { t } = useTranslation()
  if (until === null) {
    return null
  }
  return (
    <Fact tone="soft">
      {until === today
        ? t('quest.available_today')
        : t('quest.available', { day: formatDay(until) })}
    </Fact>
  )
}

export function RecurrenceFact({ recurrence }: { recurrence: Schemas['BoardEntry']['recurrence'] }) {
  const { t } = useTranslation()
  switch (recurrence.type) {
    case 'once':
      return null
    case 'fixed': {
      const { amount, unit } = recurrence.every
      return (
        <Fact tone="soft" icon="repeat">
          {t(`every.${unit}`, { count: amount })}
        </Fact>
      )
    }
    case 'cooldown': {
      const { amount, unit } = recurrence.after
      return (
        <Fact tone="soft" icon="hourglass">
          {t(`pause.${unit}`, { count: amount })}
        </Fact>
      )
    }
  }
}

/** One for each guild that the quest belongs to. */
export function GuildFacts({ guilds }: { guilds: Guild[] }) {
  const { t } = useTranslation()
  return guilds.map((guild) => (
    <Fact key={guild} tone="soft" icon={crests[guild]}>
      {t(`guild.${guild}`)}
    </Fact>
  ))
}

/** The day on which a side quest turns into a main quest. */
export function MainFromFact({ day }: { day: string }) {
  const { t } = useTranslation()
  return <Fact icon="crown">{t('quest.main_from', { day: formatDate(day) })}</Fact>
}

/** A remark in a dashed frame. */
export function Badge({ children }: { children: ReactNode }) {
  return <span className={styles.badge}>{children}</span>
}

export function SizeBadge({ size }: { size: Schemas['Size'] }) {
  const { t } = useTranslation()
  const letter = size.toUpperCase()
  return (
    <span role="img" aria-label={t('size.label', { size: letter })} className={styles.size}>
      {letter}
    </span>
  )
}
