/** Matches the backend GET /api/v1/dashboard response. */
export interface DashboardSummary {
  total_competitors: number
  active_accounts: number
  total_posts: number
  analyzed_posts: number
  recommendations: number
  high_priority_recommendations: number
  hooks_generated: number
  stop_actions: number
  start_actions: number
  continue_actions: number
  average_sentiment: number
  average_engagement: number
  average_ai_confidence: number
  last_sync: string | null
  system_health: string
}

/** Dashboard-wide filters (reuses the benchmark filter params on the backend). */
export interface DashboardFilters {
  competitor_ids?: number[]
  platform?: string
  sentiment?: string
  content_type?: string
  priority?: string
  status?: string
  search?: string
  date_from?: string
  date_to?: string
}
