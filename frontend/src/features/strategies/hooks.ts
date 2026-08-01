import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  deleteStrategy,
  generateAllStrategies,
  generateForCompetitor,
  getStrategy,
  getStrategyStats,
  listStrategies,
  updateStrategyStatus,
} from './api'
import type { StrategyFilters, StrategyStatus } from './types'

export const strategyKeys = {
  all: ['strategies'] as const,
  list: (f: StrategyFilters) => ['strategies', 'list', f] as const,
  stats: (f: StrategyFilters) => ['strategies', 'stats', f] as const,
  detail: (id: number) => ['strategies', 'detail', id] as const,
}

export function useStrategies(filters: StrategyFilters) {
  return useQuery({
    queryKey: strategyKeys.list(filters),
    queryFn: () => listStrategies(filters),
    placeholderData: keepPreviousData,
  })
}

export function useStrategy(id: number) {
  return useQuery({
    queryKey: strategyKeys.detail(id),
    queryFn: () => getStrategy(id),
    enabled: Number.isFinite(id),
  })
}

export function useStrategyStats(filters: StrategyFilters = {}) {
  return useQuery({
    queryKey: strategyKeys.stats(filters),
    queryFn: () => getStrategyStats(filters),
    placeholderData: keepPreviousData,
  })
}

export function useGenerateAllStrategies() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => generateAllStrategies(),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: strategyKeys.all }),
  })
}

export function useGenerateForCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (competitorId: number) => generateForCompetitor(competitorId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: strategyKeys.all }),
  })
}

export function useUpdateStrategyStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; status: StrategyStatus }) =>
      updateStrategyStatus(vars.id, vars.status),
    onSuccess: (data) => {
      queryClient.setQueryData(strategyKeys.detail(data.id), data)
      queryClient.invalidateQueries({ queryKey: strategyKeys.all })
    },
  })
}

export function useDeleteStrategy() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteStrategy(id),
    onSuccess: (_data, id) => {
      queryClient.removeQueries({ queryKey: strategyKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: strategyKeys.all })
    },
  })
}
