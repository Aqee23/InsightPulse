/** Matches the backend CompetitorResponse schema. */
export interface Competitor {
  id: number
  user_id: number
  company_name: string
  website: string
  industry: string | null
  description: string | null
  logo_url: string | null
  country: string | null
  notes: string | null
  is_active: boolean
  status: 'active' | 'inactive'
  created_at: string
  updated_at: string
}

/** Body for POST /competitors (industry is required). */
export interface CompetitorCreateInput {
  company_name: string
  website: string
  industry: string
  description?: string | null
  logo_url?: string | null
  country?: string | null
  notes?: string | null
}

/** Body for PUT /competitors/{id} (all fields optional — partial update). */
export interface CompetitorUpdateInput {
  company_name?: string
  website?: string
  industry?: string
  description?: string | null
  logo_url?: string | null
  country?: string | null
  notes?: string | null
  is_active?: boolean
}

/** A page of competitors returned by GET /competitors. */
export interface CompetitorPage {
  items: Competitor[]
  total: number
  page: number
  page_size: number
  pages: number
}

/** Query parameters for the paginated list. */
export interface CompetitorListParams {
  page?: number
  page_size?: number
  search?: string
  industry?: string
  status?: 'active' | 'inactive'
  sort_by?: 'company_name' | 'created_at'
  sort_order?: 'asc' | 'desc'
}
