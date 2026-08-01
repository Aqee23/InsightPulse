import {
  ArrowRight,
  Ban,
  Building2,
  FileText,
  Flame,
  Gauge,
  Heart,
  Lightbulb,
  Megaphone,
  Play,
  RefreshCw,
  Share2,
  Smile,
  Sparkles,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { useDashboard } from './hooks'
import { timeAgo } from './time'
import type { DashboardFilters } from './types'

const fmt = (n: number) =>
  Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)

export function KpiCards({
  filters = {},
}: {
  filters?: DashboardFilters
}) {
  const { data, isLoading, isError, refetch } = useDashboard(filters)

  if (isError) {
    return (
      <div className="rounded-md border p-10 text-center">
        <p className="text-sm font-medium">Couldn&apos;t load the dashboard.</p>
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
        {Array.from({ length: 9 }).map((_, i) => (
          <div key={i} className="h-28 animate-pulse rounded-lg bg-muted/50" />
        ))}
      </div>
    )
  }

  const cards: { label: string; value: string | number; icon: LucideIcon }[] = [
    { label: 'Total Competitors', value: data.total_competitors, icon: Building2 },
    { label: 'Connected Accounts', value: data.active_accounts, icon: Share2 },
    { label: 'Total Posts', value: fmt(data.total_posts), icon: FileText },
    { label: 'AI Analyses', value: fmt(data.analyzed_posts), icon: Sparkles },
    { label: 'Recommendations', value: data.recommendations, icon: Lightbulb },
    {
      label: 'Avg Sentiment',
      value: `${Math.round(data.average_sentiment)}%`,
      icon: Smile,
    },
    { label: 'Avg Engagement', value: fmt(data.average_engagement), icon: Heart },
    {
      label: 'High Priority',
      value: data.high_priority_recommendations,
      icon: Flame,
    },
    { label: 'Hooks Generated', value: data.hooks_generated, icon: Megaphone },
    { label: 'Stop Actions', value: data.stop_actions, icon: Ban },
    { label: 'Start Actions', value: data.start_actions, icon: Play },
    {
      label: 'Continue Actions',
      value: data.continue_actions,
      icon: ArrowRight,
    },
    {
      label: 'Avg AI Confidence',
      value: `${Math.round(data.average_ai_confidence * 100)}%`,
      icon: Gauge,
    },
    { label: 'Last Sync', value: timeAgo(data.last_sync), icon: RefreshCw },
  ]

  return (
    <div>
      <div className="mb-3 flex items-center gap-2">
        <span className="text-xs text-muted-foreground">System health</span>
        <Badge variant={data.system_health === 'Healthy' ? 'default' : 'secondary'}>
          {data.system_health}
        </Badge>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map((c) => (
          <Card key={c.label}>
            <CardContent className="pt-6">
              <div className="flex items-center justify-between">
                <p className="text-xs text-muted-foreground">{c.label}</p>
                <c.icon className="size-4 text-muted-foreground" />
              </div>
              <p className="mt-2 truncate text-2xl font-bold">{c.value}</p>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  )
}
