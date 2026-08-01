import {
  Building2,
  FileText,
  Heart,
  Share2,
  Smile,
  Trophy,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import type { Platform } from '@/features/social-accounts/types'
import {
  EngagementComparisonChart,
  PlatformDistributionChart,
  PostingFrequencyChart,
  SentimentDistributionChart,
  TopHashtagsChart,
  TopKeywordsChart,
} from './charts'
import { useBenchmarkCompetitors, useBenchmarkOverview } from './hooks'
import type { BenchmarkFilters } from './types'

function fmt(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

export function OverviewTab({ filters }: { filters: BenchmarkFilters }) {
  const { data, isLoading, isError, refetch } = useBenchmarkOverview(filters)
  const competitors = useBenchmarkCompetitors(filters).data ?? []

  if (isError) {
    return (
      <div className="rounded-md border p-10 text-center">
        <p className="text-sm font-medium">Couldn&apos;t load the overview.</p>
        <Button
          variant="outline"
          size="sm"
          className="mt-3"
          onClick={() => void refetch()}
        >
          Retry
        </Button>
      </div>
    )
  }

  if (isLoading || !data) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <div key={i} className="h-28 animate-pulse rounded-lg bg-muted/50" />
        ))}
      </div>
    )
  }

  const cards: {
    label: string
    value: string | number
    sub?: string
    icon: LucideIcon
  }[] = [
    {
      label: 'Total Competitors',
      value: data.total_competitors,
      icon: Building2,
    },
    { label: 'Total Posts', value: fmt(data.total_posts), icon: FileText },
    {
      label: 'Average Engagement',
      value: fmt(data.avg_engagement),
      sub: 'interactions / post',
      icon: Heart,
    },
    {
      label: 'Top Competitor',
      value: data.top_competitor ?? '—',
      sub: 'by engagement',
      icon: Trophy,
    },
    {
      label: 'Most Active Platform',
      value: data.most_active_platform
        ? PLATFORM_LABELS[data.most_active_platform as Platform]
        : '—',
      icon: Share2,
    },
    {
      label: 'Best Sentiment',
      value: data.best_sentiment_competitor ?? '—',
      sub: data.best_sentiment_competitor
        ? `${data.best_sentiment_positive_pct}% positive`
        : undefined,
      icon: Smile,
    },
  ]

  return (
    <div>
      {data.total_posts === 0 && (
        <p className="mb-4 rounded-md border bg-muted/40 px-3 py-2 text-sm text-muted-foreground">
          No analyzed posts yet — sync accounts and run AI analysis to populate
          the benchmark.
        </p>
      )}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map((c) => (
          <Card key={c.label}>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-xs text-muted-foreground">{c.label}</p>
                <c.icon className="size-4 text-muted-foreground" />
              </div>
              <p className="mt-2 truncate text-2xl font-bold">{c.value}</p>
              {c.sub && (
                <p className="text-xs text-muted-foreground">{c.sub}</p>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <SentimentDistributionChart competitors={competitors} />
        <EngagementComparisonChart competitors={competitors} />
        <PlatformDistributionChart data={data.platform_distribution} />
        <PostingFrequencyChart competitors={competitors} />
        <TopHashtagsChart data={data.top_hashtags} />
        <TopKeywordsChart data={data.top_keywords} />
      </div>
    </div>
  )
}
