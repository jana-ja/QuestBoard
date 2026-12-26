import { test as base, expect, type Page } from '@playwright/test'

import type { ErrorCode, Schemas } from '../src/api/client'

type BoardEntry = Schemas['BoardEntry']
type LogbookEntry = Schemas['LogbookEntry']

// A Sunday. The view must take it from the API, not from the clock of the device.
export const TODAY = '2026-12-27'

/** Answers in place of the API. The types make sure that it answers like the real one. */
export class FakeApi {
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  async board(board: Partial<Schemas['BoardResponse']>) {
    await this.answer('board', 200, {
      today: TODAY,
      fixed: [],
      pool: [],
      ...board,
    } satisfies Schemas['BoardResponse'])
  }

  async logbook(logbook: Partial<Schemas['LogbookResponse']>) {
    await this.answer('logbook', 200, {
      today: TODAY,
      open: [],
      done_today: [],
      ...logbook,
    } satisfies Schemas['LogbookResponse'])
  }

  /** Accepts an action on a quest. Returns how often it was called. */
  async action(instanceId: string, action: 'accept' | 'complete' | 'return' | 'reopen') {
    let calls = 0
    await this.page.route(`**/api/instances/${instanceId}/${action}`, async (route) => {
      expect(route.request().method()).toBe('POST')
      calls += 1
      // The answer itself is not used, the view reads the logbook again.
      await (action === 'return'
        ? route.fulfill({ status: 204 })
        : route.fulfill({ json: logbookEntry({ instance_id: instanceId }) }))
    })
    return () => calls
  }

  async error(path: string, status: number, detail: ErrorCode) {
    await this.answer(path, status, { detail } satisfies Schemas['ErrorResponse'])
  }

  async answer(path: string, status: number, json: unknown) {
    await this.page.route(`**/api/${path}`, (route) => route.fulfill({ status, json }))
  }
}

export const test = base.extend<{ api: FakeApi }>({
  api: [
    async ({ page }, use) => {
      // Never reach a real API that happens to run on this machine.
      await page.route('**/api/**', (route) => route.abort())
      await use(new FakeApi(page))
    },
    { auto: true },
  ],
})

export { expect }

let lastId = 0

export function boardEntry(changes: Partial<BoardEntry> = {}): BoardEntry {
  lastId += 1
  return {
    instance_id: `instance-${lastId}`,
    quest_id: `quest-${lastId}`,
    name: 'Quest',
    side: { type: 'work' },
    size: 'm',
    recurrence: { type: 'once' },
    main_from: null,
    available_until: null,
    times_passed: null,
    ...changes,
  }
}

export function logbookEntry(changes: Partial<LogbookEntry> = {}): LogbookEntry {
  lastId += 1
  return {
    instance_id: `instance-${lastId}`,
    quest_id: `quest-${lastId}`,
    name: 'Quest',
    side: { type: 'work' },
    size: 'm',
    is_main: false,
    can_return: true,
    accepted_on: TODAY,
    due_date: null,
    is_overdue: false,
    available_until: null,
    completed_at: null,
    ...changes,
  }
}
