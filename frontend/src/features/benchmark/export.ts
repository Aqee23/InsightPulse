import type { BenchmarkOverview, CompetitorBenchmark } from './types'

function fmt(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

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

// ── CSV ────────────────────────────────────────────────────────────────────
export function exportBenchmarkCsv(competitors: CompetitorBenchmark[]): void {
  const headers = [
    'Rank',
    'Competitor',
    'Posts',
    'Avg Likes',
    'Avg Comments',
    'Avg Views',
    'Positive %',
    'Engagement',
    'Content Type',
    'Posting Per Week',
  ]
  const rows = [...competitors]
    .sort((a, b) => a.rank - b.rank)
    .map((b) => [
      b.rank,
      b.competitor_name,
      b.total_posts,
      b.avg_likes,
      b.avg_comments,
      b.avg_views,
      b.positive_pct,
      b.avg_engagement,
      b.most_common_content_type ?? '',
      b.posting_frequency_per_week,
    ])
  const csv = [headers, ...rows].map((r) => r.map(csvCell).join(',')).join('\n')

  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `benchmark-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

// ── Print (PDF via the browser's Save-as-PDF) ────────────────────────────────
function summaryHtml(
  overview: BenchmarkOverview,
  competitors: CompetitorBenchmark[],
): string {
  const cards = [
    ['Total Competitors', String(overview.total_competitors)],
    ['Total Posts', String(overview.total_posts)],
    ['Avg Engagement', fmt(overview.avg_engagement)],
    ['Top Competitor', overview.top_competitor ?? '—'],
    ['Most Active Platform', overview.most_active_platform ?? '—'],
    ['Best Sentiment', overview.best_sentiment_competitor ?? '—'],
  ]
    .map(
      ([l, v]) =>
        `<div class="card"><div class="l">${esc(l)}</div><div class="v">${esc(v)}</div></div>`,
    )
    .join('')

  const rows = [...competitors]
    .sort((a, b) => a.rank - b.rank)
    .map(
      (b) =>
        `<tr><td>${b.rank}</td><td>${esc(b.competitor_name)}</td><td>${b.total_posts}</td>` +
        `<td>${fmt(b.avg_likes)}</td><td>${fmt(b.avg_comments)}</td><td>${fmt(b.avg_views)}</td>` +
        `<td>${b.positive_pct}%</td><td>${fmt(b.avg_engagement)}</td>` +
        `<td>${esc(b.most_common_content_type ?? '—')}</td><td>${b.posting_frequency_per_week}/wk</td></tr>`,
    )
    .join('')

  return `<!doctype html><html><head><meta charset="utf-8"><title>Benchmark Summary</title>
    <style>
      body{font-family:system-ui,-apple-system,sans-serif;padding:24px;color:#111}
      h1{margin:0 0 4px;font-size:20px}
      .meta{color:#666;font-size:12px;margin-bottom:16px}
      .cards{display:flex;flex-wrap:wrap;gap:10px;margin-bottom:20px}
      .card{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:150px}
      .card .l{font-size:11px;color:#666}
      .card .v{font-size:18px;font-weight:700}
      table{width:100%;border-collapse:collapse;font-size:12px}
      th,td{border:1px solid #ddd;padding:6px 8px;text-align:left}
      th{background:#f5f5f5}
    </style></head><body>
    <h1>Competitor Benchmark Summary</h1>
    <div class="meta">Generated ${esc(new Date().toLocaleString())}</div>
    <div class="cards">${cards}</div>
    <table><thead><tr>
      <th>Rank</th><th>Competitor</th><th>Posts</th><th>Avg Likes</th><th>Avg Comments</th>
      <th>Avg Views</th><th>Positive %</th><th>Engagement</th><th>Content Type</th><th>Posting/Week</th>
    </tr></thead><tbody>${rows}</tbody></table>
  </body></html>`
}

export function printBenchmarkSummary(
  overview: BenchmarkOverview,
  competitors: CompetitorBenchmark[],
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
  win.document.write(summaryHtml(overview, competitors))
  win.document.close()

  window.setTimeout(() => {
    win.focus()
    win.print()
    window.setTimeout(() => iframe.remove(), 1000)
  }, 300)
}
