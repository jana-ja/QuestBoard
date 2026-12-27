/**
 * A short fanfare, computed in the browser: there is no recording to load and nothing to
 * license. Two short notes and a long one, like a herald's horn.
 */

let context: AudioContext | undefined
let ready: Promise<void> | undefined

/**
 * Browsers only allow sound if it was set up while the user was clicking. So this has to
 * run in the click, playing can come later.
 */
export function prepareSound(): void {
  context ??= new AudioContext()
  ready = context.resume()
}

const NOTES = [
  { frequency: 392, start: 0, length: 0.13 }, // G
  { frequency: 392, start: 0.15, length: 0.1 },
  { frequency: 523.3, start: 0.27, length: 0.55 }, // C
]

// Several horns: two that are slightly out of tune, and one a fourth below.
const HORNS = [
  { pitch: 1, volume: 0.16, brightness: 3200 },
  { pitch: 1.004, volume: 0.1, brightness: 2400 },
  { pitch: 0.75, volume: 0.08, brightness: 1800 },
]

/** Plays after the given seconds, or not at all if the browser does not allow it. */
export async function playFanfare(delay: number): Promise<void> {
  try {
    await ready // the server can be faster than the sound
  } catch {
    return // without sound the app works just as well
  }
  if (!context) {
    return
  }
  const start = context.currentTime + delay
  for (const note of NOTES) {
    for (const horn of HORNS) {
      blow(context, start + note.start, note.length, note.frequency * horn.pitch, horn)
    }
  }
}

function blow(
  audio: AudioContext,
  start: number,
  length: number,
  frequency: number,
  { volume, brightness }: { volume: number; brightness: number },
): void {
  const attack = 0.02
  const end = start + length

  const tone = audio.createOscillator()
  tone.type = 'sawtooth'
  tone.frequency.value = frequency

  // Brass gets brighter while the note starts and duller while it fades.
  const filter = audio.createBiquadFilter()
  filter.type = 'lowpass'
  filter.frequency.setValueAtTime(brightness * 0.35, start)
  filter.frequency.linearRampToValueAtTime(brightness, start + attack * 2)
  filter.frequency.linearRampToValueAtTime(brightness * 0.5, end)

  const loudness = audio.createGain()
  loudness.gain.setValueAtTime(0, start)
  loudness.gain.linearRampToValueAtTime(volume, start + attack)
  loudness.gain.setValueAtTime(volume, start + length * 0.6)
  loudness.gain.linearRampToValueAtTime(0, end)

  tone.connect(filter).connect(loudness).connect(audio.destination)
  tone.start(start)
  tone.stop(end)
}
