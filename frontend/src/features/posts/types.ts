import type { Platform } from '@/features/social-accounts/types'

/** Matches the backend PostResponse schema. */
export type MediaType = 'image' | 'video' | 'carousel' | 'text'

export interface Post {
  id: number
  social_account_id: number
  platform: Platform
  username: string
  competitor_id: number
  competitor_name: string
  platform_post_id: string
  caption: string | null
  media_type: MediaType
  media_url: string | null
  thumbnail_url: string | null
  post_url: string | null
  likes: number
  comments: number
  shares: number
  views: number
  published_at: string | null
  scraped_at: string
  created_at: string
}

export interface PostPage {
  items: Post[]
  total: number
  page: number
  page_size: number
  pages: number
}

export type PostSortBy =
  | 'published_at'
  | 'likes'
  | 'comments'
  | 'shares'
  | 'views'
  | 'scraped_at'

export interface PostListParams {
  page?: number
  page_size?: number
  media_type?: MediaType
  sort_by?: PostSortBy
  sort_order?: 'asc' | 'desc'
  // Top-level /posts filters (ignored by the account-scoped endpoint):
  platform?: Platform
  competitor_id?: number
  social_account_id?: number
}

export const MEDIA_TYPES: MediaType[] = ['image', 'video', 'carousel', 'text']
