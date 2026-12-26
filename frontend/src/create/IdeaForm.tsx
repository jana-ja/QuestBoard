import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api } from '../api/client'
import { request } from '../api/request'
import { Button } from '../design/Button'
import { TextField } from '../design/TextField'
import { ProblemText } from '../state/ProblemText'
import { useRefresh } from '../state/useRefresh'
import styles from './create.module.css'
import { NAME_LENGTH } from './nameLength'

/** Only a name, everything else is up to the API. Stays open for the next idea. */
export function IdeaForm({ onClose }: { onClose: () => void }) {
  const { t } = useTranslation()
  const queryClient = useQueryClient()
  const refresh = useRefresh()
  const [name, setName] = useState('')
  const field = useRef<HTMLInputElement>(null)

  const save = useMutation({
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
        // Enter twice can be faster than the field becoming read-only.
        if (name.trim() && !queryClient.isMutating({ mutationKey: ['idea'] })) {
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
      <div className={styles.actions}>
        <Button submit disabled={!name.trim() || save.isPending}>
          {t('idea.save')}
        </Button>
        <Button quiet onClick={onClose}>
          {t('idea.close')}
        </Button>
      </div>
      <p role="status">
        {save.isSuccess && t('idea.saved', { name: save.data.name })}
        {save.isError && <ProblemText error={save.error} />}
      </p>
    </form>
  )
}
