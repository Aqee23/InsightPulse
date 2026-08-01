import { keepPreviousData, useQuery } from '@tanstack/react-query'
import {
  getBenchmarkCompetitor,
  getBenchmarkCompetitors,
  getBenchmarkOverview,
  getBenchmarkRankings,
  getBenchmarkTrends,
} from './api'
import type { BenchmarkFilters, RankBy } from './types'

export const benchmarkKeys = {
  all: ['benchmark'] as const,
  overview: (f: BenchmarkFilters) => ['benchmark', 'overview', f] as const,
  competitors: (f: BenchmarkFilters) =>
    ['benchmark', 'competitors', f] as const,
  competitor: (id: number, f: BenchmarkFilters) =>
    ['benchmark', 'competitor', id, f] as const,
  rankings: (by: RankBy, f: BenchmarkFilters) =>
    ['benchmark', 'rankings', by, f] as const,
  trends: (f: BenchmarkFilters) => ['benchmark', 'trends', f] as const,
}

export function useBenchmarkOverview(filters: BenchmarkFilters = {}) {
  return useQuery({
    queryKey: benchmarkKeys.overview(filters),
    queryFn: () => getBenchmarkOverview(filters),
    placeholderData: keepPreviousData,
  })
}

export function useBenchmarkCompetitors(filters: BenchmarkFilters = {}) {
  return useQuery({
    queryKey: benchmarkKeys.competitors(filters),
    queryFn: () => getBenchmarkCompetitors(filters),
    placeholderData: keepPreviousData,
  })
}

export function useBenchmarkRankings(
  by: RankBy,
  filters: BenchmarkFilters = {},
) {
  return useQuery({
    queryKey: benchmarkKeys.rankings(by, filters),
    queryFn: () => getBenchmarkRankings(by, filters),
    placeholderData: keepPreviousData,
  })
}

export function useBenchmarkCompetitor(
  competitorId: number,
  filters: BenchmarkFilters = {},
) {
  return useQuery({
    queryKey: benchmarkKeys.competitor(competitorId, filters),
    queryFn: () => getBenchmarkCompetitor(competitorId, filters),
    enabled: Number.isFinite(competitorId),
  })
}

export function useBenchmarkTrends(filters: BenchmarkFilters = {}) {
  return useQuery({
    queryKey: benchmarkKeys.trends(filters),
    queryFn: () => getBenchmarkTrends(filters),
    placeholderData: keepPreviousData,
  })
}
