import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'
import { Dialog } from '../design/Dialog'
import { IdeaForm } from './IdeaForm'
import { LogForm } from './LogForm'
import styles from './create.module.css'

/** Writing down an idea and logging what is already done, from every view. */
export function QuickActions() {
  const { t } = useTranslation()
  const [open, setOpen] = useState<'idea' | 'log' | null>(null)
  const close = () => setOpen(null)
  return (
    <div className={styles.buttons}>
      <Button onWood icon="plus" onClick={() => setOpen('idea')}>
        {t('idea.title')}
      </Button>
      <Button onWood icon="check" onClick={() => setOpen('log')}>
        {t('log.title')}
      </Button>
      <Dialog title={t('idea.title')} open={open === 'idea'} onClose={close}>
        <IdeaForm onClose={close} />
      </Dialog>
      <Dialog title={t('log.title')} open={open === 'log'} onClose={close}>
        <LogForm onClose={close} />
      </Dialog>
    </div>
  )
}
