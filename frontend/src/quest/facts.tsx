import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import type { Schemas } from '../api/client'
import { Icon, type IconName } from '../design/Icon'
import styles from './facts.module.css'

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

export function SizeBadge({ size }: { size: Schemas['Size'] }) {
  const { t } = useTranslation()
  const letter = size.toUpperCase()
  return (
    <span role="img" aria-label={t('size.label', { size: letter })} className={styles.size}>
      {letter}
    </span>
  )
}
