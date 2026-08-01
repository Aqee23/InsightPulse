import { Button } from '@/components/ui/button'
import { PostsTrendChart, SentimentTrendChart } from './charts'
import { useBenchmarkTrends } from './hooks'
import type { BenchmarkFilters } from './types'

export function TrendsTab({ filters }: { filters: BenchmarkFilters }) {
  const { data, isLoading, isError, refetch } = useBenchmarkTrends(filters)
  const trends = data ?? []

  if (isError) {
    return (
      <div className="rounded-md border p-10 text-center">
        <p className="text-sm font-medium">Couldn&apos;t load trends.</p>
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

  if (isLoading) {
    return (
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="h-64 animate-pulse rounded-lg bg-muted/50" />
        <div className="h-64 animate-pulse rounded-lg bg-muted/50" />
      </div>
    )
  }

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <PostsTrendChart trends={trends} />
      <SentimentTrendChart trends={trends} />
    </div>
  )
}
