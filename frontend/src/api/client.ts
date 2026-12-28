import createClient from 'openapi-fetch'

import type { components, paths } from './schema'

// Typed API client. Paths, parameters and responses come from the generated
// schema.d.ts (npm run api:generate) – never write API types by hand.
export const api = createClient<paths>()

export type Schemas = components['schemas']
export type ErrorCode = Schemas['ErrorCode']
export type InvalidInput = Schemas['InvalidQuestDetail']
export type LogRuleCode = Schemas['LogRuleCode']
export type ProfileRuleCode = Schemas['ProfileRuleCode']
export type QuestRuleCode = Schemas['QuestRuleCode']
