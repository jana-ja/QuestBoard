import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { useBoard } from '../board/useBoard'
import { Button } from '../design/Button'
import { Options } from '../design/Options'
import {
  bindingsFor,
  draftOf,
  EMPTY_DRAFT,
  RECURRENCES,
  SIDES,
  toRequest,
  withAnswers,
  type Draft,
} from '../quest/draft'
import { QuestForm } from '../quest/QuestForm'
import type { Quest } from '../quest/useQuests'
import { useShowNews } from '../state/newsContext'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'

/** The same form as for a new quest, with the three questions as fields in it. */
export function EditQuest({ quest, onClose }: { quest: Quest; onClose: () => void }) {
  const { t } = useTranslation()
  const refresh = useRefresh()
  const showNews = useShowNews()
  const today = useBoard().data?.today ?? ''
  const [changes, setChanges] = useState<Partial<Draft>>({})
  const draft: Draft = { ...EMPTY_DRAFT, anchor: today, ...draftOf(quest), ...changes }

  const change = (more: Partial<Draft>) => setChanges((before) => ({ ...before, ...more }))
  const answer = (answers: Parameters<typeof withAnswers>[1]) =>
    change(withAnswers(draft, answers))

  const save = useSingleMutation({
    mutationKey: ['edit'],
    mutationFn: (edited: Draft) =>
      request(
        api.PATCH('/api/quests/{quest_id}', {
          params: { path: { quest_id: quest.id } },
          body: toRequest(edited),
        }),
      ),
    onSuccess: ({ name }) => {
      showNews(t('edit.saved', { name }))
      onClose()
    },
    onSettled: refresh,
  })

  return (
    <QuestForm
      draft={draft}
      onChange={change}
      onSubmit={() => save.mutate(draft)}
      submitLabel={t('edit.save')}
      busy={save.isPending}
      error={save.error}
      answers={
        <>
          <Options
            label={t('create.side')}
            value={draft.side}
            options={SIDES.map((value) => ({ value, label: t(`create.side.${value}`) }))}
            onChange={(side) => answer({ side })}
          />
          <Options
            label={t('create.recurrence')}
            value={draft.recurrence}
            options={RECURRENCES.map((value) => ({
              value,
              label: t(`create.recurrence.${value}`),
            }))}
            onChange={(recurrence) => answer({ recurrence })}
          />
          <Options
            label={t('create.binding')}
            value={draft.binding}
            options={bindingsFor(draft).map((value) => ({
              value,
              label: t(`create.binding.${value}`),
            }))}
            onChange={(binding) => answer({ binding })}
          />
        </>
      }
    >
      <Button quiet onClick={onClose}>
        {t('create.cancel')}
      </Button>
    </QuestForm>
  )
}
