import {
  HOOK_STATUS_LABELS,
  HOOK_TYPE_LABELS,
  TONE_LABELS,
} from './types'
import type { Hook, HookStats } from './types'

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
  'Hook',
  'Type',
  'Tone',
  'Confidence',
  'Status',
  'Competitor',
  'Created',
]

function toRow(h: Hook): (string | number)[] {
  return [
    h.title,
    h.hook,
    HOOK_TYPE_LABELS[h.hook_type],
    TONE_LABELS[h.tone],
    pct(h.confidence_score),
    HOOK_STATUS_LABELS[h.status],
    h.competitor_name,
    date(h.created_at),
  ]
}

// ── CSV ────────────────────────────────────────────────────────────────────
export function exportHooksCsv(items: Hook[]): void {
  const rows = items.map(toRow)
  const csv = [HEADERS, ...rows]
    .map((row) => row.map(csvCell).join(','))
    .join('\n')

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `hooks-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// ── Print (PDF via the browser's Save-as-PDF) ────────────────────────────────
function summaryHtml(items: Hook[], stats?: HookStats): string {
  const cards = stats
    ? (
        [
          ['Total Hooks', String(stats.total)],
          ['High Confidence', String(stats.high_confidence)],
          ['Avg Confidence', pct(stats.avg_confidence)],
          ['Copied', String(stats.copied)],
          ['Generated Today', String(stats.generated_today)],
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
      (h) =>
        `<tr><td>${esc(h.title)}</td><td>${esc(h.hook)}</td>` +
        `<td>${esc(HOOK_TYPE_LABELS[h.hook_type])}</td><td>${esc(TONE_LABELS[h.tone])}</td>` +
        `<td>${pct(h.confidence_score)}</td><td>${esc(HOOK_STATUS_LABELS[h.status])}</td>` +
        `<td>${esc(h.competitor_name)}</td><td>${esc(date(h.created_at))}</td></tr>`,
    )
    .join('')

  return `<!doctype html><html><head><meta charset="utf-8"><title>AI Hooks</title>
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
    <h1>AI Marketing Hooks</h1>
    <div class="meta">Generated ${esc(new Date().toLocaleString())}</div>
    <div class="cards">${cards}</div>
    <table><thead><tr>
      ${HEADERS.map((h) => `<th>${esc(h)}</th>`).join('')}
    </tr></thead><tbody>${rows}</tbody></table>
  </body></html>`
}

export function printHooksSummary(items: Hook[], stats?: HookStats): void {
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
