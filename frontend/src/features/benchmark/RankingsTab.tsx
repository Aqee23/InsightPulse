import { useState } from 'react'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useBenchmarkRankings } from './hooks'
import type { BenchmarkFilters, RankBy } from './types'

const METRICS: { value: RankBy; label: string }[] = [
  { value: 'avg_engagement', label: 'Avg Engagement' },
  { value: 'avg_likes', label: 'Avg Likes' },
  { value: 'avg_views', label: 'Avg Views' },
  { value: 'total_posts', label: 'Total Posts' },
  { value: 'positive_pct', label: 'Positive %' },
  { value: 'posting_frequency_per_week', label: 'Posts / week' },
]

function fmt(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatMetric(by: RankBy, v: number): string {
  if (by === 'positive_pct') return `${v}%`
  if (by === 'posting_frequency_per_week') return `${v}/wk`
  if (by === 'total_posts') return String(v)
  return fmt(v)
}

export function RankingsTab({ filters }: { filters: BenchmarkFilters }) {
  const [by, setBy] = useState<RankBy>('avg_engagement')
  const { data, isLoading, isError, refetch } = useBenchmarkRankings(by, filters)
  const items = data ?? []
  const max = Math.max(1, ...items.map((i) => i[by]))

  return (
    <div>
      <div className="mb-4 flex items-center gap-2">
        <span className="text-sm text-muted-foreground">Rank by</span>
        <Select value={by} onValueChange={(v) => setBy((v as RankBy) ?? 'avg_engagement')}>
          <SelectTrigger className="w-52">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {METRICS.map((m) => (
              <SelectItem key={m.value} value={m.value}>
                {m.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {isError ? (
        <div className="rounded-md border p-10 text-center">
          <p className="text-sm font-medium">Couldn&apos;t load rankings.</p>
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
        <div className="space-y-2">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-12 animate-pulse rounded bg-muted/50" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <div className="rounded-md border p-12 text-center text-sm text-muted-foreground">
          No competitors with data to rank yet.
        </div>
      ) : (
        <ul className="space-y-2">
          {items.map((item) => (
            <li
              key={item.competitor_id}
              className="flex items-center gap-3 rounded-md border p-3"
            >
              <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary/10 text-sm font-semibold text-primary">
                {item.rank}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-medium">
                    {item.competitor_name}
                  </span>
                  <span className="shrink-0 text-sm tabular-nums">
                    {formatMetric(by, item[by])}
                  </span>
                </div>
                <div className="mt-1 h-2 w-full overflow-hidden rounded bg-muted">
                  <div
                    className="h-full bg-primary"
                    style={{ width: `${(item[by] / max) * 100}%` }}
                  />
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
