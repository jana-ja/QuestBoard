import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'
import { Dialog } from '../design/Dialog'
import { IdeaForm } from './IdeaForm'
import { LogForm } from './LogForm'
import { QuestWizard } from './QuestWizard'
import styles from './create.module.css'

/** Creating a quest, writing down an idea and logging what is already done, from every view. */
export function QuickActions() {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'quest' | 'idea' | 'log' | null>(null)
  const close = () => setOpen(null)
  return (
    <div className={styles.buttons}>
      <Button onWood icon="plus" onClick={() => setOpen('quest')}>
        {t('create.title')}
      </Button>
      <Button onWood icon="spark" onClick={() => setOpen('idea')}>
        {t('idea.title')}
      </Button>
      <Button onWood icon="check" onClick={() => setOpen('log')}>
        {t('log.title')}
      </Button>
      <Dialog title={t('create.title')} open={open === 'quest'} onClose={close}>
        <QuestWizard onClose={close} />
      </Dialog>
      <Dialog title={t('idea.title')} open={open === 'idea'} onClose={close}>
        <IdeaForm onClose={close} />
      </Dialog>
      <Dialog title={t('log.title')} open={open === 'log'} onClose={close}>
        <LogForm onClose={close} />
      </Dialog>
    </div>
  )
}
