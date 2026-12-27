import { useTranslation } from 'react-i18next'

import { Button } from '../design/Button'

/** Turns the sound on and off. */
export function SoundSwitch({ isOn, onToggle }: { isOn: boolean; onToggle: () => void }) {
  const { t } = useTranslation()
  return (
    <Button onWood icon={isOn ? 'sound' : 'silence'} checked={isOn} onClick={onToggle}>
      {t('sound.name')}
      {/* Screen readers already say it because it is a switch. */}
      <span aria-hidden="true">{t(isOn ? 'sound.on' : 'sound.off')}</span>
    </Button>
  )
}
