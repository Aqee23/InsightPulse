export type HookType =
  | 'curiosity'
  | 'problem'
  | 'question'
  | 'story'
  | 'educational'
  | 'authority'
  | 'fomo'
  | 'emotional'
  | 'benefit'
  | 'statistic'

export type Tone = 'professional' | 'friendly' | 'bold' | 'luxury' | 'playful'

export type HookStatus = 'new' | 'approved' | 'rejected' | 'copied'

/** Columns the backend allows sorting by (see hooks list endpoint). */
export type HookSortField =
  | 'confidence_score'
  | 'created_at'
  | 'updated_at'
  | 'hook_type'
  | 'tone'
  | 'status'
  | 'title'

/** Matches the backend HookResponse. */
export interface Hook {
  id: number
  competitor_id: number
  competitor_name: string
  recommendation_id: number | null
  hook_type: HookType
  tone: Tone
  title: string
  hook: string
  reason: string
  confidence_score: number
  provider: string
  status: HookStatus
  created_at: string
  updated_at: string
}

export interface HookPage {
  items: Hook[]
  total: number
  page: number
  page_size: number
  pages: number
}

export interface BatchRunResult {
  competitors: number
  generated: number
}

/** Matches the backend /hooks/stats response. */
export interface HookStats {
  total: number
  high_confidence: number
  copied: number
  approved: number
  rejected: number
  new: number
  avg_confidence: number
  generated_today: number
}

export interface HookFilters {
  competitor_id?: number
  hook_type?: HookType
  tone?: Tone
  status?: HookStatus
  search?: string
  sort_by?: HookSortField
  order?: 'asc' | 'desc'
  page?: number
  page_size?: number
}

export const HOOK_TYPE_LABELS: Record<HookType, string> = {
  curiosity: 'Curiosity',
  problem: 'Problem',
  question: 'Question',
  story: 'Story',
  educational: 'Educational',
  authority: 'Authority',
  fomo: 'FOMO',
  emotional: 'Emotional',
  benefit: 'Benefit',
  statistic: 'Statistic',
}

export const TONE_LABELS: Record<Tone, string> = {
  professional: 'Professional',
  friendly: 'Friendly',
  bold: 'Bold',
  luxury: 'Luxury',
  playful: 'Playful',
}

export const HOOK_STATUS_LABELS: Record<HookStatus, string> = {
  new: 'New',
  approved: 'Approved',
  rejected: 'Rejected',
  copied: 'Copied',
}

export const HOOK_TYPES = Object.keys(HOOK_TYPE_LABELS) as HookType[]
export const TONES = Object.keys(TONE_LABELS) as Tone[]
export const HOOK_STATUSES = Object.keys(HOOK_STATUS_LABELS) as HookStatus[]
