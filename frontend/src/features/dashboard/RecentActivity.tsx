import { useMemo } from 'react'
import {
  Building2,
  Compass,
  Lightbulb,
  Megaphone,
  RefreshCw,
  Share2,
  Sparkles,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { useAnalysisHistory } from '@/features/analysis/hooks'
import { useCompetitors } from '@/features/competitors/hooks'
import { useHooks } from '@/features/hooks/hooks'
import { useRecommendations } from '@/features/recommendations/hooks'
import { useAllSocialAccounts } from '@/features/social-accounts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import { useStrategies } from '@/features/strategies/hooks'
import { timeAgo } from './time'

interface ActivityEvent {
  key: string
  icon: LucideIcon
  label: string
  detail: string
  at: string
}

const RECENT = 8

export function RecentActivity() {
  // All sources come from existing endpoints — no new backend.
  const competitors = useCompetitors({
    page: 1,
    page_size: 5,
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  const accounts = useAllSocialAccounts()
  const analyses = useAnalysisHistory({ page: 1, page_size: 5 })
  const recs = useRecommendations({
    sort_by: 'created_at',
    order: 'desc',
    page_size: 5,
  })
  const hooks = useHooks({
    sort_by: 'created_at',
    order: 'desc',
    page_size: 5,
  })
  const strategies = useStrategies({
    sort_by: 'created_at',
    order: 'desc',
    page_size: 5,
  })

  const loading =
    competitors.isLoading ||
    accounts.isLoading ||
    analyses.isLoading ||
    recs.isLoading ||
    hooks.isLoading ||
    strategies.isLoading

  const events = useMemo<ActivityEvent[]>(() => {
    const out: ActivityEvent[] = []

    for (const c of competitors.data?.items ?? []) {
      out.push({
        key: `comp-${c.id}`,
        icon: Building2,
        label: 'Competitor added',
        detail: c.company_name,
        at: c.created_at,
      })
    }
    for (const a of accounts.data ?? []) {
      out.push({
        key: `acct-${a.id}`,
        icon: Share2,
        label: 'Account connected',
        detail: `${PLATFORM_LABELS[a.platform]} · ${a.competitor_name ?? ''}`,
        at: a.created_at,
      })
      if (a.last_sync) {
        out.push({
          key: `sync-${a.id}`,
          icon: RefreshCw,
          label: 'Posts synced',
          detail: `${a.competitor_name ?? PLATFORM_LABELS[a.platform]}`,
          at: a.last_sync,
        })
      }
    }
    for (const an of analyses.data?.items ?? []) {
      out.push({
        key: `ana-${an.id}`,
        icon: Sparkles,
        label: 'AI analysis completed',
        detail: `${an.competitor_name} · ${PLATFORM_LABELS[an.platform]}`,
        at: an.created_at,
      })
    }
    for (const r of recs.data?.items ?? []) {
      out.push({
        key: `rec-${r.id}`,
        icon: Lightbulb,
        label: 'Recommendation generated',
        detail: r.title,
        at: r.created_at,
      })
    }
    for (const hk of hooks.data?.items ?? []) {
      out.push({
        key: `hook-${hk.id}`,
        icon: Megaphone,
        label: 'Hook generated',
        detail: hk.title,
        at: hk.created_at,
      })
    }
    for (const s of strategies.data?.items ?? []) {
      out.push({
        key: `strat-${s.id}`,
        icon: Compass,
        label: 'Strategy generated',
        detail: s.title,
        at: s.created_at,
      })
    }

    return out
      .sort((x, y) => new Date(y.at).getTime() - new Date(x.at).getTime())
      .slice(0, RECENT)
  }, [
    competitors.data,
    accounts.data,
    analyses.data,
    recs.data,
    hooks.data,
    strategies.data,
  ])

  return (
    <Card>
      <CardContent className="pt-6">
        <p className="mb-4 text-sm font-medium">Recent activity</p>

        {loading ? (
          <div className="flex flex-col gap-3">
            {Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="h-10 animate-pulse rounded-md bg-muted/50" />
            ))}
          </div>
        ) : events.length === 0 ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            No activity yet — add a competitor to get started.
          </p>
        ) : (
          <ol className="flex flex-col gap-4">
            {events.map((e) => (
              <li key={e.key} className="flex items-start gap-3">
                <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-muted">
                  <e.icon className="size-4 text-muted-foreground" />
                </span>
                <div className="min-w-0">
                  <p className="text-sm font-medium">{e.label}</p>
                  <p className="truncate text-xs text-muted-foreground">
                    {e.detail}
                  </p>
                </div>
                <span className="ml-auto shrink-0 text-xs text-muted-foreground">
                  {timeAgo(e.at)}
                </span>
              </li>
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  )
}
