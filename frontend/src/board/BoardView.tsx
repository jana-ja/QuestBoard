import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Icon } from '../design/Icon'
import { Note, NoteGrid } from '../design/Note'
import { View } from '../layout/View'
import { Loaded } from '../state/Loaded'
import styles from './BoardView.module.css'

/** For now only the names. Details and accepting follow with #73. */
export function BoardView() {
  const { t } = useTranslation()
  const board = useQuery({ queryKey: ['board'], queryFn: () => request(api.GET('/api/board')) })
  return (
    <View title={t('nav.board')}>
      <Loaded query={board} loading={t('board.loading')}>
        {({ fixed, pool }) => (
          <div className={styles.sides}>
            <Offers title={t('board.fixed')} entries={fixed} />
            <Offers title={t('board.pool')} entries={pool} />
          </div>
        )}
      </Loaded>
    </View>
  )
}

function Offers({ title, entries }: { title: string; entries: Schemas['BoardEntry'][] }) {
  const { t } = useTranslation()
  return (
    <section className={styles.offers}>
      <h2>{title}</h2>
      {entries.length === 0 ? (
        <p>{t('board.empty')}</p>
      ) : (
        <NoteGrid>
          {entries.map((entry) => (
            <Note key={entry.instance_id} tone={entry.side.type === 'work' ? 'cool' : 'warm'}>
              <h3>{entry.name}</h3>
              <Side side={entry.side.type} />
            </Note>
          ))}
        </NoteGrid>
      )}
    </section>
  )
}

function Side({ side }: { side: Schemas['BoardEntry']['side']['type'] }) {
  const { t } = useTranslation()
  return (
    <span className={`${styles.side} ${styles[side]}`}>
      <Icon name={side === 'work' ? 'sword' : 'lute'} />
      {t(`side.${side}`)}
    </span>
  )
}
