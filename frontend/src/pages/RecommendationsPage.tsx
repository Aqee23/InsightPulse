import { useMemo, useState } from 'react'
import { Sparkles } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { RecommendationExportMenu } from '@/features/recommendations/RecommendationExportMenu'
import { RecommendationFilterBar } from '@/features/recommendations/RecommendationFilterBar'
import { RecommendationsTable } from '@/features/recommendations/RecommendationsTable'
import { StatCards } from '@/features/recommendations/StatCards'
import {
  ALL,
  EMPTY_FILTERS,
  toRecommendationFilters,
} from '@/features/recommendations/filter-state'
import type { FilterState } from '@/features/recommendations/filter-state'
import {
  useRecommendations,
  useRunAllRecommendations,
} from '@/features/recommendations/hooks'
import { useDebounce } from '@/hooks/use-debounce'

const PAGE_SIZE = 15

export default function RecommendationsPage() {
  const [page, setPage] = useState(1)
  const [filterState, setFilterState] = useState<FilterState>(EMPTY_FILTERS)
  const debouncedSearch = useDebounce(filterState.search, 300)
  const filters = useMemo(
    () => toRecommendationFilters({ ...filterState, search: debouncedSearch }),
    [filterState, debouncedSearch],
  )

  // Any filter change returns to page 1 so results aren't stranded on an
  // out-of-range page.
  const handleFilterChange = (next: FilterState) => {
    setFilterState(next)
    setPage(1)
  }

  const hasActiveFilters =
    filterState.competitorId !== ALL ||
    filterState.category !== ALL ||
    filterState.priority !== ALL ||
    filterState.status !== ALL ||
    filterState.search.trim() !== ''

  const { data, isLoading, isError, refetch } = useRecommendations({
    ...filters,
    page,
    page_size: PAGE_SIZE,
  })
  const runAll = useRunAllRecommendations()

  const items = data?.items ?? []
  const totalPages = Math.max(1, data?.pages ?? 1)

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Recommendations</h1>
          <p className="text-sm text-muted-foreground">
            AI-generated strategy from your benchmark data.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <RecommendationExportMenu filters={filters} />
          <Button
            onClick={() => runAll.mutate()}
            disabled={runAll.isPending}
          >
            <Sparkles className="size-4" />
            {runAll.isPending ? 'Generating…' : 'Generate'}
          </Button>
        </div>
      </div>

      {runAll.isSuccess && (
        <p className="mt-2 text-sm font-medium text-foreground">
          Generated {runAll.data.generated} recommendations across{' '}
          {runAll.data.competitors} competitor
          {runAll.data.competitors === 1 ? '' : 's'}.
        </p>
      )}

      <RecommendationFilterBar
        value={filterState}
        onChange={handleFilterChange}
      />

      <div className="mt-6">
        <StatCards filters={filters} />
      </div>

      {isError ? (
        <div className="mt-6 rounded-md border p-10 text-center">
          <p className="text-sm font-medium">
            Couldn&apos;t load recommendations.
          </p>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={() => void refetch()}
          >
            Retry
          </Button>
        </div>
      ) : isLoading ? (
        <div className="mt-6 space-y-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-muted/50" />
          ))}
        </div>
      ) : items.length === 0 ? (
        hasActiveFilters ? (
          <div className="mt-6 rounded-md border p-12 text-center">
            <p className="text-sm font-medium">No matching recommendations</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Try adjusting or clearing your filters.
            </p>
            <Button
              variant="outline"
              className="mt-3"
              size="sm"
              onClick={() => handleFilterChange(EMPTY_FILTERS)}
            >
              Clear filters
            </Button>
          </div>
        ) : (
          <div className="mt-6 rounded-md border p-12 text-center">
            <p className="text-sm font-medium">No recommendations yet</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Click Generate to create strategy recommendations from your data.
            </p>
            <Button
              className="mt-3"
              size="sm"
              onClick={() => runAll.mutate()}
              disabled={runAll.isPending}
            >
              Generate
            </Button>
          </div>
        )
      ) : (
        <RecommendationsTable items={items} />
      )}

      {data && data.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {data.total} recommendation{data.total === 1 ? '' : 's'}
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </Button>
            <span className="text-sm">
              Page {data.page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
