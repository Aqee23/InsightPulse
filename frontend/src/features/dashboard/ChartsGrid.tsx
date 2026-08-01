import { useMemo } from 'react'
import { useAnalysisHistory } from '@/features/analysis/hooks'
import {
  EngagementComparisonChart,
  PlatformDistributionChart,
  PostingFrequencyChart,
  PostsTrendChart,
  SentimentDistributionChart,
} from '@/features/benchmark/charts'
import {
  useBenchmarkCompetitors,
  useBenchmarkOverview,
  useBenchmarkTrends,
} from '@/features/benchmark/hooks'
import type { BenchmarkFilters } from '@/features/benchmark/types'
import { useHooks } from '@/features/hooks/hooks'
import { HOOK_TYPE_LABELS } from '@/features/hooks/types'
import {
  useRecommendations,
  useRecommendationStats,
} from '@/features/recommendations/hooks'
import { CATEGORY_LABELS } from '@/features/recommendations/types'
import type { RecommendationFilters } from '@/features/recommendations/types'
import { useStrategyStats } from '@/features/strategies/hooks'
import {
  CompetitorActivityChart,
  DistributionChart,
  EngagementTrendChart,
  RecommendationPriorityChart,
  StopStartContinueChart,
} from './charts'
import type { DashboardFilters } from './types'

function countBy<T>(
  items: T[],
  key: (t: T) => string,
): { name: string; value: number }[] {
  const m = new Map<string, number>()
  for (const it of items) {
    const k = key(it)
    m.set(k, (m.get(k) ?? 0) + 1)
  }
  return [...m.entries()]
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
}

const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

export function ChartsGrid({
  filters = {},
}: {
  filters?: DashboardFilters
}) {
  // Dashboard filters are a subset of the benchmark filters — reuse them.
  const benchFilters = useMemo<BenchmarkFilters>(
    () => ({
      competitor_ids: filters.competitor_ids,
      platform: filters.platform as BenchmarkFilters['platform'],
      sentiment: filters.sentiment,
      content_type: filters.content_type,
      date_from: filters.date_from,
      date_to: filters.date_to,
    }),
    [filters],
  )
  const competitor =
    filters.competitor_ids?.length === 1
      ? filters.competitor_ids[0]
      : undefined
  // Priority / Status / Search apply to the recommendation-derived widgets.
  const recFilters = useMemo<RecommendationFilters>(
    () => ({
      competitor_id: competitor,
      priority: filters.priority as RecommendationFilters['priority'],
      status: filters.status as RecommendationFilters['status'],
      search: filters.search,
    }),
    [competitor, filters.priority, filters.status, filters.search],
  )

  const overview = useBenchmarkOverview(benchFilters)
  const competitors = useBenchmarkCompetitors(benchFilters)
  const trends = useBenchmarkTrends(benchFilters)
  const recStats = useRecommendationStats(recFilters)
  // Distribution charts: fetch the list once and count client-side (reuse only).
  const analyses = useAnalysisHistory({ page: 1, page_size: 100 })
  const recsList = useRecommendations({ ...recFilters, page: 1, page_size: 100 })
  const hooksList = useHooks({ competitor_id: competitor, page: 1, page_size: 100 })
  const strategyStats = useStrategyStats({ competitor_id: competitor })

  const contentTypeData = useMemo(
    () => countBy(analyses.data?.items ?? [], (a) => cap(a.content_type)),
    [analyses.data],
  )
  const recCategoryData = useMemo(
    () => countBy(recsList.data?.items ?? [], (r) => CATEGORY_LABELS[r.category]),
    [recsList.data],
  )
  const hookTypeData = useMemo(
    () => countBy(hooksList.data?.items ?? [], (h) => HOOK_TYPE_LABELS[h.hook_type]),
    [hooksList.data],
  )

  const loading =
    overview.isLoading ||
    competitors.isLoading ||
    trends.isLoading ||
    recStats.isLoading ||
    analyses.isLoading ||
    recsList.isLoading ||
    hooksList.isLoading ||
    strategyStats.isLoading

  if (loading) {
    return (
      <div className="grid gap-4 lg:grid-cols-2">
        {Array.from({ length: 12 }).map((_, i) => (
          <div key={i} className="h-[300px] animate-pulse rounded-lg bg-muted/50" />
        ))}
      </div>
    )
  }

  const competitorRows = competitors.data ?? []
  const trendRows = trends.data ?? []

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <PlatformDistributionChart data={overview.data?.platform_distribution} />
      <SentimentDistributionChart competitors={competitorRows} />
      <EngagementComparisonChart competitors={competitorRows} />
      <EngagementTrendChart trends={trendRows} />
      <PostsTrendChart trends={trendRows} />
      <PostingFrequencyChart competitors={competitorRows} />
      <DistributionChart
        title="Content Type Distribution"
        data={contentTypeData}
        color="#06b6d4"
      />
      <RecommendationPriorityChart stats={recStats.data} />
      <DistributionChart
        title="Recommendation Categories"
        data={recCategoryData}
        color="#a855f7"
      />
      <DistributionChart
        title="Hook Type Distribution"
        data={hookTypeData}
        color="#f59e0b"
      />
      <StopStartContinueChart stats={strategyStats.data} />
      <CompetitorActivityChart competitors={competitorRows} />
    </div>
  )
}
