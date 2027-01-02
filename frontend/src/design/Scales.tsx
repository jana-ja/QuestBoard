import { useId } from 'react'

import { IconDrawing, type IconName } from './Icon'
import styles from './Scales.module.css'

interface Pan {
  icon: IconName
  /** How full it is, from 0 to 1. */
  fill: number
}

interface ScalesProps {
  /** From -1 (left is down) to 1 (right is down). */
  tilt: number
  left: Pan
  right: Pan
}

const MAX_DEGREES = 28
const ARM = 36
const DEPTH = 13

/** A pair of scales. Decoration only: what it means has to be there as text as well. */
export function Scales({ tilt, left, right }: ScalesProps) {
  const degrees = tilt * MAX_DEGREES
  const angle = (degrees * Math.PI) / 180
  // Where the right end of the beam is, seen from the middle. The left one mirrors it.
  const reach = ARM * Math.cos(angle)
  const drop = ARM * Math.sin(angle)
  return (
    <svg aria-hidden="true" viewBox="0 0 110 80" className={styles.scales}>
      <path d="M55 18V75 M41 76H69" />
      <g className={styles.moving} style={{ transform: `rotate(${degrees}deg)` }}>
        <path d={`M${55 - ARM} 18H${55 + ARM}`} />
      </g>
      <circle cx="55" cy="18" r="3" className={styles.joint} />
      <HangingPan pan={left} x={55 - reach} drop={-drop} tone={styles.left} />
      <HangingPan pan={right} x={55 + reach} drop={drop} tone={styles.right} />
    </svg>
  )
}

interface HangingPanProps {
  pan: Pan
  x: number
  drop: number
  tone: string
}

function HangingPan({ pan, x, drop, tone }: HangingPanProps) {
  const bowl = useId()
  return (
    <g className={styles.moving} style={{ transform: `translate(${x}px, ${18 + drop}px)` }}>
      <path d="M0 0L-15 28 M0 0L15 28" className={styles.cord} />
      <g transform="translate(-7.5 11) scale(0.625)">
        <IconDrawing name={pan.icon} />
      </g>
      <clipPath id={bowl}>
        <path d={`M-16 28A16 ${DEPTH} 0 0 0 16 28Z`} />
      </clipPath>
      <g clipPath={`url(#${bowl})`}>
        <rect
          x="-16"
          y="28"
          width="32"
          height={DEPTH}
          className={`${styles.moving} ${styles.content} ${tone}`}
          style={{ transform: `translateY(${(1 - pan.fill) * DEPTH}px)` }}
        />
      </g>
      <path d={`M-16 28A16 ${DEPTH} 0 0 0 16 28Z`} />
    </g>
  )
}
