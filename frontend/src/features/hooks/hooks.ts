import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  deleteHook,
  generateAllHooks,
  generateForCompetitor,
  getHook,
  getHookStats,
  listHooks,
  updateHookStatus,
} from './api'
import type { HookFilters, HookStatus } from './types'

export const hookKeys = {
  all: ['hooks'] as const,
  list: (f: HookFilters) => ['hooks', 'list', f] as const,
  stats: (f: HookFilters) => ['hooks', 'stats', f] as const,
  detail: (id: number) => ['hooks', 'detail', id] as const,
}

export function useHooks(filters: HookFilters) {
  return useQuery({
    queryKey: hookKeys.list(filters),
    queryFn: () => listHooks(filters),
    placeholderData: keepPreviousData,
  })
}

export function useHook(id: number) {
  return useQuery({
    queryKey: hookKeys.detail(id),
    queryFn: () => getHook(id),
    enabled: Number.isFinite(id),
  })
}

export function useHookStats(filters: HookFilters = {}) {
  return useQuery({
    queryKey: hookKeys.stats(filters),
    queryFn: () => getHookStats(filters),
    placeholderData: keepPreviousData,
  })
}

export function useGenerateAllHooks() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => generateAllHooks(),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: hookKeys.all }),
  })
}

export function useGenerateForCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (competitorId: number) => generateForCompetitor(competitorId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: hookKeys.all }),
  })
}

export function useUpdateHookStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; status: HookStatus }) =>
      updateHookStatus(vars.id, vars.status),
    onSuccess: (data) => {
      queryClient.setQueryData(hookKeys.detail(data.id), data)
      queryClient.invalidateQueries({ queryKey: hookKeys.all })
    },
  })
}

export function useDeleteHook() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteHook(id),
    onSuccess: (_data, id) => {
      queryClient.removeQueries({ queryKey: hookKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: hookKeys.all })
    },
  })
}
