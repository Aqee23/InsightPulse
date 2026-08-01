import { Card, CardContent } from '@/components/ui/card'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useBenchmarkCompetitors } from '@/features/benchmark/hooks'
import { useHookStats } from '@/features/hooks/hooks'
import { useRecommendationStats } from '@/features/recommendations/hooks'
import { useStrategyStats } from '@/features/strategies/hooks'
import { useDashboard } from './hooks'

// All reports compose EXISTING aggregates — no new backend, no recalculation.

const fmt = (n: number) =>
  Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
const pct = (n: number) => `${Math.round(n)}%`

function StatGrid({
  items,
}: {
  items: { label: string; value: string | number }[]
}) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {items.map((s) => (
        <Card key={s.label}>
          <CardContent className="pt-6">
            <p className="text-xs text-muted-foreground">{s.label}</p>
            <p className="mt-1 text-2xl font-bold">{s.value}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function Insights({ items }: { items: string[] }) {
  return (
    <ul className="mt-4 list-disc space-y-2 pl-5 text-sm text-muted-foreground">
      {items.map((t) => (
        <li key={t}>{t}</li>
      ))}
    </ul>
  )
}

function ReportSkeleton() {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="h-24 animate-pulse rounded-lg bg-muted/50" />
      ))}
    </div>
  )
}

export function ExecutiveSummaryReport() {
  const { data, isLoading } = useDashboard({})
  if (isLoading || !data) return <ReportSkeleton />
  const strategies =
    data.stop_actions + data.start_actions + data.continue_actions
  return (
    <>
      <StatGrid
        items={[
          { label: 'Competitors', value: data.total_competitors },
          { label: 'Total Posts', value: fmt(data.total_posts) },
          { label: 'AI Analyses', value: fmt(data.analyzed_posts) },
          { label: 'Recommendations', value: data.recommendations },
          { label: 'Hooks', value: data.hooks_generated },
          { label: 'Strategies', value: strategies },
          { label: 'Avg Sentiment', value: pct(data.average_sentiment) },
          { label: 'Avg Engagement', value: fmt(data.average_engagement) },
        ]}
      />
      <Insights
        items={[
          `Tracking ${data.total_competitors} competitors across ${fmt(data.total_posts)} posts.`,
          `${data.analyzed_posts} posts analyzed at ${pct(data.average_ai_confidence * 100)} average AI confidence.`,
          `${data.high_priority_recommendations} high-priority recommendations awaiting action.`,
          `${data.stop_actions} Stop, ${data.start_actions} Start, ${data.continue_actions} Continue strategies identified.`,
        ]}
      />
    </>
  )
}

