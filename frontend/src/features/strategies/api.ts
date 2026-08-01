import { apiClient } from '@/lib/api-client'
import type {
  BatchRunResult,
  Strategy,
  StrategyFilters,
  StrategyPage,
  StrategyStats,
  StrategyStatus,
} from './types'

const BASE = '/api/v1/strategies'

export async function generateForCompetitor(
  competitorId: number,
): Promise<Strategy[]> {
  const { data } = await apiClient.post<Strategy[]>(
    `${BASE}/generate/${competitorId}`,
  )
  return data
}

export async function generateAllStrategies(): Promise<BatchRunResult> {
  const { data } = await apiClient.post<BatchRunResult>(`${BASE}/generate-all`)
  return data
}

export async function listStrategies(
  filters: StrategyFilters = {},
): Promise<StrategyPage> {
  const { data } = await apiClient.get<StrategyPage>(BASE, { params: filters })
  return data
}

export async function getStrategy(id: number): Promise<Strategy> {
  const { data } = await apiClient.get<Strategy>(`${BASE}/${id}`)
  return data
}

export async function updateStrategyStatus(
  id: number,
  status: StrategyStatus,
): Promise<Strategy> {
  const { data } = await apiClient.patch<Strategy>(`${BASE}/${id}/status`, {
    status,
  })
  return data
}

export async function deleteStrategy(id: number): Promise<void> {
  await apiClient.delete(`${BASE}/${id}`)
}

export async function getStrategyStats(
  filters: StrategyFilters = {},
): Promise<StrategyStats> {
  const { data } = await apiClient.get<StrategyStats>(`${BASE}/stats`, {
    params: filters,
  })
  return data
}
