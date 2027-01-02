import styles from './Icon.module.css'

// Drawn for this project, on a 24 × 24 grid.
const paths = {
  back: 'M9 6l-5 5 5 5 M4 11h10a5 5 0 0 1 0 10h-2',
  campfire:
    'M12 3c1 3 4 4.5 4 8a4 4 0 0 1-8 0c0-1.5.7-2.5 1.5-3.5.5 1 1 1.5 1.5 1.5C11.5 7 11 5 12 3z M4 21l16-4 M4 17l16 4',
  check: 'M5 13l4.5 4.5L19 7',
  compass: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M15.5 8.5l-2 5-5 2 2-5z',
  crown: 'M5 17V8l4 3.5L12 6l3 5.5L19 8v9z',
  flag: 'M6 21V4 M6 5h12l-3 4 3 4H6',
  hammer: 'M5 4h14v6H5z M10.5 10v11h3V10',
  hourglass: 'M6 3h12 M6 21h12 M7 3c0 5 5 6 5 9s-5 4-5 9 M17 3c0 5-5 6-5 9s5 4 5 9',
  key: 'M8 3a4.5 4.5 0 1 0 0 9a4.5 4.5 0 1 0 0-9z M11.2 10.7L20 19.5 M15.5 15l-2.5 2.5 M18.5 18L16 20.5',
  leaf: 'M12 20C6 18 3.5 14 4 9.5 4.3 6.5 7 4.5 9.5 5.5c1.2.5 2 1.3 2.5 2.5.5-1.2 1.3-2 2.5-2.5 2.5-1 5.2 1 5.5 4 .5 4.5-2 8.5-8 10.5z M12 22V8 M12 16l4-3.5 M12 16l-4-3.5',
  lute: 'M13 11c2 2.5 1.5 6-1 8s-6 2-7.5.5S3 14.5 5 12s5.5-3 8-1z M12 12l7-7 M17.5 3.5l3 3 M8 14.5l1.5 1.5',
  moon: 'M19 14.5A8 8 0 1 1 9.5 5a6.5 6.5 0 0 0 9.5 9.5z',
  person: 'M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8z M4 21c0-4.5 3.5-6.5 8-6.5s8 2 8 6.5',
  plus: 'M12 5v14 M5 12h14',
  previous: 'M14 5l-7 7 7 7',
  repeat:
    'M4 12a8 8 0 0 1 14-5.3L20 9 M20 4v5h-5 M20 12a8 8 0 0 1-14 5.3L4 15 M4 20v-5h5',
  silence: 'M4 10v4h4l5 4V6L8 10z M17 10l4 4 M21 10l-4 4',
  sound: 'M4 10v4h4l5 4V6L8 10z M16.5 9a4 4 0 0 1 0 6 M19 6.5a8 8 0 0 1 0 11',
  spark: 'M12 3v6 M12 15v6 M3 12h6 M15 12h6 M6 6l3 3 M18 6l-3 3 M6 18l3-3 M18 18l-3-3',
  sword: 'M20 4l-1 4-8.5 8.5-3-3L16 5z M6 12l6 6 M8.5 15.5L4 20',
  tower: 'M5 4v5l2 2v10h10V11l2-2V4h-3.5v2.5h-2V4h-3v2.5h-2V4z M10 21v-4a2 2 0 0 1 4 0v4',
  tree: 'M12 3l4.5 6H14l4 5h-3l4 4.5H5L9 14H6l4-5H7.5z M12 18.5V22',
}

export type IconName = keyof typeof paths

/** Decoration only: the meaning always has to be there as text as well. */
export function Icon({ name }: { name: IconName }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={styles.icon}>
      <IconDrawing name={name} />
    </svg>
  )
}

/** Only the lines, to use an icon as a part of another picture. */
export function IconDrawing({ name }: { name: IconName }) {
  return <path d={paths[name]} />
}
