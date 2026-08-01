import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardContent } from '@/components/ui/card'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import type { Platform } from '@/features/social-accounts/types'
import type { CompetitorBenchmark, TermCount, TrendPoint } from './types'

const PRIMARY = '#6366f1'
const SENTIMENT = { Positive: '#22c55e', Neutral: '#94a3b8', Negative: '#ef4444' }
const PLATFORM_COLORS = ['#6366f1', '#22c55e', '#f59e0b', '#ef4444', '#06b6d4']

const compact = (n: number) =>
  Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 }).format(n)

function ChartCard({
  title,
  children,
}: {
  title: string
  children: React.ReactNode
}) {
  return (
    <Card>
      <CardContent className="pt-6">
        <p className="mb-3 text-sm font-medium">{title}</p>
        <div className="text-muted-foreground">{children}</div>
      </CardContent>
    </Card>
  )
}

const axisProps = {
  stroke: 'currentColor',
  tick: { fill: 'currentColor', fontSize: 12 },
} as const

function EmptyChart() {
  return (
    <div className="flex h-[240px] items-center justify-center text-sm">
      No data yet.
    </div>
  )
}

export function SentimentDistributionChart({
  competitors,
}: {
  competitors: CompetitorBenchmark[]
}) {
  const acc = { Positive: 0, Neutral: 0, Negative: 0 }
  for (const b of competitors) {
    acc.Positive += Math.round((b.positive_pct / 100) * b.analyzed_posts)
    acc.Neutral += Math.round((b.neutral_pct / 100) * b.analyzed_posts)
    acc.Negative += Math.round((b.negative_pct / 100) * b.analyzed_posts)
  }
  const data = (['Positive', 'Neutral', 'Negative'] as const)
    .map((name) => ({ name, value: acc[name] }))
    .filter((d) => d.value > 0)

  return (
    <ChartCard title="Sentiment Distribution">
      {data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              outerRadius={80}
              label
              isAnimationActive={false}
            >
              {data.map((d) => (
                <Cell key={d.name} fill={SENTIMENT[d.name]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

export function EngagementComparisonChart({
  competitors,
}: {
  competitors: CompetitorBenchmark[]
}) {
  const data = competitors.map((b) => ({
    name: b.competitor_name,
    engagement: Math.round(b.avg_engagement),
  }))
  return (
    <ChartCard title="Engagement Comparison">
      {data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.15} />
            <XAxis dataKey="name" {...axisProps} />
            <YAxis tickFormatter={compact} {...axisProps} />
            <Tooltip />
            <Bar dataKey="engagement" fill={PRIMARY} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

export function PostingFrequencyChart({
  competitors,
}: {
  competitors: CompetitorBenchmark[]
}) {
  const data = competitors.map((b) => ({
    name: b.competitor_name,
    perWeek: b.posting_frequency_per_week,
  }))
  return (
    <ChartCard title="Posting Frequency (per week)">
      {data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.15} />
            <XAxis dataKey="name" {...axisProps} />
            <YAxis {...axisProps} />
            <Tooltip />
            <Bar dataKey="perWeek" fill="#06b6d4" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

export function PlatformDistributionChart({ data }: { data?: TermCount[] }) {
  const chart = (data ?? []).map((t) => ({
    name: PLATFORM_LABELS[t.term as Platform] ?? t.term,
    value: t.count,
  }))
  return (
    <ChartCard title="Platform Distribution">
      {chart.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <PieChart>
            <Pie
              data={chart}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              outerRadius={80}
              label
              isAnimationActive={false}
            >
              {chart.map((_, i) => (
                <Cell key={i} fill={PLATFORM_COLORS[i % PLATFORM_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

function TermsBarChart({
  title,
  data,
  color,
}: {
  title: string
  data?: TermCount[]
  color: string
}) {
  const chart = (data ?? []).map((t) => ({ term: t.term, count: t.count }))
  return (
    <ChartCard title={title}>
      {chart.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={chart} layout="vertical" margin={{ left: 24 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.15} />
            <XAxis type="number" allowDecimals={false} {...axisProps} />
            <YAxis type="category" dataKey="term" width={90} {...axisProps} />
            <Tooltip />
            <Bar dataKey="count" fill={color} radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

export function TopHashtagsChart({ data }: { data?: TermCount[] }) {
  return <TermsBarChart title="Top Hashtags" data={data} color="#a855f7" />
}

export function TopKeywordsChart({ data }: { data?: TermCount[] }) {
  return <TermsBarChart title="Top Keywords" data={data} color="#f59e0b" />
}

export function SentimentTrendChart({ trends }: { trends: TrendPoint[] }) {
  return (
    <ChartCard title="Sentiment over time">
      {trends.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={trends}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.15} />
            <XAxis dataKey="period" {...axisProps} />
            <YAxis allowDecimals={false} {...axisProps} />
            <Tooltip />
            <Legend />
            <Bar dataKey="positive" stackId="s" fill={SENTIMENT.Positive} />
            <Bar dataKey="neutral" stackId="s" fill={SENTIMENT.Neutral} />
            <Bar dataKey="negative" stackId="s" fill={SENTIMENT.Negative} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}

export function PostsTrendChart({ trends }: { trends: TrendPoint[] }) {
  return (
    <ChartCard title="Posts per week">
      {trends.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={trends}>
            <CartesianGrid strokeDasharray="3 3" stroke="currentColor" opacity={0.15} />
            <XAxis dataKey="period" {...axisProps} />
            <YAxis allowDecimals={false} {...axisProps} />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="posts"
              stroke={PRIMARY}
              strokeWidth={2}
              dot={{ r: 3 }}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
}
