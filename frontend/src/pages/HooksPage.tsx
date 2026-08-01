import { useMemo, useState } from 'react'
import { Megaphone } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { HookExportMenu } from '@/features/hooks/HookExportMenu'
import { HookFilterBar } from '@/features/hooks/HookFilterBar'
import { HooksTable } from '@/features/hooks/HooksTable'
import { StatCards } from '@/features/hooks/StatCards'
import {
  ALL,
  EMPTY_FILTERS,
  toHookFilters,
} from '@/features/hooks/filter-state'
import type { FilterState } from '@/features/hooks/filter-state'
import { useGenerateAllHooks, useHooks } from '@/features/hooks/hooks'
import { useDebounce } from '@/hooks/use-debounce'

const PAGE_SIZE = 15

export default function HooksPage() {
  const [page, setPage] = useState(1)
  const [filterState, setFilterState] = useState<FilterState>(EMPTY_FILTERS)
  const debouncedSearch = useDebounce(filterState.search, 300)
  const filters = useMemo(
    () => toHookFilters({ ...filterState, search: debouncedSearch }),
    [filterState, debouncedSearch],
  )

  const handleFilterChange = (next: FilterState) => {
    setFilterState(next)
    setPage(1)
  }

  const hasActiveFilters =
    filterState.competitorId !== ALL ||
    filterState.hookType !== ALL ||
    filterState.tone !== ALL ||
    filterState.status !== ALL ||
    filterState.search.trim() !== ''

  const { data, isLoading, isError, refetch } = useHooks({
    ...filters,
    page,
    page_size: PAGE_SIZE,
  })
  const generate = useGenerateAllHooks()

  const items = data?.items ?? []
  const totalPages = Math.max(1, data?.pages ?? 1)

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            AI Hook Generator
          </h1>
          <p className="text-sm text-muted-foreground">
            Marketing hooks generated from your benchmark and recommendations.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <HookExportMenu filters={filters} />
          <Button
            onClick={() => generate.mutate()}
            disabled={generate.isPending}
          >
            <Megaphone className="size-4" />
            {generate.isPending ? 'Generating…' : 'Generate'}
          </Button>
        </div>
      </div>

      {generate.isSuccess && (
        <p className="mt-2 text-sm font-medium text-foreground">
          Generated {generate.data.generated} hooks across{' '}
          {generate.data.competitors} competitor
          {generate.data.competitors === 1 ? '' : 's'}.
        </p>
      )}

      <HookFilterBar value={filterState} onChange={handleFilterChange} />

      <div className="mt-6">
        <StatCards filters={filters} />
      </div>

      {isError ? (
        <div className="mt-6 rounded-md border p-10 text-center">
          <p className="text-sm font-medium">Couldn&apos;t load hooks.</p>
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
            <p className="text-sm font-medium">No matching hooks</p>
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
            <p className="text-sm font-medium">No hooks yet</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Click Generate to create marketing hooks from your data.
            </p>
            <Button
              className="mt-3"
              size="sm"
              onClick={() => generate.mutate()}
              disabled={generate.isPending}
            >
              Generate
            </Button>
          </div>
        )
      ) : (
        <HooksTable items={items} />
      )}

      {data && data.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {data.total} hook{data.total === 1 ? '' : 's'}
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
