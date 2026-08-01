import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getDashboard } from './api'
import type { DashboardFilters } from './types'

export const dashboardKeys = {
  all: ['dashboard'] as const,
  summary: (f: DashboardFilters) => ['dashboard', 'summary', f] as const,
}

export function useDashboard(filters: DashboardFilters = {}) {
  return useQuery({
    queryKey: dashboardKeys.summary(filters),
    queryFn: () => getDashboard(filters),
    placeholderData: keepPreviousData,
    staleTime: 30_000, // avoid refetching on every quick navigation
  })
}
