import { Download, FileText } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { exportBenchmarkCsv, printBenchmarkSummary } from './export'
import { useBenchmarkCompetitors, useBenchmarkOverview } from './hooks'
import type { BenchmarkFilters } from './types'

export function ExportMenu({ filters }: { filters: BenchmarkFilters }) {
  const competitors = useBenchmarkCompetitors(filters).data ?? []
  const overview = useBenchmarkOverview(filters).data
  const disabled = competitors.length === 0

  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        size="sm"
        disabled={disabled}
        onClick={() => exportBenchmarkCsv(competitors)}
      >
        <Download className="size-4" />
        CSV
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={disabled || !overview}
        onClick={() => overview && printBenchmarkSummary(overview, competitors)}
      >
        <FileText className="size-4" />
        PDF
      </Button>
    </div>
  )
}
