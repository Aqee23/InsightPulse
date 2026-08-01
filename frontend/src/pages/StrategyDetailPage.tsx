import { Link, useParams } from 'react-router'
import { ArrowLeft, RefreshCw } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  useGenerateForCompetitor,
  useStrategy,
  useUpdateStrategyStatus,
} from '@/features/strategies/hooks'
import {
  CATEGORY_LABELS,
  STRATEGY_STATUS_LABELS,
  STRATEGY_STATUSES,
  STRATEGY_TYPE_LABELS,
} from '@/features/strategies/types'
import type {
  StrategyStatus,
  StrategyType,
} from '@/features/strategies/types'

const TYPE_VARIANT: Record<
  StrategyType,
  'default' | 'secondary' | 'destructive'
> = {
  stop: 'destructive',
  start: 'default',
  continue: 'secondary',
}

const STATUS_VARIANT: Record<
  StrategyStatus,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  new: 'secondary',
  approved: 'default',
  implemented: 'outline',
  ignored: 'destructive',
}

function formatDateTime(iso: string): string {
  return new Date(iso).toLocaleString()
}

export default function StrategyDetailPage() {
  const { id } = useParams()
  const strategyId = Number(id)
  const { data: strategy, isLoading, isError } = useStrategy(strategyId)
  const statusMutation = useUpdateStrategyStatus()
  const refresh = useGenerateForCompetitor()

  const back = (
    <Link
      to="/dashboard/strategies"
      className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      Back to strategies
    </Link>
  )

  if (isError) {
    return (
      <div className="mx-auto w-full max-w-3xl px-4 py-8">
        {back}
        <div className="mt-6 rounded-md border p-12 text-center text-sm font-medium">
          Strategy not found
        </div>
      </div>
    )
  }

  if (isLoading || !strategy) {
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
    { label: 'Created', at: strategy.created_at },
  ]
  if (strategy.updated_at !== strategy.created_at) {
    events.push({
      label: STRATEGY_STATUS_LABELS[strategy.status],
      at: strategy.updated_at,
    })
  }

  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-8">
      {back}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Badge variant={TYPE_VARIANT[strategy.strategy_type]}>
          {STRATEGY_TYPE_LABELS[strategy.strategy_type]}
        </Badge>
        <Badge variant="outline">{CATEGORY_LABELS[strategy.category]}</Badge>
        <Badge variant={STATUS_VARIANT[strategy.status]}>
          {STRATEGY_STATUS_LABELS[strategy.status]}
        </Badge>
        <span className="text-sm text-muted-foreground">
          {Math.round(strategy.confidence_score * 100)}% confidence
        </span>
      </div>

      <h1 className="mt-3 text-2xl font-bold tracking-tight">
        {strategy.title}
      </h1>
      <Link
        to={`/dashboard/competitors/${strategy.competitor_id}`}
        className="text-sm text-muted-foreground hover:underline"
      >
        {strategy.competitor_name}
      </Link>

      {/* Status control + refresh */}
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Select
          value={strategy.status}
          onValueChange={(v) =>
            statusMutation.mutate({
              id: strategy.id,
              status: (v ?? strategy.status) as StrategyStatus,
            })
          }
        >
          <SelectTrigger className="h-8 w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {STRATEGY_STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {STRATEGY_STATUS_LABELS[s]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Button
          variant="outline"
          size="sm"
          onClick={() => refresh.mutate(strategy.competitor_id)}
          disabled={refresh.isPending}
        >
          <RefreshCw className="size-4" />
          {refresh.isPending ? 'Refreshing…' : 'Refresh strategy'}
        </Button>
      </div>
      {refresh.isSuccess && (
        <p className="mt-2 text-xs text-muted-foreground">
          Regenerated from the latest benchmark, recommendations and hooks.
        </p>
      )}

      <Card className="mt-6">
        <CardContent className="flex flex-col gap-4 pt-6">
          <div>
            <p className="text-xs text-muted-foreground">Strategy</p>
            <p className="mt-1 text-sm">{strategy.description}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Reason</p>
            <p className="mt-1 text-sm">{strategy.reason}</p>
          </div>
        </CardContent>
      </Card>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <Card>
          <CardContent className="flex flex-col gap-3 pt-6">
            <p className="text-sm font-medium">Derived from</p>
            <Row label="Source benchmark">
              <Link to="/dashboard/benchmark" className="hover:underline">
                View benchmark
              </Link>
            </Row>
            <Row label="Source recommendation">
              {strategy.recommendation_id ? (
                <Link
                  to={`/dashboard/recommendations/${strategy.recommendation_id}`}
                  className="hover:underline"
                >
                  View recommendation
                </Link>
              ) : (
                <span className="text-muted-foreground">—</span>
              )}
            </Row>
            <Row label="Source hook">
              {strategy.hook_id ? (
                <Link
                  to={`/dashboard/hooks/${strategy.hook_id}`}
                  className="hover:underline"
                >
                  View hook
                </Link>
              ) : (
                <span className="text-muted-foreground">—</span>
              )}
            </Row>
            <Row label="Generated by">
              <span className="capitalize">{strategy.provider}</span>
            </Row>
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
