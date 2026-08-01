import type { BenchmarkFilters } from './types'

export const ALL = 'all'

export const CONTENT_TYPES = [
  'promotional',
  'educational',
  'entertainment',
  'announcement',
  'community',
  'informational',
  'news',
]
export const SENTIMENTS = ['positive', 'neutral', 'negative', 'mixed']

export interface FilterState {
  competitorId: string
  platform: string
  dateFrom: string
  dateTo: string
  contentType: string
  sentiment: string
}

export const EMPTY_FILTERS: FilterState = {
  competitorId: ALL,
  platform: ALL,
  dateFrom: '',
  dateTo: '',
  contentType: ALL,
  sentiment: ALL,
}

export function toBenchmarkFilters(s: FilterState): BenchmarkFilters {
  return {
    competitor_ids:
      s.competitorId !== ALL ? [Number(s.competitorId)] : undefined,
    platform: s.platform !== ALL ? (s.platform as never) : undefined,
    date_from: s.dateFrom ? new Date(s.dateFrom).toISOString() : undefined,
    date_to: s.dateTo
      ? new Date(`${s.dateTo}T23:59:59`).toISOString()
      : undefined,
    content_type: s.contentType !== ALL ? s.contentType : undefined,
    sentiment: s.sentiment !== ALL ? s.sentiment : undefined,
  }
}
