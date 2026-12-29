import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { Actions } from '../design/Actions'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import { TextField } from '../design/TextField'
import { NAME_LENGTH } from '../quest/nameLength'
import { ProblemText } from '../state/ProblemText'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'
import styles from './create.module.css'

/** Only a name, everything else is up to the API. Stays open for the next idea. */
export function IdeaForm({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  const refresh = useRefresh()
  const [name, setName] = useState('')
  const field = useRef<HTMLInputElement>(null)

  const save = useSingleMutation({
    mutationKey: ['idea'],
    mutationFn: (name: string) => request(api.POST('/api/quests', { body: { name } })),
    onSuccess: () => {
      setName('')
      field.current?.focus()
      void refresh() // the next idea does not have to wait for this
    },
  })

  return (
    <form
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault()
        if (name.trim()) {
          save.mutate(name)
        }
      }}
    >
      <TextField
        ref={field}
        label={t('idea.name')}
        value={name}
        onChange={setName}
        maxLength={NAME_LENGTH}
        readOnly={save.isPending}
      />
      <p className={styles.soft}>{t('idea.hint')}</p>
      <Actions>
        <Button quiet onClick={onClose}>
          {t('idea.close')}
        </Button>
        <Button submit disabled={!name.trim() || save.isPending}>
          {t('idea.save')}
        </Button>
      </Actions>
      <Notice inPlace>
        {save.isError ? (
          <ProblemText error={save.error} />
        ) : (
          save.isSuccess && t('idea.saved', { name: save.data.name })
        )}
      </Notice>
    </form>
  )
}
