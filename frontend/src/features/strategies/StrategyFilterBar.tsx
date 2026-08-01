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
  STRATEGY_STATUS_LABELS,
  STRATEGY_STATUSES,
  STRATEGY_TYPE_LABELS,
  STRATEGY_TYPES,
} from './types'

export function StrategyFilterBar({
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
    value.strategyType !== ALL ||
    value.category !== ALL ||
    value.status !== ALL ||
    value.search !== ''

  return (
    <div className="mt-6 flex flex-wrap items-end gap-3 rounded-md border p-3">
      <Field label="Search">
        <Input
          placeholder="Search strategies…"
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

      <Field label="Type">
        <Select
          value={value.strategyType}
          onValueChange={(v) => set({ strategyType: v ?? ALL })}
        >
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All types</SelectItem>
            {STRATEGY_TYPES.map((t) => (
              <SelectItem key={t} value={t}>
                {STRATEGY_TYPE_LABELS[t]}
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

      <Field label="Status">
        <Select
          value={value.status}
          onValueChange={(v) => set({ status: v ?? ALL })}
        >
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All statuses</SelectItem>
            {STRATEGY_STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {STRATEGY_STATUS_LABELS[s]}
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
