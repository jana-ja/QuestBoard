import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import styles from '../quest/entry.module.css'
import type { Quest } from '../quest/useQuests'
import { useShowNews } from '../state/newsContext'
import { ProblemText } from '../state/ProblemText'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'

/** Asks first: there is no way back. */
export function DeleteQuest({ quest, onClose }: { quest: Quest; onClose: () => void }) {
  const { t } = useTranslation()
  const refresh = useRefresh()
  const showNews = useShowNews()

  const remove = useSingleMutation({
    mutationKey: ['delete'],
    mutationFn: (quest: Quest) =>
      request(api.DELETE('/api/quests/{quest_id}', { params: { path: { quest_id: quest.id } } })),
    onSuccess: () => {
      showNews(t('delete.deleted', { name: quest.name }))
      onClose()
    },
    onSettled: refresh,
  })

  return (
    <>
      <p>{t('delete.text', { name: quest.name })}</p>
      <Notice inPlace>{remove.isError && <ProblemText error={remove.error} />}</Notice>
      <div className={styles.actions}>
        {/* First, so that it has the focus and Enter does no harm. */}
        <Button quiet onClick={onClose}>
          {t('delete.keep')}
        </Button>
        <Button disabled={remove.isPending} onClick={() => remove.mutate(quest)}>
          {t('delete.confirm')}
        </Button>
      </div>
    </>
  )
}
