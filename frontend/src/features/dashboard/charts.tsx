import { memo } from 'react'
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
import type { CompetitorBenchmark, TrendPoint } from '@/features/benchmark/types'
import type { RecommendationStats } from '@/features/recommendations/types'
import type { StrategyStats } from '@/features/strategies/types'

// Dashboard-specific chart variants. They mirror the benchmark charts' style
// (currentColor axes -> dark-mode safe) over data that already exists.

const PRIMARY = '#6366f1'
const PRIORITY = { High: '#ef4444', Medium: '#f59e0b', Low: '#94a3b8' } as const

const compact = (n: number) =>
  Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)

const axisProps = {
  stroke: 'currentColor',
  tick: { fill: 'currentColor', fontSize: 12 },
} as const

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

function EmptyChart() {
  return (
    <div className="flex h-[240px] items-center justify-center text-sm">
      No data yet.
    </div>
  )
}

export const EngagementTrendChart = memo(function EngagementTrendChart({
  trends,
}: {
  trends: TrendPoint[]
}) {
  return (
    <ChartCard title="Engagement Trend">
      {trends.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <LineChart data={trends}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="currentColor"
              opacity={0.15}
            />
            <XAxis dataKey="period" {...axisProps} />
            <YAxis tickFormatter={compact} {...axisProps} />
            <Tooltip />
            <Line
              type="monotone"
              dataKey="avg_engagement"
              name="Avg engagement"
              stroke={PRIMARY}
              strokeWidth={2}
              dot={{ r: 3 }}
            />
          </LineChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
})

export const RecommendationPriorityChart = memo(
  function RecommendationPriorityChart({
    stats,
  }: {
    stats?: RecommendationStats
  }) {
  const data = stats
    ? (['High', 'Medium', 'Low'] as const)
        .map((name) => ({
          name,
          value:
            name === 'High'
              ? stats.high
              : name === 'Medium'
                ? stats.medium
                : stats.low,
        }))
        .filter((d) => d.value > 0)
    : []

  return (
    <ChartCard title="Recommendation Priority">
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
                <Cell key={d.name} fill={PRIORITY[d.name]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
})

export const CompetitorActivityChart = memo(function CompetitorActivityChart({
  competitors,
}: {
  competitors: CompetitorBenchmark[]
}) {
  const data = competitors.map((b) => ({
    name: b.competitor_name,
    posts: b.total_posts,
  }))
  return (
    <ChartCard title="Competitor Activity (posts)">
      {data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="currentColor"
              opacity={0.15}
            />
            <XAxis dataKey="name" {...axisProps} />
            <YAxis allowDecimals={false} {...axisProps} />
            <Tooltip />
            <Bar dataKey="posts" fill="#22c55e" radius={[4, 4, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
})

// Generic horizontal-bar distribution (content type, rec categories, hook type).
export const DistributionChart = memo(function DistributionChart({
  title,
  data,
  color,
}: {
  title: string
  data: { name: string; value: number }[]
  color: string
}) {
  return (
    <ChartCard title={title}>
      {data.length === 0 ? (
        <EmptyChart />
      ) : (
        <ResponsiveContainer width="100%" height={240}>
          <BarChart data={data} layout="vertical" margin={{ left: 24 }}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="currentColor"
              opacity={0.15}
            />
            <XAxis type="number" allowDecimals={false} {...axisProps} />
            <YAxis type="category" dataKey="name" width={110} {...axisProps} />
            <Tooltip />
            <Bar dataKey="value" fill={color} radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
})

const SSC_COLORS = { Stop: '#ef4444', Start: '#22c55e', Continue: '#6366f1' }

export const StopStartContinueChart = memo(function StopStartContinueChart({
  stats,
}: {
  stats?: StrategyStats
}) {
  const data = stats
    ? (
        [
          { name: 'Stop', value: stats.stop },
          { name: 'Start', value: stats.start },
          { name: 'Continue', value: stats.continue_ },
        ] as const
      ).filter((d) => d.value > 0)
    : []

  return (
    <ChartCard title="Stop vs Start vs Continue">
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
                <Cell key={d.name} fill={SSC_COLORS[d.name]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      )}
    </ChartCard>
  )
})
