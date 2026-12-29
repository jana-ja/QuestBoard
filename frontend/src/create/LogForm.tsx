import { useEffect, useId, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api, type Schemas } from '../api/client'
import { request } from '../api/request'
import { Actions } from '../design/Actions'
import { Button } from '../design/Button'
import { Choice } from '../design/Choice'
import { Notice } from '../design/Notice'
import { SelectField } from '../design/SelectField'
import { TextField } from '../design/TextField'
import { useUnsavedInput } from '../design/unsavedInput'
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

/** One of the quests, or a new one for this side. */
type Picked = { type: 'existing'; id: string } | { type: 'new'; side: 'work' | 'fun' }

/** Something is already done: pick one of the quests or enter something new. */
export function LogForm({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation(['texts', 'errors'])
  const refresh = useRefresh()
  const showNews = useShowNews()
  const [text, setText] = useState('')
  const [lastPicked, setPicked] = useState<Picked | null>(null)
  const quests = useQuests()
  const day = useLogDay()
  const group = useId()
  const field = useRef<HTMLInputElement>(null)
  // Read by the browser when the dialog opens, otherwise it takes the first field.
  useEffect(() => field.current?.setAttribute('autofocus', ''), [])

  const log = useSingleMutation({
    mutationKey: ['log'],
    mutationFn: ({ body }: { body: LogRequest; dayInText: string }) =>
      request(api.POST('/api/log-afterwards', { body })),
    onMutate: () => showNews(null),
    onSuccess: (entry, { dayInText }) => {
      showNews(<Logged entry={entry} day={dayInText} />)
      onClose()
    },
    onSettled: refresh,
  })

  /** Only what is in view with this text can be picked. */
  const inView = (picked: Picked | null, text: string): Picked | null => {
    if (picked?.type === 'new') {
      return text.trim() ? picked : null
    }
    const quest = quests.data?.find(({ id }) => id === picked?.id)
    return quest && contains(quest.name, text) ? picked : null
  }
  const name = text.trim()
  const picked = inView(lastPicked, text)
  const canLog = picked !== null && day.value !== '' && !log.isPending
  useUnsavedInput(name !== '' || picked !== null || day.isPicked)
  const dayRefused = isDayRefused(log.error)

  const submit = () => {
    if (!canLog) {
      return
    }
    const body: LogRequest =
      picked.type === 'existing'
        ? { type: 'existing', done_on: day.value, quest_id: picked.id }
        : { type: 'new', done_on: day.value, quest: { name, side: { type: picked.side } } }
    log.mutate({ body, dayInText: day.inText })
  }

  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        submit()
      }}
    >
      <SelectField
        label={t('log.day')}
        value={day.value}
        options={day.options}
        onChange={day.pick}
        error={dayRefused ? t('errors:log.day_out_of_range') : undefined}
      />
      <TextField
        ref={field}
        label={t('log.name')}
        placeholder={t('log.name_placeholder')}
        value={text}
        onChange={(text) => {
          setText(text)
          setPicked(inView(picked, text)) // does not come back with the old text
        }}
        maxLength={NAME_LENGTH}
        readOnly={log.isPending}
      />
      <div role="radiogroup" aria-label={t('log.choice')} className={styles.form}>
        <div className={styles.newQuest}>
          <p id={`${group}-new`}>
            <strong>{name ? t('log.new', { name }) : t('log.new_empty')}</strong>
            <span className={styles.soft}>{name ? t('log.new_hint') : t('log.new_empty_hint')}</span>
          </p>
          {(['work', 'fun'] as const).map((side) => (
            <Choice
              key={side}
              name={group}
              label={t(`side.${side}`)}
              describedBy={`${group}-new`}
              checked={picked?.type === 'new' && picked.side === side}
              disabled={!name || log.isPending}
              onPick={() => setPicked({ type: 'new', side })}
            />
          ))}
        </div>
        <section className={styles.existing}>
          <h3>{t('log.existing')}</h3>
          <div className={styles.quests}>
            <Loaded query={day.query} loading={t('log.loading')}>
              {() => (
                <Loaded query={quests} loading={t('log.loading')}>
                  {(all) => (
                    <Existing
                      group={group}
                      quests={all.filter((quest) => contains(quest.name, text))}
                      pickedId={picked?.type === 'existing' ? picked.id : null}
                      disabled={log.isPending}
                      onPick={(id) => setPicked({ type: 'existing', id })}
                    />
                  )}
                </Loaded>
              )}
            </Loaded>
          </div>
        </section>
      </div>
      <Notice inPlace>
        {log.isError && !dayRefused && <ProblemText error={log.error} />}
      </Notice>
      <Actions>
        <Button quiet onClick={onClose}>
          {t('log.cancel')}
        </Button>
        <Button submit disabled={!canLog}>
          {t('log.save')}
        </Button>
      </Actions>
    </form>
  )
}

function contains(name: string, part: string): boolean {
  return name.toLocaleLowerCase().includes(part.trim().toLocaleLowerCase())
}

interface ExistingProps {
  group: string
  quests: Quest[]
  pickedId: string | null
  disabled: boolean
  onPick: (id: string) => void
}

function Existing({ group, quests, pickedId, disabled, onPick }: ExistingProps) {
  const { t } = useTranslation()
  if (quests.length === 0) {
    return <p className={styles.soft}>{t('log.nothing_found')}</p>
  }
  return (
    <ul aria-label={t('log.existing')}>
      {quests.map((quest) => (
        <li key={quest.id}>
          <label className={styles.quest}>
            <input
              type="radio"
              name={group}
              checked={quest.id === pickedId}
              disabled={disabled}
              onChange={() => onPick(quest.id)}
            />
            <div>
              <strong>{quest.name}</strong>
              <Facts>
                <SideFact side={quest.side} />
                <FunKindFact side={quest.side} />
              </Facts>
            </div>
          </label>
        </li>
      ))}
    </ul>
  )
}
