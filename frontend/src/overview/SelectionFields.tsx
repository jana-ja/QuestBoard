import { useTranslation } from 'react-i18next'

import { SelectField } from '../design/SelectField'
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
    </div>
  )
}

interface PickProps<Value extends string> {
  label: string
  value: Value
  options: { value: Value; label: string }[]
  onPick: (value: Value) => void
}

/** A SelectField that knows its values, not only that they are text. */
function Pick<Value extends string>({ label, value, options, onPick }: PickProps<Value>) {
  return (
    <SelectField
      label={label}
      value={value}
      options={options}
      onChange={(text) => {
        const picked = options.find((option) => option.value === text)
        if (picked) {
          onPick(picked.value)
        }
      }}
    />
  )
}
