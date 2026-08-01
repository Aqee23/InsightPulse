import { apiClient } from '@/lib/api-client'
import type {
  BatchRunResult,
  Recommendation,
  RecommendationFilters,
  RecommendationPage,
  RecommendationStats,
  RecommendationStatus,
} from './types'

const BASE = '/api/v1/recommendations'

export async function runForCompetitor(
  competitorId: number,
): Promise<Recommendation[]> {
  const { data } = await apiClient.post<Recommendation[]>(
    `${BASE}/run/${competitorId}`,
  )
  return data
}

export async function runAllRecommendations(): Promise<BatchRunResult> {
  const { data } = await apiClient.post<BatchRunResult>(`${BASE}/run-all`)
  return data
}

export async function listRecommendations(
  filters: RecommendationFilters = {},
): Promise<RecommendationPage> {
  const { data } = await apiClient.get<RecommendationPage>(BASE, {
    params: filters,
  })
  return data
}

export async function getRecommendation(id: number): Promise<Recommendation> {
  const { data } = await apiClient.get<Recommendation>(`${BASE}/${id}`)
  return data
}

export async function updateRecommendationStatus(
  id: number,
  status: RecommendationStatus,
): Promise<Recommendation> {
  const { data } = await apiClient.patch<Recommendation>(
    `${BASE}/${id}/status`,
    { status },
  )
  return data
}

export async function deleteRecommendation(id: number): Promise<void> {
  await apiClient.delete(`${BASE}/${id}`)
}

export async function getRecommendationStats(
  filters: RecommendationFilters = {},
): Promise<RecommendationStats> {
  const { data } = await apiClient.get<RecommendationStats>(`${BASE}/stats`, {
    params: filters,
  })
  return data
}
