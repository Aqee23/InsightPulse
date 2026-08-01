/** Matches the backend SocialAccountResponse schema. */
export type Platform =
  | 'instagram'
  | 'tiktok'
  | 'youtube'
  | 'x'
  | 'facebook'
  | 'linkedin'

export interface SocialAccount {
  id: number
  competitor_id: number
  competitor_name: string | null
  platform: Platform
  username: string
  profile_url: string
  profile_image: string | null
  followers_count: number
  following_count: number
  posts_count: number
  verified: boolean
  last_sync: string | null
  is_active: boolean
  created_at: string
  updated_at: string
}

/** Body for POST /social-accounts. */
export interface SocialAccountCreateInput {
  competitor_id: number
  platform: Platform
  username: string
  profile_url: string
  profile_image?: string | null
}

/** Body for PUT /social-accounts/{id} (partial update). */
export interface SocialAccountUpdateInput {
  username?: string
  profile_url?: string
  profile_image?: string | null
  is_active?: boolean
}

export interface SyncSummary {
  fetched: number
  new_posts: number
  duplicates: number
}

/** Response from POST /social-accounts/{id}/sync. */
export interface SyncResult {
  account: SocialAccount
  summary: SyncSummary
}

export const PLATFORMS: Platform[] = [
  'instagram',
  'tiktok',
  'youtube',
  'x',
  'facebook',
  'linkedin',
]

export const PLATFORM_LABELS: Record<Platform, string> = {
  instagram: 'Instagram',
  tiktok: 'TikTok',
  youtube: 'YouTube',
  x: 'X',
  facebook: 'Facebook',
  linkedin: 'LinkedIn',
}

/** Example profile URL per platform — the host must match on the backend. */
export const PLATFORM_URL_EXAMPLES: Record<Platform, string> = {
  instagram: 'https://instagram.com/nike',
  tiktok: 'https://tiktok.com/@nike',
  youtube: 'https://youtube.com/@nike',
  x: 'https://x.com/nike',
  facebook: 'https://facebook.com/nike',
  linkedin: 'https://linkedin.com/company/nike',
}
