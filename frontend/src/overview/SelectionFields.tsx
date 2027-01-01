import { useTranslation } from 'react-i18next'

import { Checkbox } from '../design/Checkbox'
import { SelectField } from '../design/SelectField'
import { useGuilds } from '../quest/useGuilds'
import { useSelection, type Selection } from './selection'
import styles from './SelectionFields.module.css'

const RECURRENCES: Selection['recurrence'][] = ['all', 'once', 'cooldown', 'fixed']
const SIDES: Selection['side'][] = ['all', 'work', 'fun']
const SORTINGS: Selection['sortBy'][] = ['created', 'name', 'rhythm']
const DIRECTIONS: Selection['direction'][] = ['ascending', 'descending']

/** Which quests to show, and in which order. */
export function SelectionFields() {
  const { t } = useTranslation()
  const { selection, change } = useSelection()
  const guilds = useGuilds().data ?? []
  return (
    <div className={styles.fields}>
      <Pick
        label={t('filter.recurrence')}
        value={selection.recurrence}
        options={RECURRENCES.map((value) => ({ value, label: t(`filter.recurrence.${value}`) }))}
        onPick={(recurrence) => change({ recurrence })}
      />
      <Pick
        label={t('filter.side')}
        value={selection.side}
        options={SIDES.map((value) => ({
          value,
          label: value === 'all' ? t('filter.side.all') : t(`side.${value}`),
        }))}
        onPick={(side) => change({ side })}
      />
      <div className={styles.guild}>
        <Pick
          label={t('filter.guild')}
          value={selection.guild}
          options={[
            { value: 'all', label: t('filter.guild.all') },
            { value: 'none', label: t('filter.guild.none') },
          ]}
          groups={guilds.map(({ guild, branches }) => ({
            label: t('guild.with_area', {
              guild: t(`guild.${guild}`),
              area: t(`guild.${guild}.area`),
            }),
            options: [
              { value: guild, label: t('filter.guild.whole', { guild: t(`guild.${guild}`) }) },
              ...branches.map((branch) => ({ value: branch, label: t(`branch.${branch}`) })),
            ],
          }))}
          onPick={(guild) => change({ guild })}
        />
      </div>
      <Pick
        label={t('sort.by')}
        value={selection.sortBy}
        options={SORTINGS.map((value) => ({ value, label: t(`sort.by.${value}`) }))}
        // Start with what one usually wants: the newest, but A before Z.
        onPick={(sortBy) =>
          change({ sortBy, direction: sortBy === 'created' ? 'descending' : 'ascending' })
        }
      />
      <Pick
        label={t('sort.direction')}
        value={selection.direction}
        options={DIRECTIONS.map((value) => ({ value, label: t(`sort.direction.${value}`) }))}
        onPick={(direction) => change({ direction })}
      />
      <div className={styles.grouped}>
        <Checkbox
          label={t('filter.grouped')}
          checked={selection.grouped}
          onChange={(grouped) => change({ grouped })}
        />
      </div>
    </div>
  )
}

interface PickOption<Value extends string> {
  value: Value
  label: string
}

interface PickProps<Value extends string> {
  label: string
  value: Value
  options: PickOption<Value>[]
  groups?: { label: string; options: PickOption<Value>[] }[]
  onPick: (value: Value) => void
}

/** A SelectField that knows its values, not only that they are text. */
function Pick<Value extends string>({
  label,
  value,
  options,
  groups = [],
  onPick,
}: PickProps<Value>) {
  const all = [...options, ...groups.flatMap((group) => group.options)]
  return (
    <SelectField
      label={label}
      value={value}
      options={options}
      groups={groups}
      onChange={(text) => {
        const picked = all.find((option) => option.value === text)
        if (picked) {
          onPick(picked.value)
        }
      }}
    />
  )
}
