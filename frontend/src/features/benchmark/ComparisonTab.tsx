import { useState } from 'react'
import { ArrowDown, ArrowUp } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useBenchmarkCompetitors } from './hooks'
import type { BenchmarkFilters, CompetitorBenchmark } from './types'

type SortKey =
  | 'competitor_name'
  | 'total_posts'
  | 'avg_likes'
  | 'avg_comments'
  | 'avg_views'
  | 'positive_pct'
  | 'avg_engagement'
  | 'posting_frequency_per_week'
  | 'rank'

interface SortState {
  key: SortKey
  dir: 'asc' | 'desc'
}

function fmt(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function SortHead({
  label,
  col,
  align = 'left',
  sort,
  onToggle,
}: {
  label: string
  col: SortKey
  align?: 'left' | 'right'
  sort: SortState
  onToggle: (col: SortKey) => void
}) {
  const active = sort.key === col
  return (
    <TableHead className={align === 'right' ? 'text-right' : undefined}>
      <button
        type="button"
        onClick={() => onToggle(col)}
        className={`inline-flex items-center gap-1 hover:text-foreground ${
          align === 'right' ? 'flex-row-reverse' : ''
        } ${active ? 'text-foreground' : ''}`}
      >
        {label}
        {active &&
          (sort.dir === 'asc' ? (
            <ArrowUp className="size-3" />
          ) : (
            <ArrowDown className="size-3" />
          ))}
      </button>
    </TableHead>
  )
}

export function ComparisonTab({ filters }: { filters: BenchmarkFilters }) {
  const { data, isLoading, isError, refetch } = useBenchmarkCompetitors(filters)
  const [sort, setSort] = useState<SortState>({ key: 'rank', dir: 'asc' })

  const items = [...(data ?? [])].sort((a, b) => {
    const av = a[sort.key]
    const bv = b[sort.key]
    if (typeof av === 'number' && typeof bv === 'number') {
      return sort.dir === 'asc' ? av - bv : bv - av
    }
    return sort.dir === 'asc'
      ? String(av).localeCompare(String(bv))
      : String(bv).localeCompare(String(av))
  })

  function toggle(key: SortKey) {
    setSort((s) =>
      s.key === key
        ? { key, dir: s.dir === 'asc' ? 'desc' : 'asc' }
        : {
            key,
            dir: key === 'competitor_name' || key === 'rank' ? 'asc' : 'desc',
          },
    )
  }

  return (
    <div className="overflow-x-auto rounded-md border">
      <Table>
        <TableHeader>
          <TableRow>
            <SortHead label="Competitor" col="competitor_name" sort={sort} onToggle={toggle} />
            <SortHead label="Posts" col="total_posts" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Avg Likes" col="avg_likes" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Avg Comments" col="avg_comments" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Avg Views" col="avg_views" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Sentiment" col="positive_pct" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Engagement" col="avg_engagement" align="right" sort={sort} onToggle={toggle} />
            <TableHead>Content Type</TableHead>
            <SortHead label="Posting Freq." col="posting_frequency_per_week" align="right" sort={sort} onToggle={toggle} />
            <SortHead label="Rank" col="rank" align="right" sort={sort} onToggle={toggle} />
          </TableRow>
        </TableHeader>
        <TableBody>
          {isError ? (
            <TableRow>
              <TableCell colSpan={10} className="py-10 text-center">
                <p className="text-sm font-medium">
                  Couldn&apos;t load the comparison.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-3"
                  onClick={() => void refetch()}
                >
                  Retry
                </Button>
              </TableCell>
            </TableRow>
          ) : isLoading ? (
            [0, 1, 2].map((i) => (
              <TableRow key={i}>
                <TableCell colSpan={10}>
                  <div className="h-6 w-full animate-pulse rounded bg-muted/50" />
                </TableCell>
              </TableRow>
            ))
          ) : items.length === 0 ? (
            <TableRow>
              <TableCell colSpan={10} className="py-12 text-center">
                <p className="text-sm font-medium">No competitors to compare</p>
                <p className="mt-1 text-sm text-muted-foreground">
                  Add competitors and sync their posts first.
                </p>
              </TableCell>
            </TableRow>
          ) : (
            items.map((b: CompetitorBenchmark) => (
              <TableRow key={b.competitor_id}>
                <TableCell className="font-medium">
                  {b.competitor_name}
                </TableCell>
                <TableCell className="text-right">{b.total_posts}</TableCell>
                <TableCell className="text-right">{fmt(b.avg_likes)}</TableCell>
                <TableCell className="text-right">
                  {fmt(b.avg_comments)}
                </TableCell>
                <TableCell className="text-right">{fmt(b.avg_views)}</TableCell>
                <TableCell className="text-right">
                  <Badge variant="secondary">{b.positive_pct}% +</Badge>
                </TableCell>
                <TableCell className="text-right">
                  {fmt(b.avg_engagement)}
                </TableCell>
                <TableCell className="capitalize">
                  {b.most_common_content_type ?? '—'}
                </TableCell>
                <TableCell className="text-right">
                  {b.posting_frequency_per_week}/wk
                </TableCell>
                <TableCell className="text-right font-semibold">
                  #{b.rank}
                </TableCell>
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>
    </div>
  )
}
