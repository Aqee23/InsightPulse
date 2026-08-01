import { useState } from 'react'
import { Download, FileText } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { listHooks } from './api'
import { exportHooksCsv, printHooksSummary } from './export'
import { useHookStats } from './hooks'
import type { Hook, HookFilters } from './types'

/** The list is paginated, so gather every matching row (100 at a time). */
async function fetchAll(filters: HookFilters): Promise<Hook[]> {
  const all: Hook[] = []
  let page = 1
  for (;;) {
    const res = await listHooks({ ...filters, page, page_size: 100 })
    all.push(...res.items)
    if (res.items.length === 0 || all.length >= res.total) break
    page += 1
  }
  return all
}

export function HookExportMenu({ filters }: { filters: HookFilters }) {
  const stats = useHookStats(filters).data
  const [busy, setBusy] = useState<'csv' | 'pdf' | null>(null)
  const disabled = !stats || stats.total === 0

  async function run(kind: 'csv' | 'pdf') {
    setBusy(kind)
    try {
      const rows = await fetchAll(filters)
      if (kind === 'csv') exportHooksCsv(rows)
      else printHooksSummary(rows, stats)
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
