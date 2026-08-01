import { lazy, Suspense, useMemo, useState } from 'react'
import { DashboardExportMenu } from '@/features/dashboard/DashboardExportMenu'
import { DashboardFilterBar } from '@/features/dashboard/DashboardFilterBar'
import { KpiCards } from '@/features/dashboard/KpiCards'
import { QuickActions } from '@/features/dashboard/QuickActions'
import { RecentActivity } from '@/features/dashboard/RecentActivity'
import {
  EMPTY_FILTERS,
  toDashboardFilters,
} from '@/features/dashboard/filter-state'
import type { DashboardFilterState } from '@/features/dashboard/filter-state'
import { useAuth } from '@/features/auth/use-auth'
import { useDebounce } from '@/hooks/use-debounce'

// Code-split the charts (and their Recharts render work) into their own chunk,
// loaded after the KPIs and quick actions have painted.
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

export default function DashboardPage() {
  const { user } = useAuth()
  const [filterState, setFilterState] =
    useState<DashboardFilterState>(EMPTY_FILTERS)
  const debouncedSearch = useDebounce(filterState.search, 300)
  const filters = useMemo(
    () => toDashboardFilters({ ...filterState, search: debouncedSearch }),
    [filterState, debouncedSearch],
  )

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Welcome back{user ? `, ${user.full_name}` : ''}. Here&apos;s your
            competitive overview.
          </p>
        </div>
        <DashboardExportMenu filters={filters} />
      </div>

      <div className="mt-6">
        <DashboardFilterBar value={filterState} onChange={setFilterState} />
      </div>

      <div className="mt-6">
        <KpiCards filters={filters} />
      </div>

      <div className="mt-8">
        <QuickActions />
      </div>

      <div className="mt-8">
        <Suspense fallback={<ChartsSkeleton />}>
          <ChartsGrid filters={filters} />
        </Suspense>
      </div>

      <div className="mt-8">
        <RecentActivity />
      </div>
    </div>
  )
}
