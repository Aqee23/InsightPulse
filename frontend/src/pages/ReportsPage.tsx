import { lazy, Suspense, useState } from 'react'
import { Button } from '@/components/ui/button'
import { KpiCards } from '@/features/dashboard/KpiCards'
import { RecentActivity } from '@/features/dashboard/RecentActivity'
import {
  AIAnalysisSummaryReport,
  CompetitorPerformanceReport,
  ExecutiveSummaryReport,
  HookPerformanceReport,
  OverallInsightsReport,
  RecommendationSummaryReport,
  StrategySummaryReport,
} from '@/features/dashboard/reports'
import { cn } from '@/lib/utils'

// Lazy-load the Recharts-heavy grid so it shares DashboardPage's chunk instead
// of being pinned into the main bundle by a static import.
const ChartsGrid = lazy(() =>
  import('@/features/dashboard/ChartsGrid').then((m) => ({
    default: m.ChartsGrid,
  })),
)

function ChartsSkeleton() {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      {Array.from({ length: 12 }).map((_, i) => (
        <div key={i} className="h-[300px] animate-pulse rounded-lg bg-muted/50" />
      ))}
    </div>
  )
}

const TABS = ['Overview', 'Analytics', 'Reports', 'Executive Summary'] as const
type Tab = (typeof TABS)[number]

const REPORTS = [
  { key: 'executive', label: 'Executive Summary', Component: ExecutiveSummaryReport },
  {
    key: 'competitor',
    label: 'Competitor Performance',
    Component: CompetitorPerformanceReport,
  },
  { key: 'ai', label: 'AI Analysis Summary', Component: AIAnalysisSummaryReport },
  {
    key: 'recommendations',
    label: 'Recommendation Summary',
    Component: RecommendationSummaryReport,
  },
  { key: 'hooks', label: 'Hook Performance', Component: HookPerformanceReport },
  { key: 'strategy', label: 'Strategy Summary', Component: StrategySummaryReport },
  { key: 'insights', label: 'Overall Insights', Component: OverallInsightsReport },
] as const

function ReportsTab() {
  const [active, setActive] = useState<(typeof REPORTS)[number]['key']>(
    'executive',
  )
  const current = REPORTS.find((r) => r.key === active) ?? REPORTS[0]
  const Report = current.Component
  return (
    <div>
      <div className="flex flex-wrap gap-2">
        {REPORTS.map((r) => (
          <Button
            key={r.key}
            variant={r.key === active ? 'default' : 'outline'}
            size="sm"
            onClick={() => setActive(r.key)}
          >
            {r.label}
          </Button>
        ))}
      </div>
      <div className="mt-6">
        <h2 className="mb-4 text-lg font-semibold">{current.label}</h2>
        <Report />
      </div>
    </div>
  )
}

export default function ReportsPage() {
  const [tab, setTab] = useState<Tab>('Overview')

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <h1 className="text-2xl font-bold tracking-tight">Dashboard Reports</h1>
      <p className="mt-1 text-sm text-muted-foreground">
        Overview, analytics and reports across all modules — from existing data.
      </p>

      <div className="mt-6 flex gap-1 border-b">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            onClick={() => setTab(t)}
            className={cn(
              '-mb-px border-b-2 px-3 py-2 text-sm',
              tab === t
                ? 'border-primary font-medium text-foreground'
                : 'border-transparent text-muted-foreground hover:text-foreground',
            )}
          >
            {t}
          </button>
        ))}
      </div>

      <div className="mt-6">
        {tab === 'Overview' && (
          <div className="space-y-8">
            <KpiCards />
            <RecentActivity />
          </div>
        )}
        {tab === 'Analytics' && (
          <Suspense fallback={<ChartsSkeleton />}>
            <ChartsGrid />
          </Suspense>
        )}
        {tab === 'Reports' && <ReportsTab />}
        {tab === 'Executive Summary' && (
          <div>
            <h2 className="mb-4 text-lg font-semibold">Executive Summary</h2>
            <ExecutiveSummaryReport />
          </div>
        )}
      </div>
    </div>
  )
}
