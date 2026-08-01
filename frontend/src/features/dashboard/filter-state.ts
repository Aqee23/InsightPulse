import type { DashboardFilters } from './types'

/** Sentinel for "no filter" — shadcn Select items cannot be empty strings. */
export const ALL = 'all'

export const SENTIMENTS = ['positive', 'neutral', 'negative', 'mixed']
export const CONTENT_TYPES = [
  'promotional',
  'educational',
  'entertainment',
  'announcement',
  'community',
  'informational',
  'news',
]
export const PRIORITIES = ['high', 'medium', 'low']
// Priority + Status apply to the recommendation-derived widgets.
export const STATUSES = ['new', 'in_progress', 'implemented', 'ignored']

export interface DashboardFilterState {
  competitorId: string
  platform: string
  sentiment: string
  contentType: string
  priority: string
  status: string
  dateFrom: string
  dateTo: string
  search: string
}

export const EMPTY_FILTERS: DashboardFilterState = {
  competitorId: ALL,
  platform: ALL,
  sentiment: ALL,
  contentType: ALL,
  priority: ALL,
  status: ALL,
  dateFrom: '',
  dateTo: '',
  search: '',
}

/** Map the UI filter state to the query params the dashboard/benchmark APIs expect. */
export function toDashboardFilters(s: DashboardFilterState): DashboardFilters {
  const search = s.search.trim()
  return {
    competitor_ids:
      s.competitorId !== ALL ? [Number(s.competitorId)] : undefined,
    platform: s.platform !== ALL ? s.platform : undefined,
    sentiment: s.sentiment !== ALL ? s.sentiment : undefined,
    content_type: s.contentType !== ALL ? s.contentType : undefined,
    priority: s.priority !== ALL ? s.priority : undefined,
    status: s.status !== ALL ? s.status : undefined,
    search: search !== '' ? search : undefined,
    date_from: s.dateFrom ? new Date(s.dateFrom).toISOString() : undefined,
    date_to: s.dateTo
      ? new Date(`${s.dateTo}T23:59:59`).toISOString()
      : undefined,
  }
}
