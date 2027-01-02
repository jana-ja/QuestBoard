import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Balance } from '../balance/Balance'
import { Button } from '../design/Button'
import { Note, NoteGrid } from '../design/Note'
import { Sheet } from '../design/Sheet'
import { formatDay } from '../i18n'
import { View } from '../layout/View'
import { ViewLink } from '../layout/ViewLink'
import { Accepted } from '../quest/Accepted'
import {
  AvailableFact,
  Badge,
  Facts,
  FunKindFact,
  GuildFacts,
  MainFromFact,
  RecurrenceFact,
  SideFact,
  SizeBadge,
} from '../quest/facts'
import { Loaded } from '../state/Loaded'
import { useActions } from '../state/useActions'
import styles from './BoardView.module.css'
import { useBoard } from './useBoard'

type BoardEntry = Schemas['BoardEntry']
type Actions = ReturnType<typeof useBoardActions>

function useBoardActions() {
  return useActions(
    ({ entry }: { entry: BoardEntry }) =>
      request(
        api.POST('/api/instances/{instance_id}/accept', {
          params: { path: { instance_id: entry.instance_id } },
        }),
      ),
    ({ entry }) => <Accepted entry={entry} />,
  )
}

export function BoardView() {
  const { t } = useTranslation()
  const board = useBoard()
  const actions = useBoardActions()
  return (
    <View title={t('nav.board')}>
      <Balance />
      <Loaded query={board} loading={t('board.loading')}>
        {(content) => (
          <>
            <p>{formatDay(content.today)}</p>
            <Offers board={content} actions={actions} />
          </>
        )}
      </Loaded>
    </View>
  )
}

function Offers({ board, actions }: { board: Schemas['BoardResponse']; actions: Actions }) {
  const { t } = useTranslation()
  const { fixed, pool, today } = board
  if (fixed.length === 0 && pool.length === 0) {
    return (
      <Sheet>
        <h2>{t('board.empty')}</h2>
        <p>{t('board.empty_hint')}</p>
        <ViewLink to="/logbook">{t('board.to_logbook')}</ViewLink>
      </Sheet>
    )
  }
  return (
    <div className={styles.sides}>
      <section className={styles.offers}>
        <h2>{t('board.fixed')}</h2>
        {fixed.length === 0 && <p>{t('board.fixed_empty')}</p>}
        <NoteGrid>
          {fixed.map((entry) => (
            <Offer key={entry.instance_id} entry={entry} today={today} actions={actions}>
              {entry.times_passed !== null && t('board.skipped', { count: entry.times_passed })}
            </Offer>
          ))}
        </NoteGrid>
      </section>
      <section className={styles.offers}>
        <h2>{t('board.pool')}</h2>
        {pool.length === 0 && <p>{t('board.pool_empty')}</p>}
        <NoteGrid>
          {pool.map((entry) => (
            <Offer key={entry.instance_id} entry={entry} today={today} actions={actions}>
              {entry.times_passed !== null && t('board.offered', { count: entry.times_passed })}
            </Offer>
          ))}
        </NoteGrid>
      </section>
    </div>
  )
}

interface OfferProps {
  entry: BoardEntry
  today: string
  actions: Actions
  /** The badge, if the API sends a number for it. */
  children: string | false
}

function Offer({ entry, today, actions, children }: OfferProps) {
  const { t } = useTranslation()
  return (
    <Note tone={entry.side.type === 'work' ? 'cool' : 'warm'}>
      <div className={styles.name}>
        <h3>{entry.name}</h3>
        <SizeBadge size={entry.size} />
      </div>
      <Facts>
        <SideFact side={entry.side} />
        <FunKindFact side={entry.side} />
        <RecurrenceFact recurrence={entry.recurrence} />
        <GuildFacts guilds={entry.guilds} />
        {entry.main_from !== null && <MainFromFact day={entry.main_from} />}
        <AvailableFact until={entry.available_until} today={today} />
      </Facts>
      {children && <Badge>{children}</Badge>}
      <div className={styles.action}>
        <Button wide disabled={actions.isBusy(entry)} onClick={() => actions.act({ entry })}>
          {t('board.accept')}
        </Button>
      </div>
    </Note>
  )
}
