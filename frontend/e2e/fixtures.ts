import { test as base, expect, type Page } from '@playwright/test'

import type { ErrorCode, Schemas } from '../src/api/client'

type BoardEntry = Schemas['BoardEntry']
export type Quest = Schemas['QuestResponse']
type LogbookEntry = Schemas['LogbookEntry']
type Standing = Schemas['GuildStanding']
type Promotion = Schemas['PromotionResponse']

// A Sunday. The view must take it from the API, not from the clock of the device.
export const TODAY = '2026-12-27'

export const USERNAME = 'Alrik'
export const PASSWORD = 'correct horse battery'

const SIGNED_OUT = { detail: 'auth.signed_out' } satisfies Schemas['ErrorResponse']

const PROFILE = {
  time_zone: 'Europe/Berlin',
  day_start: '04:00:00',
} satisfies Schemas['ProfileResponse']

const DAYS = [27, 26, 25, 24, 23, 22, 21, 20].map((day) => `2026-12-${day}`)

const GUILDS = [
  { guild: 'household', branches: ['cleaning', 'house_and_yard'] },
  { guild: 'order', branches: ['paperwork', 'decluttering'] },
  { guild: 'body', branches: ['sport', 'health', 'self_care'] },
  { guild: 'creation', branches: ['craft', 'art'] },
  { guild: 'mind', branches: ['psyche', 'self_expression', 'leisure'] },
  { guild: 'community', branches: ['friends', 'family'] },
] satisfies Schemas['GuildResponse'][]

/** Answers in place of the API. The types make sure that it answers like the real one. */
export class FakeApi {
  /** Whether there is a session. Without one, reading and signing out is refused. */
  isSignedIn = true
  private readonly page: Page

  constructor(page: Page) {
    this.page = page
  }

  /** Signing in and out. Returns which of the calls that change something came. */
  async auth() {
    const calls: string[] = []
    const user = { username: USERNAME } satisfies Schemas['MeResponse']
    await this.page.route('**/api/auth/*', async (route) => {
      const action = new URL(route.request().url()).pathname.split('/').at(-1) ?? ''
      if (action === 'login') {
        const { username, password } = route.request().postDataJSON() as Schemas['LoginRequest']
        calls.push(action)
        this.isSignedIn = username === USERNAME && password === PASSWORD
        return route.fulfill(
          this.isSignedIn
            ? { json: user }
            : { status: 401, json: { detail: 'auth.wrong_credentials' } },
        )
      }
      if (!this.isSignedIn) {
        return route.fulfill({ status: 401, json: SIGNED_OUT })
      }
      if (action === 'me') {
        return route.fulfill({ json: user })
      }
      calls.push(action)
      this.isSignedIn = false
      return route.fulfill({ status: 204 })
    })
    return calls
  }

  /** The settings in the profile. Accepts changes and returns what was sent. */
  async profile(saved: Schemas['ProfileResponse'] = PROFILE) {
    const sent: unknown[] = []
    let profile = saved
    await this.page.route('**/api/profile', async (route) => {
      if (!this.isSignedIn) {
        return route.fulfill({ status: 401, json: SIGNED_OUT })
      }
      if (route.request().method() === 'PUT') {
        const { time_zone, day_start } = route.request().postDataJSON() as typeof saved
        sent.push({ time_zone, day_start })
        profile = { time_zone, day_start: `${day_start}:00` }
      }
      await route.fulfill({ json: profile })
    })
    return sent
  }

  async balance(balance: Partial<Schemas['BalanceResponse']> = {}) {
    await this.answer('balance', 200, {
      state: 'balance.even',
      tilt: 0,
      work: 0.5,
      fun: 0.5,
      board_helps: false,
      ...balance,
    } satisfies Schemas['BalanceResponse'])
  }

  /** What the user has achieved. Without changes, nothing in any guild. */
  async hero(changes: Partial<Record<Schemas['Guild'], Partial<Standing>>> = {}) {
    const guilds = GUILDS.map(({ guild }) => ({
      guild,
      points: 0,
      rank: null,
      next: { rank: 'newcomer' as const, at: 1, missing: 1 },
      ...changes[guild],
    }))
    await this.answer('hero', 200, { guilds } satisfies Schemas['HeroResponse'])
  }

