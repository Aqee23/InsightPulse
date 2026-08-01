export type Priority = 'low' | 'medium' | 'high'

export type RecommendationStatus =
  | 'new'
  | 'in_progress'
  | 'implemented'
  | 'ignored'

export type RecommendationCategory =
  | 'content_strategy'
  | 'posting_frequency'
  | 'hashtags'
  | 'keywords'
  | 'cta'
  | 'best_posting_time'
  | 'engagement'
  | 'content_mix'
  | 'sentiment'

/** Matches the backend RecommendationResponse. */
export interface Recommendation {
  id: number
  competitor_id: number
  competitor_name: string
  category: RecommendationCategory
  priority: Priority
  title: string
  description: string
  reason: string
  confidence_score: number
  status: RecommendationStatus
  provider: string
  created_at: string
  updated_at: string
}

/** Columns the backend allows sorting by (see recommendations list endpoint). */
export type RecommendationSortField =
  | 'priority'
  | 'confidence_score'
  | 'created_at'
  | 'updated_at'
  | 'category'
  | 'status'
  | 'title'

export interface RecommendationPage {
  items: Recommendation[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface BatchRunResult {
  competitors: number
  generated: number
}

/** Aggregate KPI counts (matches the backend /recommendations/stats). */
export interface RecommendationStats {
  total: number
  high: number
  medium: number
  low: number
  new: number
  in_progress: number
  implemented: number
  ignored: number
  avg_confidence: number
}

export interface RecommendationFilters {
  competitor_id?: number
  category?: RecommendationCategory
  priority?: Priority
  status?: RecommendationStatus
  search?: string
  sort_by?: RecommendationSortField
  order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

export const CATEGORY_LABELS: Record<RecommendationCategory, string> = {
  content_strategy: 'Content Strategy',
  posting_frequency: 'Posting Frequency',
  hashtags: 'Hashtags',
  keywords: 'Keywords',
  cta: 'Call-to-Action',
  best_posting_time: 'Best Posting Time',
  engagement: 'Engagement',
  content_mix: 'Content Mix',
  sentiment: 'Sentiment',
}

export const STATUS_LABELS: Record<RecommendationStatus, string> = {
  new: 'New',
  in_progress: 'In Progress',
  implemented: 'Implemented',
  ignored: 'Ignored',
}

export const CATEGORIES = Object.keys(
  CATEGORY_LABELS,
) as RecommendationCategory[]
export const PRIORITIES: Priority[] = ['high', 'medium', 'low']
export const STATUSES = Object.keys(STATUS_LABELS) as RecommendationStatus[]
