import { errors } from '../i18n/de'
import type { ErrorCode, InvalidInput } from './client'

/** A code from the API, or one of the cases in which there is none. */
export type Problem = ErrorCode | 'connection' | 'site_password' | 'unexpected'

export class ApiError extends Error {
  readonly problem: Problem
  /** What the API did not accept about the input, and where. */
  readonly invalid: InvalidInput[]
  /** How long the API wants us to wait before the next attempt, if it says so. */
  readonly retryAfterSeconds: number | null

  constructor(
    problem: Problem,
    cause?: unknown,
    invalid: InvalidInput[] = [],
    retryAfterSeconds: number | null = null,
  ) {
    super(problem, { cause })
    this.problem = problem
    this.invalid = invalid
    this.retryAfterSeconds = retryAfterSeconds
  }
}

// What Caddy answers while the API is not running.
const GATEWAY_ERRORS = [502, 503, 504]

function problemOf(error: unknown, status: number): Problem {
  if (typeof error === 'object' && error !== null && 'detail' in error) {
    const { detail } = error
    // The API can be newer than the page in the browser and send an unknown code.
    if (typeof detail === 'string' && Object.hasOwn(errors, detail)) {
      return detail as ErrorCode
    }
    return 'unexpected'
  }
  if (status === 401) {
    // Without a code it comes from Caddy, which wants the password of the site.
    return 'site_password'
  }
  return GATEWAY_ERRORS.includes(status) ? 'connection' : 'unexpected'
}

function retryAfter(response: Response): number | null {
  const seconds = Number(response.headers.get('Retry-After'))
  return seconds > 0 ? seconds : null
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
    throw new ApiError(
      problemOf(error, response.status),
      error,
      invalidInput(error),
      retryAfter(response),
    )
  }
  return result.data as T
}
