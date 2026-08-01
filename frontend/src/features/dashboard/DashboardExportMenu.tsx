import { Download, FileText } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useBenchmarkCompetitors } from '@/features/benchmark/hooks'
import {
  exportCompetitorsCsv,
  exportDashboardCsv,
  printCompetitorReport,
  printExecutiveReport,
} from './export'
import { useDashboard } from './hooks'
import type { DashboardFilters } from './types'

export function DashboardExportMenu({
  filters = {},
}: {
  filters?: DashboardFilters
}) {
  const summary = useDashboard(filters).data
  const competitors =
    useBenchmarkCompetitors({
      competitor_ids: filters.competitor_ids,
      platform: filters.platform as never,
      sentiment: filters.sentiment,
      date_from: filters.date_from,
      date_to: filters.date_to,
    }).data ?? []
  const disabled = !summary

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Button
        variant="outline"
        size="sm"
        disabled={disabled}
        onClick={() => summary && exportDashboardCsv(summary)}
      >
        <Download className="size-4" />
        Dashboard CSV
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={disabled}
        onClick={() => summary && printExecutiveReport(summary, competitors)}
      >
        <FileText className="size-4" />
        Executive PDF
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={competitors.length === 0}
        onClick={() => exportCompetitorsCsv(competitors)}
      >
        <Download className="size-4" />
        Competitors CSV
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={competitors.length === 0}
        onClick={() => printCompetitorReport(competitors)}
      >
        <FileText className="size-4" />
        Competitors PDF
      </Button>
    </div>
  )
}
