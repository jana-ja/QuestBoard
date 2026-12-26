import { useEffect, useRef } from 'react'

import styles from './Question.module.css'

interface QuestionProps<Value extends string> {
  question: string
  options: { value: Value; label: string; hint: string }[]
  /** What was answered before. */
  answer: Value | null
  onAnswer: (value: Value) => void
}

/** One question with large answers. Choosing one is all it takes. */
export function Question<Value extends string>({
  question,
  options,
  answer,
  onAnswer,
}: QuestionProps<Value>) {
  const heading = useRef<HTMLHeadingElement>(null)
  // So that keyboard and screen reader continue here and not at the start of the page.
  useEffect(() => heading.current?.focus(), [question])

  return (
    <div className={styles.question}>
      <h3 ref={heading} tabIndex={-1}>
        {question}
      </h3>
      {options.map(({ value, label, hint }) => (
        <button
          key={value}
          type="button"
          aria-pressed={value === answer}
          className={styles.answer}
          onClick={() => onAnswer(value)}
        >
          <strong>{label}</strong>
          <span>{hint}</span>
        </button>
      ))}
    </div>
  )
}
