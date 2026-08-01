import { useState } from 'react'
import { Download, FileText } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { listRecommendations } from './api'
import {
  exportRecommendationsCsv,
  printRecommendationsSummary,
} from './export'
import { useRecommendationStats } from './hooks'
import type { Recommendation, RecommendationFilters } from './types'

/** The list is paginated, so gather every matching row (100 at a time). */
async function fetchAll(
  filters: RecommendationFilters,
): Promise<Recommendation[]> {
  const all: Recommendation[] = []
  let page = 1
  for (;;) {
    const res = await listRecommendations({ ...filters, page, page_size: 100 })
    all.push(...res.items)
    if (res.items.length === 0 || all.length >= res.total) break
    page += 1
  }
  return all
}

export function RecommendationExportMenu({
  filters,
}: {
  filters: RecommendationFilters
}) {
  const stats = useRecommendationStats(filters).data
  const [busy, setBusy] = useState<'csv' | 'pdf' | null>(null)
  const disabled = !stats || stats.total === 0

  async function run(kind: 'csv' | 'pdf') {
    setBusy(kind)
    try {
      const rows = await fetchAll(filters)
      if (kind === 'csv') exportRecommendationsCsv(rows)
      else printRecommendationsSummary(rows, stats)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="flex items-center gap-2">
      <Button
        variant="outline"
        size="sm"
        disabled={disabled || busy !== null}
        onClick={() => void run('csv')}
      >
        <Download className="size-4" />
        {busy === 'csv' ? 'Exporting…' : 'CSV'}
      </Button>
      <Button
        variant="outline"
        size="sm"
        disabled={disabled || busy !== null}
        onClick={() => void run('pdf')}
      >
        <FileText className="size-4" />
        {busy === 'pdf' ? 'Preparing…' : 'PDF'}
      </Button>
    </div>
  )
}
