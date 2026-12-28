import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { api, type ProfileRuleCode, type Schemas } from '../api/client'
import { ApiError, request } from '../api/request'
import { Button } from '../design/Button'
import { Notice } from '../design/Notice'
import { SelectField } from '../design/SelectField'
import { Sheet } from '../design/Sheet'
import { TextField } from '../design/TextField'
import { Loaded } from '../state/Loaded'
import { useShowNews } from '../state/newsContext'
import { ProblemText } from '../state/ProblemText'
import { useRefresh } from '../state/useRefresh'
import { useSingleMutation } from '../state/useSingleMutation'
import styles from './ProfileView.module.css'

type Profile = Schemas['ProfileResponse']

const PROFILE = ['profile']

/** When the day of the user begins, and in which time zone. */
export function DaySettings() {
  const { t } = useTranslation()
  const profile = useQuery({
    queryKey: PROFILE,
    queryFn: () => request(api.GET('/api/profile')),
  })
  return (
    <Loaded query={profile} loading={t('profile.loading')}>
      {(saved) => <DayForm saved={saved} />}
    </Loaded>
  )
}

function DayForm({ saved }: { saved: Profile }) {
  const { t } = useTranslation(['texts', 'errors'])
  const queryClient = useQueryClient()
  const refresh = useRefresh()
  const showNews = useShowNews()
  const [changes, setChanges] = useState<Partial<Profile>>({})
  // The API adds seconds, which the field would show.
  const profile = { ...saved, day_start: saved.day_start.slice(0, 5), ...changes }
  const deviceZone = Intl.DateTimeFormat().resolvedOptions().timeZone

  const save = useSingleMutation({
    mutationKey: ['profile'],
    mutationFn: (body: Profile) => request(api.PUT('/api/profile', { body })),
    onSuccess: async (now) => {
      // An older answer that is still on its way would bring back the old values.
      await queryClient.cancelQueries({ queryKey: PROFILE })
      queryClient.setQueryData(PROFILE, now)
      setChanges({})
      showNews(t('profile.saved'))
    },
    // It can be another day now.
    onSettled: refresh,
  })

  const refused = refusedField(save.error)
  const errorOf = (field: keyof Profile, code: ProfileRuleCode) =>
    refused === field ? t(`errors:${code}`) : undefined
  const change = (more: Partial<Profile>) => {
    save.reset()
    setChanges((before) => ({ ...before, ...more }))
  }

  return (
    <Sheet>
      <h2>{t('profile.day')}</h2>
      <form
        noValidate
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault()
          save.mutate(profile)
        }}
      >
        <SelectField
          label={t('profile.time_zone')}
          value={profile.time_zone}
          options={timeZones(saved.time_zone, deviceZone)}
          onChange={(time_zone) => change({ time_zone })}
          error={errorOf('time_zone', 'profile.unknown_time_zone')}
        />
        {profile.time_zone !== deviceZone && (
          <div className={styles.suggestion}>
            <p>{t('profile.device_zone', { zone: readable(deviceZone) })}</p>
            <Button quiet onClick={() => change({ time_zone: deviceZone })}>
              {t('profile.use_device_zone')}
            </Button>
          </div>
        )}
        <TextField
          type="time"
          label={t('profile.day_start')}
          hint={t('profile.day_start_hint')}
          value={profile.day_start}
          onChange={(day_start) => change({ day_start })}
          error={errorOf('day_start', 'profile.invalid_day_start')}
        />
        <p>{t('profile.day_change_hint')}</p>
        <Notice inPlace>
          {save.isError && !refused && <ProblemText error={save.error} />}
        </Notice>
        <div>
          <Button submit disabled={save.isPending}>
            {t('profile.save')}
          </Button>
        </div>
      </form>
    </Sheet>
  )
}

/** Which field the API complains about, if it is one of them. */
function refusedField(error: Error | null): keyof Profile | undefined {
  const invalid = error instanceof ApiError ? error.invalid : []
  return (['time_zone', 'day_start'] as const).find((field) =>
    invalid.some(({ loc }) => loc.includes(field)),
  )
}

const readable = (zone: string) => zone.replaceAll('_', ' ')

/** All that the browser knows. It can leave out the ones that are in use, like UTC. */
function timeZones(...inUse: string[]) {
  return [...new Set([...Intl.supportedValuesOf('timeZone'), ...inUse])]
    .sort()
    .map((zone) => ({ value: zone, label: readable(zone) }))
}
