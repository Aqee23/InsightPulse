import type {
  StrategyCategory,
  StrategyFilters,
  StrategyStatus,
  StrategyType,
} from './types'

/** Sentinel for "no filter" — shadcn Select items cannot be empty strings. */
export const ALL = 'all'

export interface FilterState {
  competitorId: string
  strategyType: string
  category: string
  status: string
  search: string
}

export const EMPTY_FILTERS: FilterState = {
  competitorId: ALL,
  strategyType: ALL,
  category: ALL,
  status: ALL,
  search: '',
}

/** Map the UI filter state to the query params the API expects. */
export function toStrategyFilters(s: FilterState): StrategyFilters {
  const search = s.search.trim()
  return {
    competitor_id:
      s.competitorId !== ALL ? Number(s.competitorId) : undefined,
    strategy_type:
      s.strategyType !== ALL ? (s.strategyType as StrategyType) : undefined,
    category: s.category !== ALL ? (s.category as StrategyCategory) : undefined,
    status: s.status !== ALL ? (s.status as StrategyStatus) : undefined,
    search: search !== '' ? search : undefined,
  }
}
