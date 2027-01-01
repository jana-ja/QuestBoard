import { useTranslation } from 'react-i18next'

import { ManyOptions } from '../design/ManyOptions'
import { ProblemText } from '../state/ProblemText'
import styles from './GuildsField.module.css'
import { useGuilds, type GuildBranch } from './useGuilds'

interface GuildsFieldProps {
  value: GuildBranch[]
  onChange: (branches: GuildBranch[]) => void
}

/** Pick any number of branches. Folded, so that the form stays short without them. */
export function GuildsField({ value, onChange }: GuildsFieldProps) {
  const { t } = useTranslation()
  const guilds = useGuilds()
  const chosen = value.map((branch) => t(`branch.${branch}`)).join(', ')
  return (
    <details className={styles.guilds}>
      <summary>
        <span className={styles.label}>{t('form.guilds')}</span>
        <span className={styles.chosen}>{chosen || t('form.guilds_none')}</span>
      </summary>
      <div className={styles.fields}>
        {guilds.isError && <ProblemText error={guilds.error} />}
        {guilds.data?.map(({ guild, branches }) => (
          <ManyOptions
            key={guild}
            label={t('guild.with_area', {
              guild: t(`guild.${guild}`),
              area: t(`guild.${guild}.area`),
            })}
            value={value}
            options={branches.map((branch) => ({ value: branch, label: t(`branch.${branch}`) }))}
            onChange={onChange}
          />
        ))}
      </div>
    </details>
  )
}
