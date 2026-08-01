import type {
  Priority,
  RecommendationCategory,
  RecommendationFilters,
  RecommendationStatus,
} from './types'

/** Sentinel for "no filter" — shadcn Select items cannot be empty strings. */
export const ALL = 'all'

export interface FilterState {
  competitorId: string
  category: string
  priority: string
  status: string
  search: string
}

export const EMPTY_FILTERS: FilterState = {
  competitorId: ALL,
  category: ALL,
  priority: ALL,
  status: ALL,
  search: '',
}

/** Map the UI filter state to the query params the API expects. */
export function toRecommendationFilters(s: FilterState): RecommendationFilters {
  const search = s.search.trim()
  return {
    competitor_id:
      s.competitorId !== ALL ? Number(s.competitorId) : undefined,
    category:
      s.category !== ALL ? (s.category as RecommendationCategory) : undefined,
    priority: s.priority !== ALL ? (s.priority as Priority) : undefined,
    status:
      s.status !== ALL ? (s.status as RecommendationStatus) : undefined,
    search: search !== '' ? search : undefined,
  }
}
