import type { HookFilters, HookStatus, HookType, Tone } from './types'

/** Sentinel for "no filter" — shadcn Select items cannot be empty strings. */
export const ALL = 'all'

export interface FilterState {
  competitorId: string
  hookType: string
  tone: string
  status: string
  search: string
}

export const EMPTY_FILTERS: FilterState = {
  competitorId: ALL,
  hookType: ALL,
  tone: ALL,
  status: ALL,
  search: '',
}

/** Map the UI filter state to the query params the API expects. */
export function toHookFilters(s: FilterState): HookFilters {
  const search = s.search.trim()
  return {
    competitor_id:
      s.competitorId !== ALL ? Number(s.competitorId) : undefined,
    hook_type: s.hookType !== ALL ? (s.hookType as HookType) : undefined,
    tone: s.tone !== ALL ? (s.tone as Tone) : undefined,
    status: s.status !== ALL ? (s.status as HookStatus) : undefined,
    search: search !== '' ? search : undefined,
  }
}
