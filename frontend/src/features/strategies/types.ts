export type StrategyType = 'stop' | 'start' | 'continue'

export type StrategyCategory =
  | 'content'
  | 'engagement'
  | 'hashtags'
  | 'keywords'
  | 'posting_frequency'
  | 'timing'
  | 'cta'
  | 'content_mix'
  | 'audience'

export type StrategyStatus = 'new' | 'approved' | 'implemented' | 'ignored'

/** Columns the backend allows sorting by (see strategies list endpoint). */
export type StrategySortField =
  | 'confidence_score'
  | 'created_at'
  | 'updated_at'
  | 'strategy_type'
  | 'category'
  | 'status'
  | 'title'

/** Matches the backend StrategyResponse. */
export interface Strategy {
  id: number
  competitor_id: number
  competitor_name: string
  recommendation_id: number | null
  hook_id: number | null
  category: StrategyCategory
  strategy_type: StrategyType
  title: string
  description: string
  reason: string
  confidence_score: number
  provider: string
  status: StrategyStatus
  created_at: string
  updated_at: string
}

export interface StrategyPage {
  items: Strategy[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface BatchRunResult {
  competitors: number
  generated: number
}

/** Matches the backend /strategies/stats response. */
export interface StrategyStats {
  total: number
  stop: number
  start: number
  continue_: number
  new: number
  approved: number
  implemented: number
  ignored: number
  avg_confidence: number
}

export interface StrategyFilters {
  competitor_id?: number
  strategy_type?: StrategyType
  category?: StrategyCategory
  status?: StrategyStatus
  search?: string
  sort_by?: StrategySortField
  order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

export const STRATEGY_TYPE_LABELS: Record<StrategyType, string> = {
  stop: 'Stop',
  start: 'Start',
  continue: 'Continue',
}

export const CATEGORY_LABELS: Record<StrategyCategory, string> = {
  content: 'Content',
  engagement: 'Engagement',
  hashtags: 'Hashtags',
  keywords: 'Keywords',
  posting_frequency: 'Posting Frequency',
  timing: 'Timing',
  cta: 'Call-to-Action',
  content_mix: 'Content Mix',
  audience: 'Audience',
}

export const STRATEGY_STATUS_LABELS: Record<StrategyStatus, string> = {
  new: 'New',
  approved: 'Approved',
  implemented: 'Implemented',
  ignored: 'Ignored',
}

export const STRATEGY_TYPES = Object.keys(
  STRATEGY_TYPE_LABELS,
) as StrategyType[]
export const CATEGORIES = Object.keys(CATEGORY_LABELS) as StrategyCategory[]
export const STRATEGY_STATUSES = Object.keys(
  STRATEGY_STATUS_LABELS,
) as StrategyStatus[]
