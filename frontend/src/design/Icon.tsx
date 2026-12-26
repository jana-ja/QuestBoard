import styles from './Icon.module.css'

// Drawn for this project, on a 24 × 24 grid.
const paths = {
  crown: 'M5 17V8l4 3.5L12 6l3 5.5L19 8v9z',
  lute: 'M13 11c2 2.5 1.5 6-1 8s-6 2-7.5.5S3 14.5 5 12s5.5-3 8-1z M12 12l7-7 M17.5 3.5l3 3 M8 14.5l1.5 1.5',
  sword: 'M20 4l-1 4-8.5 8.5-3-3L16 5z M6 12l6 6 M8.5 15.5L4 20',
}

/** Decoration only: the meaning always has to be there as text as well. */
export function Icon({ name }: { name: keyof typeof paths }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={styles.icon}>
      <path d={paths[name]} />
    </svg>
  )
}
