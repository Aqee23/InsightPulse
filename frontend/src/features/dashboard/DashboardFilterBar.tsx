import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useCompetitors } from '@/features/competitors/hooks'
import { PLATFORMS, PLATFORM_LABELS } from '@/features/social-accounts/types'
import {
  ALL,
  CONTENT_TYPES,
  EMPTY_FILTERS,
  PRIORITIES,
  SENTIMENTS,
  STATUSES,
} from './filter-state'
import type { DashboardFilterState } from './filter-state'

export function DashboardFilterBar({
  value,
  onChange,
}: {
  value: DashboardFilterState
  onChange: (v: DashboardFilterState) => void
}) {
  const competitors =
    useCompetitors({ page: 1, page_size: 100 }).data?.items ?? []
  const set = (patch: Partial<DashboardFilterState>) =>
    onChange({ ...value, ...patch })
  const isDirty =
    value.competitorId !== ALL ||
    value.platform !== ALL ||
    value.sentiment !== ALL ||
    value.contentType !== ALL ||
    value.priority !== ALL ||
    value.status !== ALL ||
    value.dateFrom !== '' ||
    value.dateTo !== '' ||
    value.search !== ''

  return (
    <div className="flex flex-wrap items-end gap-3 rounded-md border p-3">
      <Field label="Search">
        <Input
          placeholder="Search recommendations…"
          value={value.search}
          onChange={(e) => set({ search: e.target.value })}
          className="w-52"
        />
      </Field>

      <Field label="Competitor">
        <Select
          value={value.competitorId}
          onValueChange={(v) => set({ competitorId: v ?? ALL })}
        >
          <SelectTrigger className="w-44">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All competitors</SelectItem>
            {competitors.map((c) => (
              <SelectItem key={c.id} value={String(c.id)}>
                {c.company_name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Platform">
        <Select
          value={value.platform}
          onValueChange={(v) => set({ platform: v ?? ALL })}
        >
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All platforms</SelectItem>
            {PLATFORMS.map((p) => (
              <SelectItem key={p} value={p}>
                {PLATFORM_LABELS[p]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Sentiment">
        <Select
          value={value.sentiment}
          onValueChange={(v) => set({ sentiment: v ?? ALL })}
        >
          <SelectTrigger className="w-36 capitalize">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All sentiment</SelectItem>
            {SENTIMENTS.map((s) => (
              <SelectItem key={s} value={s} className="capitalize">
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Content type">
        <Select
          value={value.contentType}
          onValueChange={(v) => set({ contentType: v ?? ALL })}
        >
          <SelectTrigger className="w-40 capitalize">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All types</SelectItem>
            {CONTENT_TYPES.map((t) => (
              <SelectItem key={t} value={t} className="capitalize">
                {t}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Priority">
        <Select
          value={value.priority}
          onValueChange={(v) => set({ priority: v ?? ALL })}
        >
          <SelectTrigger className="w-32 capitalize">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All priorities</SelectItem>
            {PRIORITIES.map((p) => (
              <SelectItem key={p} value={p} className="capitalize">
                {p}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Status">
        <Select
          value={value.status}
          onValueChange={(v) => set({ status: v ?? ALL })}
        >
          <SelectTrigger className="w-36 capitalize">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All statuses</SelectItem>
            {STATUSES.map((s) => (
              <SelectItem key={s} value={s} className="capitalize">
                {s.replace('_', ' ')}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="From">
        <Input
          type="date"
          value={value.dateFrom}
          onChange={(e) => set({ dateFrom: e.target.value })}
          className="w-40"
        />
      </Field>
      <Field label="To">
        <Input
          type="date"
          value={value.dateTo}
          onChange={(e) => set({ dateTo: e.target.value })}
          className="w-40"
        />
      </Field>

      {isDirty && (
        <Button
          variant="ghost"
          size="sm"
          onClick={() => onChange(EMPTY_FILTERS)}
        >
          Reset
        </Button>
      )}
    </div>
  )
}

function Field({
  label,
  children,
}: {
  label: string
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col gap-1">
      <Label className="text-xs text-muted-foreground">{label}</Label>
      {children}
    </div>
  )
}
