import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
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
import { EVERYTHING, select, useSelection } from './selection'
import { SelectionFields } from './SelectionFields'

/** All quests, whether they are on the board today or not. */
export function OverviewView() {
  const { t } = useTranslation()
  const quests = useQuests()
  const { selection } = useSelection()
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
              <>
                <SelectionFields />
                <Quests
                  quests={select(all, selection)}
                  onEdit={(quest) => setOpen({ type: 'edit', quest })}
                  onDelete={(quest) => setOpen({ type: 'delete', quest })}
                />
              </>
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
  if (quests.length === 0) {
    return <NothingFound />
  }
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
            <div className={styles.accept}>
              {quest.can_accept && (
                <Button wide disabled={isBusy(quest)} onClick={() => act({ entry: quest })}>
                  {t('board.accept')}
                </Button>
              )}
              {quest.blocked && <Reason blocked={quest.blocked} />}
            </div>
          </div>
        </li>
      ))}
    </ul>
  )
}

function NothingFound() {
  const { t } = useTranslation()
  const { change } = useSelection()
  return (
    <>
      <p role="status">{t('filter.nothing_found')}</p>
      <Button quiet onClick={() => change(EVERYTHING)}>
        {t('filter.show_all')}
      </Button>
    </>
  )
}

/** Stands where the button to accept would be. */
function Reason({ blocked }: { blocked: NonNullable<Quest['blocked']> }) {
  const { t } = useTranslation()
  const day = blocked.until ? formatDate(blocked.until) : ''
  return <p className={styles.reason}>{t(`blocked.${blocked.reason}`, { day })}</p>
}

function QuestFacts({ quest }: { quest: Quest }) {
  const { t } = useTranslation()
  const { side, binding, due_date } = quest
  return (
    <Facts>
      <Fact>{t(quest.is_main ? 'quest.main' : 'quest.side')}</Fact>
      <SideFact side={side} />
      <FunKindFact side={side} />
      <RecurrenceFact recurrence={quest.recurrence} />
      {binding.type === 'from' && !quest.is_main && <MainFromFact day={binding.date} />}
      {due_date !== null && (
        <Fact tone="soft">{t('quest.due', { day: formatDate(due_date) })}</Fact>
      )}
    </Facts>
  )
}
