import { Sparkles } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { getApiErrorMessage } from '@/lib/api-error'
import { useAnalysis, useRunAnalysis } from './hooks'
import type { EngagementLevel, Sentiment } from './types'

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
> = {
  high: 'default',
  medium: 'secondary',
  low: 'outline',
}

export function AnalysisPanel({ postId }: { postId: number }) {
  const { data: analysis, isLoading } = useAnalysis(postId)
  const run = useRunAnalysis()

  const header = (
    <div className="flex items-center justify-between">
      <h2 className="flex items-center gap-2 text-lg font-semibold">
        <Sparkles className="size-5 text-primary" />
        AI Analysis
      </h2>
      {analysis && (
        <Button
          size="sm"
          variant="outline"
          disabled={run.isPending}
          onClick={() => run.mutate({ postId, force: true })}
        >
          {run.isPending ? 'Refreshing…' : 'Refresh'}
        </Button>
      )}
    </div>
  )

  if (isLoading) {
    return (
      <section className="mt-8">
        {header}
        <div className="mt-3 h-40 animate-pulse rounded-lg bg-muted/50" />
      </section>
    )
  }

  return (
    <section className="mt-8">
      {header}

      {run.isError && (
        <p className="mt-2 text-sm text-destructive">
          {getApiErrorMessage(run.error, 'Analysis failed')}
        </p>
      )}

      {!analysis ? (
        <Card className="mt-3">
          <CardContent className="flex flex-col items-center gap-3 py-10 text-center">
            <p className="text-sm text-muted-foreground">
              This post hasn&apos;t been analyzed yet.
            </p>
            <Button
              disabled={run.isPending}
              onClick={() => run.mutate({ postId, force: false })}
            >
              <Sparkles className="size-4" />
              {run.isPending ? 'Analyzing…' : 'Run analysis'}
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card className="mt-3">
          <CardContent className="flex flex-col gap-4 pt-6">
            <div>
              <p className="text-xs text-muted-foreground">Summary</p>
              <p className="mt-1 text-sm">{analysis.summary}</p>
            </div>

            <div className="flex flex-wrap gap-2">
              <Badge variant={SENTIMENT_VARIANT[analysis.sentiment]}>
                {analysis.sentiment}
              </Badge>
              <Badge variant="outline">tone: {analysis.tone}</Badge>
              <Badge variant="outline">type: {analysis.content_type}</Badge>
              <Badge variant={ENGAGEMENT_VARIANT[analysis.engagement_prediction]}>
                engagement: {analysis.engagement_prediction}
              </Badge>
              <Badge variant="outline">lang: {analysis.language}</Badge>
            </div>

            <div>
              <p className="text-xs text-muted-foreground">
                Confidence — {Math.round(analysis.confidence_score * 100)}%
              </p>
              <div className="mt-1 h-2 w-full overflow-hidden rounded bg-muted">
                <div
                  className="h-full bg-primary"
                  style={{
                    width: `${Math.round(analysis.confidence_score * 100)}%`,
                  }}
                />
              </div>
            </div>

            <Chips label="Keywords" items={analysis.keywords} />
            <Chips label="Hashtags" items={analysis.hashtags} />

            <div>
              <p className="text-xs text-muted-foreground">Call to action</p>
              <p className="mt-1 text-sm">{analysis.cta ?? '—'}</p>
            </div>
          </CardContent>
        </Card>
      )}
    </section>
  )
}

function Chips({ label, items }: { label: string; items: string[] }) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      {items.length === 0 ? (
        <p className="mt-1 text-sm">—</p>
      ) : (
        <div className="mt-1 flex flex-wrap gap-1.5">
          {items.map((item) => (
            <span
              key={item}
              className="rounded-full bg-muted px-2 py-0.5 text-xs"
            >
              {item}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
