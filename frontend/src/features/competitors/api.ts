import { apiClient } from '@/lib/api-client'
import type {
  Competitor,
  CompetitorCreateInput,
  CompetitorListParams,
  CompetitorPage,
  CompetitorUpdateInput,
} from './types'

const BASE = '/api/v1/competitors'

export async function listCompetitors(
  params: CompetitorListParams = {},
): Promise<CompetitorPage> {
  const { data } = await apiClient.get<CompetitorPage>(BASE, { params })
  return data
}

export async function listIndustries(): Promise<string[]> {
  const { data } = await apiClient.get<string[]>(`${BASE}/industries`)
  return data
}

export async function getCompetitor(id: number): Promise<Competitor> {
  const { data } = await apiClient.get<Competitor>(`${BASE}/${id}`)
  return data
}

export async function createCompetitor(
  input: CompetitorCreateInput,
): Promise<Competitor> {
  const { data } = await apiClient.post<Competitor>(BASE, input)
  return data
}

export async function updateCompetitor(
  id: number,
  input: CompetitorUpdateInput,
): Promise<Competitor> {
  const { data } = await apiClient.put<Competitor>(`${BASE}/${id}`, input)
  return data
}

export async function setCompetitorStatus(
  id: number,
  status: 'active' | 'inactive',
): Promise<Competitor> {
  const { data } = await apiClient.patch<Competitor>(`${BASE}/${id}/status`, {
    status,
  })
  return data
}

export async function deleteCompetitor(id: number): Promise<void> {
  await apiClient.delete(`${BASE}/${id}`)
}
