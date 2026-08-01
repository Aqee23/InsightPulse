import { ArrowRight, Ban, Compass, Gauge, Play } from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'
import { useStrategyStats } from './hooks'
import type { StrategyFilters } from './types'

/** KPI row driven by the aggregate /strategies/stats endpoint. */
export function StatCards({ filters = {} }: { filters?: StrategyFilters }) {
  const { data, isLoading } = useStrategyStats(filters)

  if (isLoading || !data) {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, i) => (
          <div key={i} className="h-24 animate-pulse rounded-lg bg-muted/50" />
        ))}
      </div>
    )
  }

  const cards: { label: string; value: string | number; icon: LucideIcon }[] = [
    { label: 'Total Strategies', value: data.total, icon: Compass },
    { label: 'Stop', value: data.stop, icon: Ban },
    { label: 'Start', value: data.start, icon: Play },
    { label: 'Continue', value: data.continue_, icon: ArrowRight },
    {
      label: 'Avg Confidence',
      value: `${Math.round(data.avg_confidence * 100)}%`,
      icon: Gauge,
    },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
      {cards.map((c) => (
        <Card key={c.label}>
          <CardContent className="pt-6">
            <div className="flex items-center justify-between">
              <p className="text-xs text-muted-foreground">{c.label}</p>
              <c.icon className="size-4 text-muted-foreground" />
            </div>
            <p className="mt-2 text-2xl font-bold">{c.value}</p>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
