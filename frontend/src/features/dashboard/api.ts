import { apiClient } from '@/lib/api-client'
import type { DashboardFilters, DashboardSummary } from './types'

const BASE = '/api/v1/dashboard'

export async function getDashboard(
  filters: DashboardFilters = {},
): Promise<DashboardSummary> {
  const { data } = await apiClient.get<DashboardSummary>(BASE, {
    params: filters,
  })
  return data
}
