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
import { ALL, EMPTY_FILTERS } from './filter-state'
import type { FilterState } from './filter-state'
import {
  CATEGORIES,
  CATEGORY_LABELS,
  PRIORITIES,
  STATUSES,
  STATUS_LABELS,
} from './types'

export function RecommendationFilterBar({
  value,
  onChange,
}: {
  value: FilterState
  onChange: (v: FilterState) => void
}) {
  const competitors =
    useCompetitors({ page: 1, page_size: 100 }).data?.items ?? []
  const set = (patch: Partial<FilterState>) => onChange({ ...value, ...patch })
  const isDirty =
    value.competitorId !== ALL ||
    value.category !== ALL ||
    value.priority !== ALL ||
    value.status !== ALL ||
    value.search !== ''

  return (
    <div className="mt-6 flex flex-wrap items-end gap-3 rounded-md border p-3">
      <Field label="Search">
        <Input
          placeholder="Search recommendations…"
          value={value.search}
          onChange={(e) => set({ search: e.target.value })}
          className="w-56"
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

      <Field label="Category">
        <Select
          value={value.category}
          onValueChange={(v) => set({ category: v ?? ALL })}
        >
          <SelectTrigger className="w-44">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All categories</SelectItem>
            {CATEGORIES.map((c) => (
              <SelectItem key={c} value={c}>
                {CATEGORY_LABELS[c]}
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
          <SelectTrigger className="w-36 capitalize">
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
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All statuses</SelectItem>
            {STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {STATUS_LABELS[s]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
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
