import {
  CATEGORY_LABELS,
  STRATEGY_STATUS_LABELS,
  STRATEGY_TYPE_LABELS,
} from './types'
import type { Strategy, StrategyStats } from './types'

// Same technique as the Module 8 benchmark export: a Blob download for CSV and
// a hidden-iframe print for PDF (via the browser's Save-as-PDF).

function esc(v: string): string {
  return v.replace(
    /[&<>"']/g,
    (c) =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[
        c
      ] as string,
  )
}

function csvCell(v: string | number | null): string {
  const s = String(v ?? '')
  // Guard string cells against CSV/Excel formula injection: neutralize a
  // leading formula trigger. Numbers pass through so a negative value keeps its
  // meaning (e.g. -5 stays -5, not '-5).
  const safe = typeof v === 'string' && /^[=+\-@\t\r]/.test(s) ? `'${s}` : s
  return /[",\n]/.test(safe) ? `"${safe.replace(/"/g, '""')}"` : safe
}

const pct = (n: number) => `${Math.round(n * 100)}%`
const date = (iso: string) => new Date(iso).toLocaleDateString()

const HEADERS = [
  'Title',
  'Strategy',
  'Type',
  'Category',
  'Confidence',
  'Status',
  'Competitor',
  'Created',
]

function toRow(s: Strategy): (string | number)[] {
  return [
    s.title,
    s.description,
    STRATEGY_TYPE_LABELS[s.strategy_type],
    CATEGORY_LABELS[s.category],
    pct(s.confidence_score),
    STRATEGY_STATUS_LABELS[s.status],
    s.competitor_name,
    date(s.created_at),
  ]
}

// ── CSV ────────────────────────────────────────────────────────────────────
export function exportStrategiesCsv(items: Strategy[]): void {
  const rows = items.map(toRow)
  const csv = [HEADERS, ...rows]
    .map((row) => row.map(csvCell).join(','))
    .join('\n')

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `strategies-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// ── Print (PDF via the browser's Save-as-PDF) ────────────────────────────────
function summaryHtml(items: Strategy[], stats?: StrategyStats): string {
  const cards = stats
    ? (
        [
          ['Total Strategies', String(stats.total)],
          ['Stop', String(stats.stop)],
          ['Start', String(stats.start)],
          ['Continue', String(stats.continue_)],
          ['Avg Confidence', pct(stats.avg_confidence)],
        ] as const
      )
        .map(
          ([l, v]) =>
            `<div class="card"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div></div>`,
        )
        .join('')
    : ''

  const rows = items
    .map(
      (s) =>
        `<tr><td>${esc(s.title)}</td><td>${esc(s.description)}</td>` +
        `<td>${esc(STRATEGY_TYPE_LABELS[s.strategy_type])}</td>` +
        `<td>${esc(CATEGORY_LABELS[s.category])}</td>` +
        `<td>${pct(s.confidence_score)}</td>` +
        `<td>${esc(STRATEGY_STATUS_LABELS[s.status])}</td>` +
        `<td>${esc(s.competitor_name)}</td><td>${esc(date(s.created_at))}</td></tr>`,
    )
    .join('')

  return `<!doctype html><html><head><meta charset="utf-8"><title>Strategies</title>
    <style>
      body{font-family:system-ui,-apple-system,sans-serif;padding:24px;color:#111}
      h1{margin:0 0 4px;font-size:20px}
      .meta{color:#666;font-size:12px;margin-bottom:16px}
      .cards{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:20px}
      .card{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:120px}
      .card .l{font-size:11px;color:#666}
      .card .v{font-size:18px;font-weight:700}
      table{width:100%;border-collapse:collapse;font-size:12px}
      th,td{border:1px solid #ddd;padding:6px 8px;text-align:left}
      th{background:#f5f5f5}
    </style></head><body>
    <h1>Stop / Start / Continue Strategies</h1>
    <div class="meta">Generated ${esc(new Date().toLocaleString())}</div>
    <div class="cards">${cards}</div>
    <table><thead><tr>
      ${HEADERS.map((h) => `<th>${esc(h)}</th>`).join('')}
    </tr></thead><tbody>${rows}</tbody></table>
  </body></html>`
}

export function printStrategiesSummary(
  items: Strategy[],
  stats?: StrategyStats,
): void {
  const iframe = document.createElement('iframe')
  iframe.style.position = 'fixed'
  iframe.style.right = '0'
  iframe.style.bottom = '0'
  iframe.style.width = '0'
  iframe.style.height = '0'
  iframe.style.border = '0'
  document.body.appendChild(iframe)

  const win = iframe.contentWindow
  if (!win) return
  win.document.open()
  win.document.write(summaryHtml(items, stats))
  win.document.close()

  window.setTimeout(() => {
    win.focus()
    win.print()
    window.setTimeout(() => iframe.remove(), 1000)
  }, 300)
}
