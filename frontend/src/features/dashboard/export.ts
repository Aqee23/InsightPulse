import type { CompetitorBenchmark } from '@/features/benchmark/types'
import type { DashboardSummary } from './types'

// Same technique as the Module 8 benchmark export: Blob download for CSV and a
// hidden-iframe print for PDF (via the browser's Save-as-PDF).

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

const fmt = (n: number) =>
  Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)

function download(filename: string, content: string, type: string): void {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function print(html: string): void {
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
  win.document.write(html)
  win.document.close()
  window.setTimeout(() => {
    win.focus()
    win.print()
    window.setTimeout(() => iframe.remove(), 1000)
  }, 300)
}

const today = () => new Date().toISOString().slice(0, 10)

// ── shared data shapes ──────────────────────────────────────────────────────
function kpiRows(s: DashboardSummary): [string, string][] {
  return [
    ['Total Competitors', String(s.total_competitors)],
    ['Connected Accounts', String(s.active_accounts)],
    ['Total Posts', String(s.total_posts)],
    ['AI Analyses', String(s.analyzed_posts)],
    ['Recommendations', String(s.recommendations)],
    ['High Priority Recommendations', String(s.high_priority_recommendations)],
    ['Hooks Generated', String(s.hooks_generated)],
    ['Stop Actions', String(s.stop_actions)],
    ['Start Actions', String(s.start_actions)],
    ['Continue Actions', String(s.continue_actions)],
    ['Average Sentiment', `${Math.round(s.average_sentiment)}%`],
    ['Average Engagement', String(Math.round(s.average_engagement))],
    ['Average AI Confidence', `${Math.round(s.average_ai_confidence * 100)}%`],
  ]
}

const COMPETITOR_HEADERS = [
  'Rank',
  'Competitor',
  'Posts',
  'Avg Engagement',
  'Positive %',
  'Posts/Week',
]
function competitorRow(c: CompetitorBenchmark): (string | number)[] {
  return [
    c.rank,
    c.competitor_name,
    c.total_posts,
    Math.round(c.avg_engagement),
    `${Math.round(c.positive_pct)}%`,
    c.posting_frequency_per_week.toFixed(1),
  ]
}

function insights(s: DashboardSummary): string[] {
  const strategies = s.stop_actions + s.start_actions + s.continue_actions
  return [
    `Tracking ${s.total_competitors} competitors across ${fmt(s.total_posts)} posts.`,
    `${s.analyzed_posts} posts analyzed at ${Math.round(s.average_ai_confidence * 100)}% average AI confidence.`,
    `${s.high_priority_recommendations} high-priority recommendations awaiting action.`,
    `${s.stop_actions} Stop, ${s.start_actions} Start, ${s.continue_actions} Continue strategies (${strategies} total).`,
    `Sentiment ${Math.round(s.average_sentiment)}% positive; engagement ${fmt(s.average_engagement)} per post.`,
  ]
}

const STYLE = `
  body{font-family:system-ui,-apple-system,sans-serif;padding:24px;color:#111}
  h1{margin:0 0 4px;font-size:20px} h2{font-size:14px;margin:20px 0 8px}
  .meta{color:#666;font-size:12px;margin-bottom:16px}
  .cards{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:12px}
  .card{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:150px}
  .card .l{font-size:11px;color:#666} .card .v{font-size:18px;font-weight:700}
  ul{font-size:13px;color:#333} li{margin:4px 0}
  table{width:100%;border-collapse:collapse;font-size:12px}
  th,td{border:1px solid #ddd;padding:6px 8px;text-align:left} th{background:#f5f5f5}`

function competitorTableHtml(competitors: CompetitorBenchmark[]): string {
  if (competitors.length === 0) return ''
  const head = COMPETITOR_HEADERS.map((h) => `<th>${esc(h)}</th>`).join('')
  const body = [...competitors]
    .sort((a, b) => a.rank - b.rank)
    .map(
      (c) =>
        `<tr>${competitorRow(c)
          .map((v) => `<td>${esc(String(v))}</td>`)
          .join('')}</tr>`,
    )
    .join('')
  return `<h2>Competitor Performance</h2><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`
}

// ── CSV ─────────────────────────────────────────────────────────────────────
export function exportDashboardCsv(s: DashboardSummary): void {
  const rows = [['Metric', 'Value'], ...kpiRows(s)]
  const csv = rows.map((r) => r.map(csvCell).join(',')).join('\n')
  download(`dashboard-${today()}.csv`, csv, 'text/csv;charset=utf-8')
}

export function exportCompetitorsCsv(competitors: CompetitorBenchmark[]): void {
  const rows = [
    COMPETITOR_HEADERS,
    ...[...competitors].sort((a, b) => a.rank - b.rank).map(competitorRow),
  ]
  const csv = rows.map((r) => r.map(csvCell).join(',')).join('\n')
  download(`competitors-${today()}.csv`, csv, 'text/csv;charset=utf-8')
}

// ── PDF (print) ─────────────────────────────────────────────────────────────
export function printExecutiveReport(
  s: DashboardSummary,
  competitors: CompetitorBenchmark[],
): void {
  const cards = kpiRows(s)
    .map(
      ([l, v]) =>
        `<div class="card"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div></div>`,
    )
    .join('')
  const bullets = insights(s)
    .map((t) => `<li>${esc(t)}</li>`)
    .join('')
  print(
    `<!doctype html><html><head><meta charset="utf-8"><title>Executive Report</title><style>${STYLE}</style></head><body>
      <h1>InsightPulse — Executive Report</h1>
      <div class="meta">Generated ${esc(new Date().toLocaleString())}</div>
      <div class="cards">${cards}</div>
      <h2>Key Insights</h2><ul>${bullets}</ul>
      ${competitorTableHtml(competitors)}
    </body></html>`,
  )
}

export function printCompetitorReport(
  competitors: CompetitorBenchmark[],
): void {
  print(
    `<!doctype html><html><head><meta charset="utf-8"><title>Competitor Report</title><style>${STYLE}</style></head><body>
      <h1>InsightPulse — Competitor Report</h1>
      <div class="meta">Generated ${esc(new Date().toLocaleString())}</div>
      ${competitorTableHtml(competitors) || '<p>No competitor data yet.</p>'}
    </body></html>`,
  )
}
