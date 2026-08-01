import { apiClient } from '@/lib/api-client'
import type {
  BatchRunResult,
  Hook,
  HookFilters,
  HookPage,
  HookStats,
  HookStatus,
} from './types'

const BASE = '/api/v1/hooks'

export async function generateForCompetitor(
  competitorId: number,
): Promise<Hook[]> {
  const { data } = await apiClient.post<Hook[]>(
    `${BASE}/generate/${competitorId}`,
  )
  return data
}

export async function generateAllHooks(): Promise<BatchRunResult> {
  const { data } = await apiClient.post<BatchRunResult>(`${BASE}/generate-all`)
  return data
}

export async function listHooks(
  filters: HookFilters = {},
): Promise<HookPage> {
  const { data } = await apiClient.get<HookPage>(BASE, { params: filters })
  return data
}

export async function getHook(id: number): Promise<Hook> {
  const { data } = await apiClient.get<Hook>(`${BASE}/${id}`)
  return data
}

export async function updateHookStatus(
  id: number,
  status: HookStatus,
): Promise<Hook> {
  const { data } = await apiClient.patch<Hook>(`${BASE}/${id}/status`, {
    status,
  })
  return data
}

export async function deleteHook(id: number): Promise<void> {
  await apiClient.delete(`${BASE}/${id}`)
}

export async function getHookStats(
  filters: HookFilters = {},
): Promise<HookStats> {
  const { data } = await apiClient.get<HookStats>(`${BASE}/stats`, {
    params: filters,
  })
  return data
}
