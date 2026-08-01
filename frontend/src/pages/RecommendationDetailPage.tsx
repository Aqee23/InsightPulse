import { Link, useParams } from 'react-router'
import { ArrowLeft, RefreshCw } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  useRecommendation,
  useRunForCompetitor,
  useUpdateRecommendationStatus,
} from '@/features/recommendations/hooks'
import {
  CATEGORY_LABELS,
  STATUS_LABELS,
  STATUSES,
} from '@/features/recommendations/types'
import type {
  Priority,
  RecommendationStatus,
} from '@/features/recommendations/types'
import { cn } from '@/lib/utils'

const PRIORITY_VARIANT: Record<
  Priority,
  'default' | 'secondary' | 'destructive'
> = {
  high: 'destructive',
  medium: 'default',
  low: 'secondary',
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString()
}

export default function RecommendationDetailPage() {
  const { id } = useParams()
  const recId = Number(id)
  const { data: rec, isLoading, isError } = useRecommendation(recId)
  const statusMutation = useUpdateRecommendationStatus()
  const refresh = useRunForCompetitor()

  const back = (
    <Link
      to="/dashboard/recommendations"
      className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      Back to recommendations
    </Link>
  )

  if (isError) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-8">
        {back}
        <div className="mt-6 rounded-md border p-12 text-center text-sm font-medium">
          Recommendation not found
        </div>
      </div>
    )
  }

  if (isLoading || !rec) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-8">
        {back}
        <div className="mt-6 h-48 animate-pulse rounded-lg bg-muted/50" />
      </div>
    )
  }

  // We store created_at + updated_at (no per-transition history table), so the
  // timeline reflects creation and the most recent change.
  const events: { label: string; at: string }[] = [
    { label: 'Created', at: rec.created_at },
  ]
  if (rec.updated_at !== rec.created_at) {
    events.push({ label: STATUS_LABELS[rec.status], at: rec.updated_at })
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-8">
      {back}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Badge variant={PRIORITY_VARIANT[rec.priority]} className="capitalize">
          {rec.priority}
        </Badge>
        <Badge variant="outline">{CATEGORY_LABELS[rec.category]}</Badge>
        <Badge variant="secondary">{STATUS_LABELS[rec.status]}</Badge>
        <span className="text-sm text-muted-foreground">
          {Math.round(rec.confidence_score * 100)}% confidence
        </span>
      </div>

      <h1 className="mt-3 text-2xl font-bold tracking-tight">{rec.title}</h1>
      <Link
        to={`/dashboard/competitors/${rec.competitor_id}`}
        className="text-sm text-muted-foreground hover:underline"
      >
        {rec.competitor_name}
      </Link>

      {/* Status controls + refresh */}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Select
          value={rec.status}
          onValueChange={(v) =>
            statusMutation.mutate({
              id: rec.id,
              status: (v ?? rec.status) as RecommendationStatus,
            })
          }
        >
          <SelectTrigger className="h-8 w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {STATUS_LABELS[s]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refresh.mutate(rec.competitor_id)}
          disabled={refresh.isPending}
        >
          <RefreshCw className="size-4" />
          {refresh.isPending ? 'Refreshing…' : 'Refresh recommendation'}
        </Button>
      </div>
      {refresh.isSuccess && (
        <p className="mt-2 text-xs text-muted-foreground">
          Regenerated from the latest benchmark data.
        </p>
      )}

      <Card className="mt-6">
        <CardContent className="flex flex-col gap-4 pt-6">
          <div>
            <p className="text-xs text-muted-foreground">Suggested action</p>
            <p className="mt-1 text-sm">{rec.description}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Reason</p>
            <p className="mt-1 text-sm">{rec.reason}</p>
          </div>
        </CardContent>
      </Card>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <Card>
          <CardContent className="flex flex-col gap-3 pt-6">
            <p className="text-sm font-medium">Source benchmark</p>
            <Row label="Competitor">
              <Link
                to={`/dashboard/competitors/${rec.competitor_id}`}
                className="hover:underline"
              >
                {rec.competitor_name}
              </Link>
            </Row>
            <Row label="Category">{CATEGORY_LABELS[rec.category]}</Row>
            <Row label="Generated by">
              <span className="capitalize">{rec.provider}</span>
            </Row>
            <Row label="Confidence">
              {Math.round(rec.confidence_score * 100)}%
            </Row>
            <Link
              to="/dashboard/benchmark"
              className={cn(
                buttonVariants({ variant: 'outline', size: 'sm' }),
                'mt-1 w-fit',
              )}
            >
              View benchmark
            </Link>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex flex-col gap-3 pt-6">
            <p className="text-sm font-medium">Status timeline</p>
            <ol className="flex flex-col gap-4 border-l pl-4">
              {events.map((e) => (
                <li key={`${e.label}-${e.at}`} className="relative">
                  <span className="absolute -left-[21px] top-1 size-2 rounded-full bg-primary" />
                  <p className="text-sm font-medium">{e.label}</p>
                  <p className="text-xs text-muted-foreground">
                    {formatDateTime(e.at)}
                  </p>
                </li>
              ))}
            </ol>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

function Row({
  label,
  children,
}: {
  label: string
  children: React.ReactNode
}) {
  return (
    <div className="flex items-center justify-between gap-3 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="text-right">{children}</span>
    </div>
  )
}
