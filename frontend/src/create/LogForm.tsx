import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import { SelectField } from '../design/SelectField'
import { TextField } from '../design/TextField'
import { Facts, FunKindFact, SideFact } from '../quest/facts'
import { NAME_LENGTH } from '../quest/nameLength'
import { useQuests, type Quest } from '../quest/useQuests'
import { Loaded } from '../state/Loaded'
import { useShowNews } from '../state/newsContext'
import { ProblemText } from '../state/ProblemText'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'
import styles from './create.module.css'
import { Logged } from './Logged'
import { isDayRefused, useLogDay } from './useLogDay'

type LogRequest = Schemas['LogExistingQuest'] | Schemas['LogNewQuest']

/** Something is already done: pick one of the quests or enter something new. */
export function LogForm({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation(['texts', 'errors'])
  const refresh = useRefresh()
  const showNews = useShowNews()
  const [text, setText] = useState('')
  const name = text.trim()
  const quests = useQuests()
  const day = useLogDay()

  const log = useSingleMutation({
    mutationKey: ['log'],
    mutationFn: (body: LogRequest) => request(api.POST('/api/log-afterwards', { body })),
    onMutate: () => showNews(null),
    onSuccess: (entry) => {
      showNews(<Logged entry={entry} />)
      onClose()
    },
    onSettled: refresh,
  })

  const dayRefused = isDayRefused(log.error)

  const logNew = (side: 'work' | 'fun') =>
    log.mutate({ type: 'new', ...day.body, quest: { name, side: { type: side } } })

  return (
    <div className={styles.form}>
      <TextField label={t('log.name')} value={text} onChange={setText} maxLength={NAME_LENGTH} />
      <SelectField
        label={t('log.day')}
        value={day.value}
        options={day.options}
        onChange={day.pick}
        error={dayRefused ? t('errors:log.day_out_of_range') : undefined}
      />
      <Loaded query={quests} loading={t('log.loading')}>
        {(all) => (
          <Existing
            quests={all.filter((quest) => contains(quest.name, name))}
            disabled={log.isPending}
            onLog={(quest) => log.mutate({ type: 'existing', ...day.body, quest_id: quest.id })}
          />
        )}
      </Loaded>
      {name && (
        <section className={styles.form}>
          <p>{t('log.new', { name })}</p>
          <div className={styles.actions}>
            <Button icon="sword" disabled={log.isPending} onClick={() => logNew('work')}>
              {t('side.work')}
            </Button>
            <Button icon="lute" disabled={log.isPending} onClick={() => logNew('fun')}>
              {t('side.fun')}
            </Button>
          </div>
        </section>
      )}
      <Notice inPlace>
        {log.isError && !dayRefused && <ProblemText error={log.error} />}
      </Notice>
      <Button quiet onClick={onClose}>
        {t('log.close')}
      </Button>
    </div>
  )
}

function contains(name: string, part: string): boolean {
  return name.toLocaleLowerCase().includes(part.toLocaleLowerCase())
}

interface ExistingProps {
  quests: Quest[]
  disabled: boolean
  onLog: (quest: Quest) => void
}

function Existing({ quests, disabled, onLog }: ExistingProps) {
  const { t } = useTranslation()
  if (quests.length === 0) {
    return <p className={styles.soft}>{t('log.nothing_found')}</p>
  }
  return (
    <ul aria-label={t('log.existing')} className={styles.quests}>
      {quests.map((quest) => (
        <li key={quest.id} className={styles.quest}>
          <div>
            <h3>{quest.name}</h3>
            <Facts>
              <SideFact side={quest.side} />
              <FunKindFact side={quest.side} />
            </Facts>
          </div>
          <Button icon="check" disabled={disabled} onClick={() => onLog(quest)}>
            {t('log.done')}
          </Button>
        </li>
      ))}
    </ul>
  )
}
