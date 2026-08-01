import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  getAnalysis,
  listAnalysisHistory,
  runAllAnalysis,
  runAnalysis,
} from './api'
import type { AnalysisHistoryParams } from './types'

export const analysisKeys = {
  all: ['analysis'] as const,
  detail: (postId: number) => ['analysis', 'detail', postId] as const,
  history: (params: AnalysisHistoryParams) =>
    ['analysis', 'history', params] as const,
}

export function useAnalysis(postId: number) {
  return useQuery({
    queryKey: analysisKeys.detail(postId),
    queryFn: () => getAnalysis(postId),
    enabled: Number.isFinite(postId),
  })
}

export function useRunAnalysis() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { postId: number; force?: boolean }) =>
      runAnalysis(vars.postId, vars.force ?? false),
    onSuccess: (data) => {
      queryClient.setQueryData(analysisKeys.detail(data.post_id), data)
      queryClient.invalidateQueries({ queryKey: analysisKeys.all })
    },
  })
}

export function useRunAllAnalysis() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (competitorId: number) => runAllAnalysis(competitorId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: analysisKeys.all }),
  })
}

export function useAnalysisHistory(params: AnalysisHistoryParams) {
  return useQuery({
    queryKey: analysisKeys.history(params),
    queryFn: () => listAnalysisHistory(params),
    placeholderData: keepPreviousData,
  })
}
