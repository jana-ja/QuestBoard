import type { IconName } from '../design/Icon'
import type { Guild } from './useGuilds'

/** The picture that stands for a guild. */
export const crests: Record<Guild, IconName> = {
  household: 'tower',
  order: 'key',
  body: 'tree',
  creation: 'hammer',
  mind: 'moon',
  community: 'leaf',
}
