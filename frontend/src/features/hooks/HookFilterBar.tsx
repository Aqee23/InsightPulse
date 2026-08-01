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
  HOOK_STATUS_LABELS,
  HOOK_STATUSES,
  HOOK_TYPE_LABELS,
  HOOK_TYPES,
  TONE_LABELS,
  TONES,
} from './types'

export function HookFilterBar({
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
    value.hookType !== ALL ||
    value.tone !== ALL ||
    value.status !== ALL ||
    value.search !== ''

  return (
    <div className="mt-6 flex flex-wrap items-end gap-3 rounded-md border p-3">
      <Field label="Search">
        <Input
          placeholder="Search hooks…"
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

      <Field label="Hook type">
        <Select
          value={value.hookType}
          onValueChange={(v) => set({ hookType: v ?? ALL })}
        >
          <SelectTrigger className="w-40">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All types</SelectItem>
            {HOOK_TYPES.map((t) => (
              <SelectItem key={t} value={t}>
                {HOOK_TYPE_LABELS[t]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      <Field label="Tone">
        <Select
          value={value.tone}
          onValueChange={(v) => set({ tone: v ?? ALL })}
        >
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All tones</SelectItem>
            {TONES.map((t) => (
              <SelectItem key={t} value={t}>
                {TONE_LABELS[t]}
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
            {HOOK_STATUSES.map((s) => (
              <SelectItem key={s} value={s}>
                {HOOK_STATUS_LABELS[s]}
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
