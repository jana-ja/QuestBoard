import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Balance } from '../balance/Balance'
import { useUndoLogging } from '../create/useUndoLogging'
import { Book, BookPage } from '../design/Book'
import { Button } from '../design/Button'
import { Icon } from '../design/Icon'
import { Seal } from '../design/Seal'
import { formatDay } from '../i18n'
import { View } from '../layout/View'
import { ViewLink } from '../layout/ViewLink'
import entryStyles from '../quest/entry.module.css'
import { Fact, Facts, FunKindFact, GuildFacts, SideFact, SizeBadge } from '../quest/facts'
import { playFanfare, prepareSound } from '../sound/fanfare'
import { useSoundSetting } from '../sound/useSoundSetting'
import { Loaded } from '../state/Loaded'
import styles from './LogbookView.module.css'
import { SoundSwitch } from './SoundSwitch'
import { TimeFacts } from './TimeFacts'
import { type LogbookEntry, useLogbookActions } from './useLogbookActions'
import { useStamped } from './useStamped'

type Actions = ReturnType<typeof useLogbookActions>

// When the seal hits the paper, see the animation "press"
const SEAL_HITS_SECONDS = 0.17

export function LogbookView() {
  const { t } = useTranslation()
  const logbook = useQuery({
    queryKey: ['logbook'],
    queryFn: () => request(api.GET('/api/logbook')),
  })
  const sound = useSoundSetting()
  const stamped = useStamped()
  const actions = useLogbookActions(({ type, entry, place = 0 }) => {
    if (type === 'complete') {
      stamped.add(entry, place)
      if (sound.isOn) {
        void playFanfare(SEAL_HITS_SECONDS)
      }
    } else {
      stamped.remove(entry) // undone while the seal was still there
    }
  })
  function complete(entry: LogbookEntry, place: number) {
    if (sound.isOn) {
      prepareSound()
    }
    actions.act({ type: 'complete', entry, place })
  }
  return (
    <View
      fills
      title={t('nav.logbook')}
      beside={<SoundSwitch isOn={sound.isOn} onToggle={sound.toggle} />}
    >
      <Balance />
      <Loaded query={logbook} loading={t('logbook.loading')}>
        {(content) => (
          <Content
            content={content}
            rows={stamped.withStamped(content.open)}
            actions={actions}
            onComplete={complete}
            onSealed={stamped.remove}
          />
        )}
      </Loaded>
    </View>
  )
}

interface ContentProps {
  content: Schemas['LogbookResponse']
  rows: { entry: LogbookEntry; isStamped: boolean }[]
  actions: Actions
  onComplete: (entry: LogbookEntry, place: number) => void
  onSealed: (entry: LogbookEntry) => void
}

function Content({ content, rows, actions, onComplete, onSealed }: ContentProps) {
  const { t } = useTranslation()
  const { done_today, today } = content
  return (
    <>
      <p>{formatDay(today)}</p>
      <Book>
        <BookPage title={t('logbook.open')}>
          {rows.length === 0 ? (
            <NothingOpen dayIsDone={done_today.length > 0} />
          ) : (
            <ul>
              {rows.map(({ entry, isStamped }, place) => (
                <OpenEntry
                  key={entry.instance_id}
                  entry={entry}
                  today={today}
                  actions={actions}
                  isStamped={isStamped}
                  onComplete={() => onComplete(entry, place)}
                  onSealed={() => onSealed(entry)}
                />
              ))}
            </ul>
          )}
        </BookPage>
        <BookPage title={t('logbook.done')}>
          {done_today.length === 0 ? (
            <p className={styles.soft}>{t('logbook.done_empty')}</p>
          ) : (
            <ul>
              {done_today.map((entry) => (
                <DoneEntry key={entry.instance_id} entry={entry} today={today} actions={actions} />
              ))}
            </ul>
          )}
        </BookPage>
      </Book>
    </>
  )
}

function NothingOpen({ dayIsDone }: { dayIsDone: boolean }) {
  const { t } = useTranslation()
  return (
    <div className={styles.nothing}>
      <h3>{t(dayIsDone ? 'logbook.all_done' : 'logbook.empty')}</h3>
      <p>{t(dayIsDone ? 'logbook.all_done_hint' : 'logbook.empty_hint')}</p>
      {!dayIsDone && <ViewLink to="/board">{t('logbook.to_board')}</ViewLink>}
    </div>
  )
}

interface OpenEntryProps {
  entry: LogbookEntry
  today: string
  actions: Actions
  /** Just completed: it only stays to show the seal. */
  isStamped: boolean
  onComplete: () => void
  onSealed: () => void
}

function OpenEntry(props: OpenEntryProps) {
  const { t } = useTranslation()
  const { entry, today, actions, isStamped, onComplete, onSealed } = props
  const busy = actions.isBusy(entry)
  return (
    <li
      className={isStamped ? `${entryStyles.entry} ${styles.stamped}` : entryStyles.entry}
      // It is already in the other list and in the message below.
      aria-hidden={isStamped}
    >
      {entry.is_main ? (
        <Seal />
      ) : (
        <span className={`${styles.emblem} ${styles[entry.side.type]}`}>
          <Icon name={entry.side.type === 'work' ? 'sword' : 'lute'} />
        </span>
      )}
      <div className={entryStyles.about}>
        <div className={entryStyles.name}>
          <h3>{entry.name}</h3>
          <SizeBadge size={entry.size} />
        </div>
        <Facts>
          <Fact>{t(entry.is_main ? 'quest.main' : 'quest.side')}</Fact>
          <SideFact side={entry.side} />
          <FunKindFact side={entry.side} />
          <GuildFacts guilds={entry.guilds} />
          <TimeFacts entry={entry} today={today} />
        </Facts>
      </div>
      <div className={entryStyles.actions}>
        {entry.can_return && (
          <Button quiet icon="back" disabled={busy} onClick={() => actions.act({ type: 'return', entry })}>
            {t('logbook.return')}
          </Button>
        )}
        <Button icon="check" disabled={busy} onClick={onComplete}>
          {t('logbook.complete')}
        </Button>
      </div>
      {isStamped && (
        <div className={styles.press} onAnimationEnd={onSealed}>
          <Seal done />
        </div>
      )}
    </li>
  )
}

interface DoneEntryProps {
  entry: LogbookEntry
  today: string
  actions: Actions
}

function DoneEntry({ entry, today, actions }: DoneEntryProps) {
  const { t } = useTranslation()
  const undoLogging = useUndoLogging()
  const { done_on } = entry
  const busy = actions.isBusy(entry)
  return (
    <li className={entryStyles.entry}>
      <div className={entryStyles.about}>
        <s className={styles.soft}>{entry.name}</s>
        <Facts>
          <SideFact side={entry.side} />
          <GuildFacts guilds={entry.guilds} />
          {done_on !== null && done_on !== today && (
            <Fact tone="soft">{t('logbook.done_on', { day: formatDay(done_on) })}</Fact>
          )}
        </Facts>
      </div>
      {entry.undo === 'reopen' && (
        <Button quiet disabled={busy} onClick={() => actions.act({ type: 'reopen', entry })}>
          {t('logbook.reopen')}
        </Button>
      )}
      {entry.undo === 'undo_logging' && (
        <Button quiet disabled={busy} onClick={() => undoLogging(entry)}>
          {t('undo')}
        </Button>
      )}
    </li>
  )
}