  async guilds() {
    await this.answer('guilds', 200, GUILDS)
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
  async action(
    instanceId: string,
    action: 'accept' | 'complete' | 'reopen' | 'undo-logging',
    promotions: Promotion[] = [],
  ) {
    let calls = 0
    await this.page.route(`**/api/instances/${instanceId}/${action}`, async (route) => {
      expect(route.request().method()).toBe('POST')
      calls += 1
      // Only the promotions are used, the view reads the logbook again.
      await (action === 'undo-logging'
        ? route.fulfill({ status: 204 })
        : route.fulfill({
            json: { ...logbookEntry({ instance_id: instanceId }), promotions },
          }))
    })
    return () => calls
  }

  /** Accepts returning a quest. Returns how often it was called. */
  async returnQuest(instanceId: string, returnedTo: Schemas['ReturnedTo'] = 'board') {
    let calls = 0
    await this.page.route(`**/api/instances/${instanceId}/return`, async (route) => {
      expect(route.request().method()).toBe('POST')
      calls += 1
      const json = { returned_to: returnedTo } satisfies Schemas['ReturnResponse']
      await route.fulfill({ json })
    })
    return () => calls
  }

  /** The overview. Saves new quests as well and returns what was sent. */
  async quests(quests: Quest[]) {
    const created: unknown[] = []
    await this.page.route('**/api/quests', async (route) => {
      if (route.request().method() === 'GET') {
        return route.fulfill({ json: quests })
      }
      const body = route.request().postDataJSON() as { name: string }
      created.push(body)
      return route.fulfill({ status: 201, json: quest({ name: body.name }) })
    })
    return created
  }

  /** Accepts a quest from the overview. Returns how often it was called. */
  async acceptQuest(questId: string) {
    let calls = 0
    await this.page.route(`**/api/quests/${questId}/accept`, async (route) => {
      expect(route.request().method()).toBe('POST')
      calls += 1
      await route.fulfill({ json: logbookEntry({ quest_id: questId }) })
    })
    return () => calls
  }

  /** Accepts changes to a quest and returns what was sent. */
  async editQuest(before: Quest) {
    const sent: unknown[] = []
    await this.page.route(`**/api/quests/${before.id}`, async (route) => {
      if (route.request().method() !== 'PATCH') {
        return route.fallback()
      }
      const changes = route.request().postDataJSON() as Partial<Quest>
      sent.push(changes)
      await route.fulfill({ json: { ...before, ...changes } })
    })
    return sent
  }

  /** Accepts deleting a quest. Returns how often it was called. */
  async deleteQuest(questId: string) {
    let calls = 0
    await this.page.route(`**/api/quests/${questId}`, async (route) => {
      if (route.request().method() !== 'DELETE') {
        return route.fallback()
      }
      calls += 1
      await route.fulfill({ status: 204 })
    })
    return () => calls
  }

  /** The days for which something can be logged, today comes first. */
  async loggableDays(days: string[]) {
    await this.answer('log-afterwards', 200, { days } satisfies Schemas['LoggableDaysResponse'])
  }

  /** Accepts logging, answers with this entry and returns what was sent. */
  async logAfterwards(entry: LogbookEntry, promotions: Promotion[] = []) {
    const logged: unknown[] = []
    await this.page.route('**/api/log-afterwards', async (route) => {
      if (route.request().method() === 'GET') {
        return route.fallback()
      }
      logged.push(route.request().postDataJSON())
      await route.fulfill({ status: 201, json: { ...entry, promotions } })
    })
    return logged
  }

  async error(path: string, status: number, detail: ErrorCode) {
    await this.answer(path, status, { detail } satisfies Schemas['ErrorResponse'])
  }

  async answer(path: string, status: number, json: unknown) {
    await this.page.route(`**/api/${path}`, (route) =>
      route.fulfill(this.isSignedIn ? { status, json } : { status: 401, json: SIGNED_OUT }),
    )
  }
}

export const test = base.extend<{ api: FakeApi }>({
  api: [
    async ({ page }, use) => {
      // Never reach a real API that happens to run on this machine.
      await page.route('**/api/**', (route) => route.abort())
      const api = new FakeApi(page)
      await api.auth()
      await api.loggableDays(DAYS)
      await api.profile()
      await api.guilds()
      await api.hero()
      await api.balance()
      await use(api)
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
    guilds: [],
    main_from: null,
    available_until: null,
    times_passed: null,
    ...changes,
  }
}

export function quest(changes: Partial<Quest> = {}): Quest {
  lastId += 1
  return {
    id: `quest-${lastId}`,
    name: 'Quest',
    is_main: false,
    can_accept: true,
    blocked: null,
    side: { type: 'work' },
    recurrence: { type: 'once' },
    binding: { type: 'none' },
    size: 'm',
    visible_from: null,
    due_date: null,
    branches: [],
    guilds: [],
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
    guilds: [],
    is_main: false,
    can_return: true,
    accepted_on: TODAY,
    due_date: null,
    is_overdue: false,
    available_until: null,
    completed_at: null,
    done_on: null,
    undo: null,
    ...changes,
  }
}