export function CompetitorPerformanceReport() {
  const { data, isLoading } = useBenchmarkCompetitors({})
  if (isLoading || !data) return <ReportSkeleton />
  if (data.length === 0)
    return (
      <p className="py-8 text-center text-sm text-muted-foreground">
        No competitor data yet.
      </p>
    )
  return (
    <div className="rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Rank</TableHead>
            <TableHead>Competitor</TableHead>
            <TableHead>Posts</TableHead>
            <TableHead>Avg Engagement</TableHead>
            <TableHead>Positive %</TableHead>
            <TableHead>Posts/wk</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {data.map((c) => (
            <TableRow key={c.competitor_id}>
              <TableCell>#{c.rank}</TableCell>
              <TableCell className="font-medium">{c.competitor_name}</TableCell>
              <TableCell>{c.total_posts}</TableCell>
              <TableCell>{fmt(c.avg_engagement)}</TableCell>
              <TableCell>{Math.round(c.positive_pct)}%</TableCell>
              <TableCell>{c.posting_frequency_per_week.toFixed(1)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  )
}

export function AIAnalysisSummaryReport() {
  const { data, isLoading } = useDashboard({})
  if (isLoading || !data) return <ReportSkeleton />
  return (
    <>
      <StatGrid
        items={[
          { label: 'Posts Analyzed', value: fmt(data.analyzed_posts) },
          { label: 'Total Posts', value: fmt(data.total_posts) },
          { label: 'Avg Sentiment', value: pct(data.average_sentiment) },
          {
            label: 'Avg AI Confidence',
            value: pct(data.average_ai_confidence * 100),
          },
        ]}
      />
      <Insights
        items={[
          `${data.analyzed_posts} of ${fmt(data.total_posts)} posts have AI analysis.`,
          `Average sentiment across analyzed posts is ${pct(data.average_sentiment)} positive.`,
          `Model confidence averages ${pct(data.average_ai_confidence * 100)}.`,
        ]}
      />
    </>
  )
}

export function RecommendationSummaryReport() {
  const { data, isLoading } = useRecommendationStats({})
  if (isLoading || !data) return <ReportSkeleton />
  return (
    <>
      <StatGrid
        items={[
          { label: 'Total', value: data.total },
          { label: 'High Priority', value: data.high },
          { label: 'Medium', value: data.medium },
          { label: 'Low', value: data.low },
          { label: 'Implemented', value: data.implemented },
          {
            label: 'Avg Confidence',
            value: pct(data.avg_confidence * 100),
          },
        ]}
      />
      <Insights
        items={[
          `${data.total} recommendations generated, ${data.high} high priority.`,
          `${data.implemented} implemented, ${data.new} new, ${data.ignored} ignored.`,
        ]}
      />
    </>
  )
}

export function HookPerformanceReport() {
  const { data, isLoading } = useHookStats({})
  if (isLoading || !data) return <ReportSkeleton />
  return (
    <>
      <StatGrid
        items={[
          { label: 'Total Hooks', value: data.total },
          { label: 'High Confidence', value: data.high_confidence },
          { label: 'Copied', value: data.copied },
          {
            label: 'Avg Confidence',
            value: pct(data.avg_confidence * 100),
          },
        ]}
      />
      <Insights
        items={[
          `${data.total} hooks generated, ${data.high_confidence} high-confidence.`,
          `${data.copied} copied for use, ${data.generated_today} generated today.`,
        ]}
      />
    </>
  )
}

export function StrategySummaryReport() {
  const { data, isLoading } = useStrategyStats({})
  if (isLoading || !data) return <ReportSkeleton />
  return (
    <>
      <StatGrid
        items={[
          { label: 'Total', value: data.total },
          { label: 'Stop', value: data.stop },
          { label: 'Start', value: data.start },
          { label: 'Continue', value: data.continue_ },
          { label: 'Implemented', value: data.implemented },
          {
            label: 'Avg Confidence',
            value: pct(data.avg_confidence * 100),
          },
        ]}
      />
      <Insights
        items={[
          `${data.total} strategies: ${data.stop} Stop, ${data.start} Start, ${data.continue_} Continue.`,
          `${data.implemented} implemented, ${data.approved} approved.`,
        ]}
      />
    </>
  )
}

export function OverallInsightsReport() {
  const { data, isLoading } = useDashboard({})
  if (isLoading || !data) return <ReportSkeleton />
  const strategies =
    data.stop_actions + data.start_actions + data.continue_actions
  return (
    <Insights
      items={[
        `Your workspace spans ${data.total_competitors} competitors, ${data.active_accounts} connected accounts, and ${fmt(data.total_posts)} posts.`,
        `AI has analyzed ${data.analyzed_posts} posts at ${pct(data.average_ai_confidence * 100)} average confidence.`,
        `Sentiment averages ${pct(data.average_sentiment)} positive; engagement averages ${fmt(data.average_engagement)} per post.`,
        `${data.recommendations} recommendations (${data.high_priority_recommendations} high priority), ${data.hooks_generated} hooks, and ${strategies} strategies are ready to act on.`,
        data.high_priority_recommendations > 0
          ? `Focus next on your ${data.high_priority_recommendations} high-priority recommendations.`
          : 'No high-priority recommendations outstanding — great work.',
      ]}
    />
  )
}
