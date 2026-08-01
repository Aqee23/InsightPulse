import type { Platform } from '@/features/social-accounts/types'

export type Sentiment = 'positive' | 'negative' | 'neutral' | 'mixed'
export type EngagementLevel = 'low' | 'medium' | 'high'

/** Matches the backend AnalysisResponse schema. */
export interface Analysis {
  id: number
  post_id: number
  social_account_id: number
  competitor_id: number
  competitor_name: string
  platform: Platform
  username: string
  post_caption: string | null
  sentiment: Sentiment
  tone: string
  content_type: string
  language: string
  hashtags: string[]
  keywords: string[]
  cta: string | null
  engagement_prediction: EngagementLevel
  summary: string
  confidence_score: number
  created_at: string
  updated_at: string
}

export interface AnalysisPage {
  items: Analysis[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface BatchRunResult {
  total: number
  analyzed: number
  skipped: number
  failed: number
}

export interface AnalysisHistoryParams {
  page?: number
  page_size?: number
}
