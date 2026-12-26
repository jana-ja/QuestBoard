import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Button } from '../design/Button'
import { Icon } from '../design/Icon'
import { Notice } from '../design/Notice'
import { Seal } from '../design/Seal'
import { Sheet } from '../design/Sheet'
import { formatDay } from '../i18n'
import { View } from '../layout/View'
import { Fact, Facts, FunKindFact, SideFact, SizeBadge } from '../quest/facts'
import { Loaded } from '../state/Loaded'
import { useProblemText } from '../state/useProblemText'
import styles from './LogbookView.module.css'
import { TimeFacts } from './TimeFacts'
import { type LogbookEntry, useLogbookActions } from './useLogbookActions'

type Actions = ReturnType<typeof useLogbookActions>

export function LogbookView() {
  const { t } = useTranslation()
  const logbook = useQuery({
    queryKey: ['logbook'],
    queryFn: () => request(api.GET('/api/logbook')),
  })
  const actions = useLogbookActions()
  return (
    <View title={t('nav.logbook')}>
      <Loaded query={logbook} loading={t('logbook.loading')}>
        {(content) => <Content content={content} actions={actions} />}
      </Loaded>
      <News actions={actions} />
    </View>
  )
}

function Content({ content, actions }: { content: Schemas['LogbookResponse']; actions: Actions }) {
  const { t } = useTranslation()
  const { open, done_today, today } = content
  return (
    <>
      <p>{formatDay(today)}</p>
      <Sheet>
        <div className={styles.parts}>
          <section>
            <h2>{t('logbook.open')}</h2>
            {open.length === 0 ? (
              <NothingOpen dayIsDone={done_today.length > 0} />
            ) : (
              <ul>
                {open.map((entry) => (
                  <OpenEntry key={entry.instance_id} entry={entry} today={today} actions={actions} />
                ))}
              </ul>
            )}
          </section>
          <section>
            <h2>{t('logbook.done')}</h2>
            {done_today.length === 0 ? (
              <p className={styles.soft}>{t('logbook.done_empty')}</p>
            ) : (
              <ul>
                {done_today.map((entry) => (
                  <DoneEntry key={entry.instance_id} entry={entry} actions={actions} />
                ))}
              </ul>
            )}
          </section>
        </div>
      </Sheet>
    </>
  )
}

function NothingOpen({ dayIsDone }: { dayIsDone: boolean }) {
  const { t } = useTranslation()
  return (
    <div className={styles.nothing}>
      <h3>{t(dayIsDone ? 'logbook.all_done' : 'logbook.empty')}</h3>
      <p>{t(dayIsDone ? 'logbook.all_done_hint' : 'logbook.empty_hint')}</p>
      {!dayIsDone && <Link to="/board">{t('logbook.to_board')}</Link>}
    </div>
  )
}

interface OpenEntryProps {
  entry: LogbookEntry
  today: string
  actions: Actions
}

function OpenEntry({ entry, today, actions }: OpenEntryProps) {
  const { t } = useTranslation()
  const busy = actions.isBusy(entry)
  return (
    <li className={styles.entry}>
      {entry.is_main ? (
        <Seal />
      ) : (
        <span className={`${styles.emblem} ${styles[entry.side.type]}`}>
          <Icon name={entry.side.type === 'work' ? 'sword' : 'lute'} />
        </span>
      )}
      <div className={styles.about}>
        <div className={styles.name}>
          <h3>{entry.name}</h3>
          <SizeBadge size={entry.size} />
        </div>
        <Facts>
          <Fact>{t(entry.is_main ? 'quest.main' : 'quest.side')}</Fact>
          <SideFact side={entry.side} />
          <FunKindFact side={entry.side} />
          <TimeFacts entry={entry} today={today} />
        </Facts>
      </div>
      <div className={styles.actions}>
        {entry.can_return && (
          <Button quiet icon="back" disabled={busy} onClick={() => actions.act({ type: 'return', entry })}>
            {t('logbook.return')}
          </Button>
        )}
        <Button icon="check" disabled={busy} onClick={() => actions.act({ type: 'complete', entry })}>
          {t('logbook.complete')}
        </Button>
      </div>
    </li>
  )
}

function DoneEntry({ entry, actions }: { entry: LogbookEntry; actions: Actions }) {
  const { t } = useTranslation()
  return (
    <li className={styles.entry}>
      <div className={styles.about}>
        <s className={styles.soft}>{entry.name}</s>
        <Facts>
          <SideFact side={entry.side} />
        </Facts>
      </div>
      <Button quiet disabled={actions.isBusy(entry)} onClick={() => actions.act({ type: 'reopen', entry })}>
        {t('logbook.reopen')}
      </Button>
    </li>
  )
}

/** What the last action did, for a few seconds. */
function News({ actions: { news, act } }: { actions: Actions }) {
  const { t } = useTranslation()
  const problemText = useProblemText()
  if (news === null) {
    return <Notice />
  }
  if (news.type === 'refused') {
    return <Notice>{problemText(news.error)}</Notice>
  }
  const { type, entry } = news.action
  switch (type) {
    case 'complete':
      return (
        <Notice>
          {t('logbook.completed', { name: entry.name })}
          <Button onClick={() => act({ type: 'reopen', entry })}>{t('logbook.undo')}</Button>
        </Notice>
      )
    case 'return':
      return <Notice>{t('logbook.returned', { name: entry.name })}</Notice>
    case 'reopen':
      return <Notice /> // it is back in the list, that says enough
  }
}
