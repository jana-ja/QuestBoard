import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { useBoard } from '../board/useBoard'
import { Actions } from '../design/Actions'
import { Button } from '../design/Button'
import { Question } from '../design/Question'
import { useUnsavedInput } from '../design/unsavedInput'
import {
  bindingsFor,
  EMPTY_DRAFT,
  RECURRENCES,
  SIDES,
  toRequest,
  type BindingType,
  type Draft,
} from '../quest/draft'
import { QuestForm } from '../quest/QuestForm'
import { useShowNews } from '../state/newsContext'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'
import styles from './create.module.css'

type Step = 'side' | 'recurrence' | 'binding' | 'details'

/** Three questions, each depends on the ones before. Then the details. */
export function QuestWizard({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  const refresh = useRefresh()
  const showNews = useShowNews()
  // Answered and visited so far, the last one is on screen.
  const [steps, setSteps] = useState<Step[]>(['side'])
  const step = steps[steps.length - 1]
  const [changes, setChanges] = useState<Partial<Draft>>({})
  // A fixed schedule usually starts today, and only the API knows which day that is.
  const today = useBoard().data?.today ?? ''
  const draft: Draft = { ...EMPTY_DRAFT, anchor: today, ...changes }

  useUnsavedInput(Object.keys(changes).length > 0)

  const change = (more: Partial<Draft>) => setChanges((before) => ({ ...before, ...more }))
  const next = (answer: Partial<Draft>, following: Step) => {
    change(answer)
    setSteps([...steps, following])
  }

  const create = useSingleMutation({
    mutationKey: ['create'],
    mutationFn: (quest: Draft) => request(api.POST('/api/quests', { body: toRequest(quest) })),
    onSuccess: ({ name }) => {
      showNews(t('create.created', { name }))
      onClose()
    },
    onSettled: refresh,
  })

  const back = () => {
    create.reset() // the error belongs to what was sent
    setSteps(steps.slice(0, -1))
  }

  const backButton = steps.length > 1 && (
    <Button bare icon="previous" disabled={create.isPending} onClick={back}>
      {t('create.back')}
    </Button>
  )

  if (step === 'details') {
    return (
      <>
        <p className={styles.soft}>
          {[
            t(`create.side.${draft.side}`),
            t(`create.recurrence.${draft.recurrence}`),
            t(`create.binding.${draft.binding}`),
          ].join(' · ')}
        </p>
        <QuestForm
          draft={draft}
          onChange={change}
          onSubmit={() => create.mutate(draft)}
          onCancel={onClose}
          submitLabel={t('create.save')}
          busy={create.isPending}
          error={create.error}
          back={backButton}
        />
      </>
    )
  }

  return (
    <>
      {step === 'side' && (
        <Question
          question={t('create.side')}
          options={SIDES.map((value) => ({
            value,
            label: t(`create.side.${value}`),
            hint: t(`create.side.${value}_hint`),
          }))}
          answer={changes.side ?? null}
          onAnswer={(side) => next({ side }, 'recurrence')}
        />
      )}
      {step === 'recurrence' && (
        <Question
          question={t('create.recurrence')}
          options={RECURRENCES.map((value) => ({
            value,
            label: t(`create.recurrence.${value}`),
            hint: t(`create.recurrence.${value}_hint`),
          }))}
          answer={changes.recurrence ?? null}
          onAnswer={(recurrence) => {
            // With only one possible answer there is nothing to ask.
            const [first, ...others] = bindingsFor({ ...draft, recurrence })
            if (others.length > 0) {
              next({ recurrence }, 'binding')
            } else {
              next({ recurrence, binding: first }, 'details')
            }
          }}
        />
      )}
      {step === 'binding' && (
        <Question
          question={t('create.binding')}
          options={bindingsFor(draft).map((value: BindingType) => ({
            value,
            label: t(`create.binding.${value}`),
            hint: t(`create.binding.${value}_hint`),
          }))}
          answer={changes.binding ?? null}
          onAnswer={(binding) => next({ binding }, 'details')}
        />
      )}
      {backButton}
      <Actions>
        <Button quiet onClick={onClose}>
          {t('create.cancel')}
        </Button>
        {/* Already there, so that nothing moves later and the goal is in sight. */}
        <Button disabled>{t('create.save')}</Button>
      </Actions>
    </>
  )
}
