import { apiClient } from '@/lib/api-client'
import type {
  BenchmarkFilters,
  BenchmarkOverview,
  CompetitorBenchmark,
  RankBy,
  TrendPoint,
} from './types'

const BASE = '/api/v1/benchmark'

function toParams(f: BenchmarkFilters = {}): Record<string, unknown> {
  const p: Record<string, unknown> = {}
  if (f.competitor_ids?.length) p.competitor_ids = f.competitor_ids
  if (f.platform) p.platform = f.platform
  if (f.date_from) p.date_from = f.date_from
  if (f.date_to) p.date_to = f.date_to
  if (f.content_type) p.content_type = f.content_type
  if (f.sentiment) p.sentiment = f.sentiment
  return p
}

// Serialize array params as repeated keys (competitor_ids=1&competitor_ids=2).
const arrayRepeat = { paramsSerializer: { indexes: null } as const }

export async function getBenchmarkOverview(
  filters: BenchmarkFilters = {},
): Promise<BenchmarkOverview> {
  const { data } = await apiClient.get<BenchmarkOverview>(`${BASE}/overview`, {
    params: toParams(filters),
    ...arrayRepeat,
  })
  return data
}

export async function getBenchmarkCompetitors(
  filters: BenchmarkFilters = {},
): Promise<CompetitorBenchmark[]> {
  const { data } = await apiClient.get<CompetitorBenchmark[]>(
    `${BASE}/competitors`,
    { params: toParams(filters), ...arrayRepeat },
  )
  return data
}

export async function getBenchmarkRankings(
  by: RankBy,
  filters: BenchmarkFilters = {},
): Promise<CompetitorBenchmark[]> {
  const { data } = await apiClient.get<CompetitorBenchmark[]>(
    `${BASE}/rankings`,
    { params: { by, ...toParams(filters) }, ...arrayRepeat },
  )
  return data
}

export async function getBenchmarkCompetitor(
  competitorId: number,
  filters: BenchmarkFilters = {},
): Promise<CompetitorBenchmark> {
  const { data } = await apiClient.get<CompetitorBenchmark>(
    `${BASE}/competitor/${competitorId}`,
    { params: toParams(filters), ...arrayRepeat },
  )
  return data
}

export async function getBenchmarkTrends(
  filters: BenchmarkFilters = {},
): Promise<TrendPoint[]> {
  const { data } = await apiClient.get<TrendPoint[]>(`${BASE}/trends`, {
    params: toParams(filters),
    ...arrayRepeat,
  })
  return data
}
