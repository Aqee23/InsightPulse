import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  deleteRecommendation,
  getRecommendation,
  getRecommendationStats,
  listRecommendations,
  runAllRecommendations,
  runForCompetitor,
  updateRecommendationStatus,
} from './api'
import type { RecommendationFilters, RecommendationStatus } from './types'

export const recommendationKeys = {
  all: ['recommendations'] as const,
  list: (f: RecommendationFilters) =>
    ['recommendations', 'list', f] as const,
  stats: (f: RecommendationFilters) =>
    ['recommendations', 'stats', f] as const,
  detail: (id: number) => ['recommendations', 'detail', id] as const,
}

export function useRecommendations(filters: RecommendationFilters) {
  return useQuery({
    queryKey: recommendationKeys.list(filters),
    queryFn: () => listRecommendations(filters),
    placeholderData: keepPreviousData,
  })
}

export function useRecommendation(id: number) {
  return useQuery({
    queryKey: recommendationKeys.detail(id),
    queryFn: () => getRecommendation(id),
    enabled: Number.isFinite(id),
  })
}

export function useRecommendationStats(filters: RecommendationFilters = {}) {
  return useQuery({
    queryKey: recommendationKeys.stats(filters),
    queryFn: () => getRecommendationStats(filters),
    placeholderData: keepPreviousData,
  })
}

export function useRunAllRecommendations() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => runAllRecommendations(),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: recommendationKeys.all }),
  })
}

export function useRunForCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (competitorId: number) => runForCompetitor(competitorId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: recommendationKeys.all }),
  })
}

export function useUpdateRecommendationStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; status: RecommendationStatus }) =>
      updateRecommendationStatus(vars.id, vars.status),
    onSuccess: (data) => {
      queryClient.setQueryData(recommendationKeys.detail(data.id), data)
      queryClient.invalidateQueries({ queryKey: recommendationKeys.all })
    },
  })
}

export function useDeleteRecommendation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteRecommendation(id),
    onSuccess: (_data, id) => {
      queryClient.removeQueries({ queryKey: recommendationKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: recommendationKeys.all })
    },
  })
}
