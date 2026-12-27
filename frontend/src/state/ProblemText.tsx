import { useProblemText } from './useProblemText'

/** An error in the language of the user. */
export function ProblemText({ error }: { error: Error }) {
  const problemText = useProblemText()
  return problemText(error)
}
