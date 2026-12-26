import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { useBoard } from '../board/useBoard'
import { Button } from '../design/Button'
import { Dialog } from '../design/Dialog'
import { Sheet } from '../design/Sheet'
import { formatDate } from '../i18n'
import { View } from '../layout/View'
import { Accepted } from '../quest/Accepted'
import styles from '../quest/entry.module.css'
import {
  Fact,
  Facts,
  FunKindFact,
  MainFromFact,
  RecurrenceFact,
  SideFact,
  SizeBadge,
} from '../quest/facts'
import { useQuests, type Quest } from '../quest/useQuests'
import { Loaded } from '../state/Loaded'
import { useActions } from '../state/useActions'
import { DeleteQuest } from './DeleteQuest'
import { EditQuest } from './EditQuest'

/** All quests, whether they are on the board today or not. */
export function OverviewView() {
  const { t } = useTranslation()
  const quests = useQuests()
  // The dialogs are here and not in the list: it changes while one is still closing.
  const [open, setOpen] = useState<{ type: 'edit' | 'delete'; quest: Quest } | null>(null)
  const close = () => setOpen(null)
  return (
    <View title={t('nav.quests')}>
      <Loaded query={quests} loading={t('overview.loading')}>
        {(all) => (
          <Sheet>
            {all.length === 0 ? (
              <>
                <h2>{t('overview.empty')}</h2>
                <p>{t('overview.empty_hint')}</p>
              </>
            ) : (
              <Quests
                quests={all}
                onEdit={(quest) => setOpen({ type: 'edit', quest })}
                onDelete={(quest) => setOpen({ type: 'delete', quest })}
              />
            )}
          </Sheet>
        )}
      </Loaded>
      <Dialog title={t('edit.title')} open={open?.type === 'edit'} onClose={close}>
        {open && <EditQuest quest={open.quest} onClose={close} />}
      </Dialog>
      <Dialog title={t('delete.title')} open={open?.type === 'delete'} onClose={close}>
        {open && <DeleteQuest quest={open.quest} onClose={close} />}
      </Dialog>
    </View>
  )
}

interface QuestsProps {
  quests: Quest[]
  onEdit: (quest: Quest) => void
  onDelete: (quest: Quest) => void
}

function Quests({ quests, onEdit, onDelete }: QuestsProps) {
  const { t } = useTranslation()
  const { act, isBusy } = useActions(
    ({ entry }: { entry: Quest }) =>
      request(
        api.POST('/api/quests/{quest_id}/accept', { params: { path: { quest_id: entry.id } } }),
      ),
    ({ entry }) => <Accepted entry={entry} />,
  )
  return (
    <ul>
      {quests.map((quest) => (
        <li key={quest.id} className={styles.entry}>
          <div className={styles.about}>
            <div className={styles.name}>
              <h2>{quest.name}</h2>
              <SizeBadge size={quest.size} />
            </div>
            <QuestFacts quest={quest} />
          </div>
          <div className={styles.actions}>
            <Button quiet disabled={isBusy(quest)} onClick={() => onDelete(quest)}>
              {t('delete.open')}
            </Button>
            <Button quiet disabled={isBusy(quest)} onClick={() => onEdit(quest)}>
              {t('edit.open')}
            </Button>
            {quest.can_accept && (
              <Button disabled={isBusy(quest)} onClick={() => act({ entry: quest })}>
                {t('board.accept')}
              </Button>
            )}
          </div>
        </li>
      ))}
    </ul>
  )
}

function QuestFacts({ quest }: { quest: Quest }) {
  const { t } = useTranslation()
  const today = useBoard().data?.today
  const { side, binding, visible_from, due_date } = quest
  const isWaiting = visible_from !== null && (today === undefined || visible_from > today)
  return (
    <Facts>
      <Fact>{t(quest.is_main ? 'quest.main' : 'quest.side')}</Fact>
      <SideFact side={side} />
      <FunKindFact side={side} />
      <RecurrenceFact recurrence={quest.recurrence} />
      {binding.type === 'from' && !quest.is_main && <MainFromFact day={binding.date} />}
      {isWaiting && (
        <Fact tone="soft">{t('quest.visible_from', { day: formatDate(visible_from) })}</Fact>
      )}
      {due_date !== null && (
        <Fact tone="soft">{t('quest.due', { day: formatDate(due_date) })}</Fact>
      )}
    </Facts>
  )
}
