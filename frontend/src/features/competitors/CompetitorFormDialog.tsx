import { useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { getApiErrorMessage } from '@/lib/api-error'
import { useCreateCompetitor, useUpdateCompetitor } from './hooks'
import type { Competitor } from './types'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  competitor: Competitor | null
}

export function CompetitorFormDialog({
  open,
  onOpenChange,
  competitor,
}: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-h-[90vh] overflow-y-auto">
        {/* Keyed so the inner form remounts with fresh state each time the
            dialog targets a different competitor (or switches to "add"). */}
        <CompetitorForm
          key={competitor?.id ?? 'new'}
          competitor={competitor}
          onClose={() => onOpenChange(false)}
        />
      </DialogContent>
    </Dialog>
  )
}

function initialForm(competitor: Competitor | null) {
  return {
    company_name: competitor?.company_name ?? '',
    website: competitor?.website ?? '',
    industry: competitor?.industry ?? '',
    country: competitor?.country ?? '',
    logo_url: competitor?.logo_url ?? '',
    description: competitor?.description ?? '',
    notes: competitor?.notes ?? '',
  }
}

function CompetitorForm({
  competitor,
  onClose,
}: {
  competitor: Competitor | null
  onClose: () => void
}) {
  const isEdit = Boolean(competitor)
  const createMutation = useCreateCompetitor()
  const updateMutation = useUpdateCompetitor()
  const pending = createMutation.isPending || updateMutation.isPending

  const [form, setForm] = useState(() => initialForm(competitor))
  const [error, setError] = useState<string | null>(null)

  function handleChange(field: keyof ReturnType<typeof initialForm>) {
    return (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) =>
      setForm((prev) => ({ ...prev, [field]: event.target.value }))
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    const payload = {
      company_name: form.company_name.trim(),
      website: form.website.trim(),
      industry: form.industry.trim(),
      country: form.country.trim() || null,
      logo_url: form.logo_url.trim() || null,
      description: form.description.trim() || null,
      notes: form.notes.trim() || null,
    }
    try {
      if (competitor) {
        await updateMutation.mutateAsync({ id: competitor.id, input: payload })
      } else {
        await createMutation.mutateAsync(payload)
      }
      onClose()
    } catch (err) {
      setError(getApiErrorMessage(err))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>
          {isEdit ? 'Edit competitor' : 'Add competitor'}
        </DialogTitle>
        <DialogDescription>
          {isEdit
            ? 'Update the competitor details.'
            : 'Track a new competitor.'}
        </DialogDescription>
      </DialogHeader>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="company_name">Company name *</Label>
          <Input
            id="company_name"
            value={form.company_name}
            onChange={handleChange('company_name')}
            maxLength={255}
            required
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="website">Website *</Label>
          <Input
            id="website"
            type="url"
            value={form.website}
            onChange={handleChange('website')}
            placeholder="https://example.com"
            required
          />
        </div>
        <div className="grid grid-cols-2 gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="industry">Industry *</Label>
            <Input
              id="industry"
              value={form.industry}
              onChange={handleChange('industry')}
              maxLength={120}
              required
            />
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="country">Country</Label>
            <Input
              id="country"
              value={form.country}
              onChange={handleChange('country')}
              maxLength={100}
            />
          </div>
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="logo_url">Logo URL</Label>
          <Input
            id="logo_url"
            type="url"
            value={form.logo_url}
            onChange={handleChange('logo_url')}
            placeholder="https://example.com/logo.png"
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="description">Description</Label>
          <Textarea
            id="description"
            value={form.description}
            onChange={handleChange('description')}
            maxLength={2000}
            rows={2}
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="notes">Notes</Label>
          <Textarea
            id="notes"
            value={form.notes}
            onChange={handleChange('notes')}
            maxLength={5000}
            rows={2}
          />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={pending}>
            {pending ? 'Saving…' : isEdit ? 'Save changes' : 'Create'}
          </Button>
        </DialogFooter>
      </form>
    </>
  )
}
