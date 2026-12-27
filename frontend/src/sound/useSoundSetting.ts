import { useState } from 'react'

const KEY = 'quest-board.sound'

/** Whether there is sound. Belongs to the device, not to the user: it stays in the browser. */
export function useSoundSetting() {
  const [isOn, setIsOn] = useState(read)
  function toggle() {
    setIsOn(!isOn)
    write(!isOn)
  }
  return { isOn, toggle }
}

// Some browsers refuse to store anything, for example in private mode. Then the setting
// lasts until the view is left.
function read(): boolean {
  try {
    return localStorage.getItem(KEY) !== 'off'
  } catch {
    return true
  }
}

function write(isOn: boolean): void {
  try {
    localStorage.setItem(KEY, isOn ? 'on' : 'off')
  } catch {
    // see above
  }
}
