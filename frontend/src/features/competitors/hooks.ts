import {
  keepPreviousData,
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import {
  createCompetitor,
  deleteCompetitor,
  getCompetitor,
  listCompetitors,
  listIndustries,
  setCompetitorStatus,
  updateCompetitor,
} from './api'
import type {
  CompetitorCreateInput,
  CompetitorListParams,
  CompetitorUpdateInput,
} from './types'

export const competitorKeys = {
  all: ['competitors'] as const,
  list: (params: CompetitorListParams) =>
    ['competitors', 'list', params] as const,
  industries: ['competitors', 'industries'] as const,
}

/** Fetch a page of competitors; keeps previous page visible while fetching. */
export function useCompetitors(params: CompetitorListParams) {
  return useQuery({
    queryKey: competitorKeys.list(params),
    queryFn: () => listCompetitors(params),
    placeholderData: keepPreviousData,
  })
}

/** Fetch a single competitor by id (for the details page). */
export function useCompetitor(id: number) {
  return useQuery({
    queryKey: ['competitors', 'detail', id],
    queryFn: () => getCompetitor(id),
    enabled: Number.isFinite(id),
  })
}

/** Distinct industries for the filter dropdown. */
export function useIndustries() {
  return useQuery({
    queryKey: competitorKeys.industries,
    queryFn: listIndustries,
  })
}

export function useCreateCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: CompetitorCreateInput) => createCompetitor(input),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: competitorKeys.all }),
  })
}

export function useUpdateCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; input: CompetitorUpdateInput }) =>
      updateCompetitor(vars.id, vars.input),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: competitorKeys.all }),
  })
}

export function useSetCompetitorStatus() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; status: 'active' | 'inactive' }) =>
      setCompetitorStatus(vars.id, vars.status),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: competitorKeys.all }),
  })
}

export function useDeleteCompetitor() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteCompetitor(id),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: competitorKeys.all }),
  })
}
