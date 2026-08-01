import type { Platform } from '@/features/social-accounts/types'

export interface TermCount {
  term: string
  count: number
}

/** Matches the backend CompetitorBenchmarkResponse. */
export interface CompetitorBenchmark {
  competitor_id: number
  competitor_name: string
  industry: string | null
  total_posts: number
  analyzed_posts: number
  avg_likes: number
  avg_comments: number
  avg_views: number
  avg_shares: number
  avg_engagement: number
  positive_pct: number
  neutral_pct: number
  negative_pct: number
  mixed_pct: number
  posting_frequency_per_week: number
  platforms: string[]
  most_common_tone: string | null
  most_common_content_type: string | null
  most_common_cta: string | null
  top_hashtags: TermCount[]
  top_keywords: TermCount[]
  rank: number
}

export interface BenchmarkOverview {
  total_competitors: number
  total_posts: number
  total_analyzed: number
  avg_engagement: number
  top_competitor: string | null
  most_active_platform: string | null
  best_sentiment_competitor: string | null
  best_sentiment_positive_pct: number
  platform_distribution: TermCount[]
  top_hashtags: TermCount[]
  top_keywords: TermCount[]
}

export interface TrendPoint {
  period: string
  posts: number
  avg_engagement: number
  positive: number
  neutral: number
  negative: number
}

export type RankBy =
  | 'avg_engagement'
  | 'avg_likes'
  | 'avg_comments'
  | 'avg_views'
  | 'total_posts'
  | 'positive_pct'
  | 'posting_frequency_per_week'

export interface BenchmarkFilters {
  competitor_ids?: number[]
  platform?: Platform
  date_from?: string
  date_to?: string
  content_type?: string
  sentiment?: string
}
