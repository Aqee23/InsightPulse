import { useState } from 'react'
import { Link } from 'react-router'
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
import { useAnalysisHistory } from '@/features/analysis/hooks'
import type { EngagementLevel, Sentiment } from '@/features/analysis/types'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'

const PAGE_SIZE = 15

const SENTIMENT_VARIANT: Record<
  Sentiment,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  positive: 'default',
  neutral: 'secondary',
  mixed: 'outline',
  negative: 'destructive',
}
const ENGAGEMENT_VARIANT: Record<
  EngagementLevel,
  'default' | 'secondary' | 'outline'
> = { high: 'default', medium: 'secondary', low: 'outline' }

export default function AnalysisHistoryPage() {
  const [page, setPage] = useState(1)
  const { data, isLoading, isError, refetch } = useAnalysisHistory({
    page,
    page_size: PAGE_SIZE,
  })
  const items = data?.items ?? []
  const totalPages = Math.max(1, data?.pages ?? 1)

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analysis</h1>
        <p className="text-sm text-muted-foreground">
          AI analyses across your competitors&apos; posts.
        </p>
      </div>

      <div className="mt-6 overflow-x-auto rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Post</TableHead>
              <TableHead>Platform</TableHead>
              <TableHead>Sentiment</TableHead>
              <TableHead>Engagement</TableHead>
              <TableHead className="text-right">Confidence</TableHead>
              <TableHead>Updated</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isError ? (
              <TableRow>
                <TableCell colSpan={6} className="py-10 text-center">
                  <p className="text-sm font-medium">
                    Couldn&apos;t load analyses.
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
                  <TableCell colSpan={6}>
                    <div className="h-6 w-full animate-pulse rounded bg-muted/50" />
                  </TableCell>
                </TableRow>
              ))
            ) : items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={6} className="py-12 text-center">
                  <p className="text-sm font-medium">No analyses yet</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Open a post and run AI analysis to see it here.
                  </p>
                </TableCell>
              </TableRow>
            ) : (
              items.map((a) => (
                <TableRow key={a.id}>
                  <TableCell className="max-w-xs">
                    <Link
                      to={`/dashboard/posts/${a.post_id}`}
                      className="line-clamp-1 hover:underline"
                    >
                      {a.post_caption ?? `Post #${a.post_id}`}
                    </Link>
                    <div className="text-xs text-muted-foreground">
                      {a.competitor_name} · @{a.username}
                    </div>
                  </TableCell>
                  <TableCell>
                    <Badge variant="secondary">
                      {PLATFORM_LABELS[a.platform]}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={SENTIMENT_VARIANT[a.sentiment]}>
                      {a.sentiment}
                    </Badge>
                  </TableCell>
                  <TableCell>
                    <Badge variant={ENGAGEMENT_VARIANT[a.engagement_prediction]}>
                      {a.engagement_prediction}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    {Math.round(a.confidence_score * 100)}%
                  </TableCell>
                  <TableCell className="text-sm text-muted-foreground">
                    {new Date(a.updated_at).toLocaleDateString()}
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {data && data.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {data.total} analysis{data.total === 1 ? '' : 'es'}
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
