import { errors } from '../i18n/de'
import type { ErrorCode } from './client'

/** A code from the API, or one of the two cases in which there is none. */
export type Problem = ErrorCode | 'connection' | 'unexpected'

export class ApiError extends Error {
  readonly problem: Problem

  constructor(problem: Problem, cause?: unknown) {
    super(problem, { cause })
    this.problem = problem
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
  return GATEWAY_ERRORS.includes(status) ? 'connection' : 'unexpected'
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
    throw new ApiError(problemOf(result.error, result.response.status), result.error)
  }
  return result.data as T
}
