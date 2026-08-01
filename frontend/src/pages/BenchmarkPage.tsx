import { useMemo, useState } from 'react'
import { ComparisonTab } from '@/features/benchmark/ComparisonTab'
import { ExportMenu } from '@/features/benchmark/ExportMenu'
import { FilterBar } from '@/features/benchmark/FilterBar'
import {
  EMPTY_FILTERS,
  toBenchmarkFilters,
} from '@/features/benchmark/filter-state'
import type { FilterState } from '@/features/benchmark/filter-state'
import { OverviewTab } from '@/features/benchmark/OverviewTab'
import { RankingsTab } from '@/features/benchmark/RankingsTab'
import { TrendsTab } from '@/features/benchmark/TrendsTab'
import { cn } from '@/lib/utils'

const TABS = ['Overview', 'Rankings', 'Comparison', 'Trends'] as const
type Tab = (typeof TABS)[number]

export default function BenchmarkPage() {
  const [tab, setTab] = useState<Tab>('Overview')
  const [filterState, setFilterState] = useState<FilterState>(EMPTY_FILTERS)
  const filters = useMemo(() => toBenchmarkFilters(filterState), [filterState])

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Benchmark</h1>
          <p className="text-sm text-muted-foreground">
            Compare your competitors using collected posts and AI analysis.
          </p>
        </div>
        <ExportMenu filters={filters} />
      </div>

      <FilterBar value={filterState} onChange={setFilterState} />

      {/* Tabs */}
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
        {tab === 'Overview' && <OverviewTab filters={filters} />}
        {tab === 'Rankings' && <RankingsTab filters={filters} />}
        {tab === 'Comparison' && <ComparisonTab filters={filters} />}
        {tab === 'Trends' && <TrendsTab filters={filters} />}
      </div>
    </div>
  )
}
