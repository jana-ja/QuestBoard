import { errors } from '../i18n/de'
import type { ErrorCode, InvalidInput } from './client'

/** A code from the API, or one of the cases in which there is none. */
export type Problem = ErrorCode | 'connection' | 'signed_out' | 'unexpected'

export class ApiError extends Error {
  readonly problem: Problem
  /** What the API did not accept about the input, and where. */
  readonly invalid: InvalidInput[]

  constructor(problem: Problem, cause?: unknown, invalid: InvalidInput[] = []) {
    super(problem, { cause })
    this.problem = problem
    this.invalid = invalid
  }
}

// What Caddy answers while the API is not running.
const GATEWAY_ERRORS = [502, 503, 504]

function problemOf(error: unknown, status: number): Problem {
  if (status === 401) {
    // Caddy wants the password of the site. The API also answers with 401 when there is
    // no session, but not before the login page exists (#104).
    return 'signed_out'
  }
  if (typeof error === 'object' && error !== null && 'detail' in error) {
    const { detail } = error
    // The API can be newer than the page in the browser and send an unknown code.
    if (typeof detail === 'string' && Object.hasOwn(errors, detail)) {
      return detail as ErrorCode
    }
    return 'unexpected'
  }
  return GATEWAY_ERRORS.includes(status) ? 'connection' : 'unexpected'
}

function invalidInput(error: unknown): InvalidInput[] {
  if (typeof error === 'object' && error !== null && 'detail' in error) {
    return Array.isArray(error.detail) ? (error.detail as InvalidInput[]) : []
  }
  return []
}

/** Turns a call of the API client into its data, or throws an ApiError. */
export async function request<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result
  try {
    result = await call
  } catch (error) {
    // fetch reports a missing connection as a TypeError.
    throw new ApiError(error instanceof TypeError ? 'connection' : 'unexpected', error)
  }
  if (!result.response.ok) {
    const { error, response } = result
    throw new ApiError(problemOf(error, response.status), error, invalidInput(error))
  }
  return result.data as T
}
