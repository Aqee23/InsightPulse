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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { useCompetitors } from '@/features/competitors/hooks'
import { getApiErrorMessage } from '@/lib/api-error'
import { useCreateSocialAccount } from './hooks'
import { PLATFORMS, PLATFORM_LABELS, PLATFORM_URL_EXAMPLES } from './types'
import type { Platform } from './types'

interface Props {
  open: boolean
  onOpenChange: (open: boolean) => void
  /** Fixed competitor (competitor page). Omit to show a competitor picker. */
  competitorId?: number
}

export function AddSocialAccountDialog({
  open,
  onOpenChange,
  competitorId,
}: Props) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        {/* base-ui unmounts on close, so the form remounts fresh on each open. */}
        <AddSocialAccountForm
          fixedCompetitorId={competitorId}
          onClose={() => onOpenChange(false)}
        />
      </DialogContent>
    </Dialog>
  )
}

function AddSocialAccountForm({
  fixedCompetitorId,
  onClose,
}: {
  fixedCompetitorId?: number
  onClose: () => void
}) {
  const createMutation = useCreateSocialAccount()
  // Only fetch competitors when we actually need the picker.
  const competitorsQuery = useCompetitors(
    fixedCompetitorId ? { page: 1, page_size: 1 } : { page: 1, page_size: 100 },
  )
  const competitors = competitorsQuery.data?.items ?? []

  const [competitorId, setCompetitorId] = useState<string>(
    fixedCompetitorId ? String(fixedCompetitorId) : '',
  )
  const [platform, setPlatform] = useState<Platform>('instagram')
  const [username, setUsername] = useState('')
  const [profileUrl, setProfileUrl] = useState('')
  const [profileImage, setProfileImage] = useState('')
  const [error, setError] = useState<string | null>(null)

  function handleField(setter: (v: string) => void) {
    return (event: ChangeEvent<HTMLInputElement>) => setter(event.target.value)
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    const cid = Number(competitorId)
    if (!cid) {
      setError('Please choose a competitor.')
      return
    }
    try {
      await createMutation.mutateAsync({
        competitor_id: cid,
        platform,
        username: username.trim(),
        profile_url: profileUrl.trim(),
        profile_image: profileImage.trim() || null,
      })
      onClose()
    } catch (err) {
      setError(getApiErrorMessage(err))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>Connect a social account</DialogTitle>
        <DialogDescription>
          Add a competitor&apos;s account on one platform. You can connect one
          account per platform.
        </DialogDescription>
      </DialogHeader>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        {!fixedCompetitorId && (
          <div className="flex flex-col gap-2">
            <Label htmlFor="competitor">Competitor *</Label>
            <Select
              value={competitorId}
              onValueChange={(v) => setCompetitorId(v ?? '')}
            >
              <SelectTrigger id="competitor">
                <SelectValue placeholder="Choose a competitor" />
              </SelectTrigger>
              <SelectContent>
                {competitors.map((c) => (
                  <SelectItem key={c.id} value={String(c.id)}>
                    {c.company_name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
        <div className="flex flex-col gap-2">
          <Label htmlFor="platform">Platform *</Label>
          <Select
            value={platform}
            onValueChange={(v) => setPlatform((v as Platform) ?? 'instagram')}
          >
            <SelectTrigger id="platform">
              <SelectValue placeholder="Platform" />
            </SelectTrigger>
            <SelectContent>
              {PLATFORMS.map((p) => (
                <SelectItem key={p} value={p}>
                  {PLATFORM_LABELS[p]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="username">Username / handle *</Label>
          <Input
            id="username"
            value={username}
            onChange={handleField(setUsername)}
            placeholder="nike"
            maxLength={255}
            required
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="profile_url">Profile URL *</Label>
          <Input
            id="profile_url"
            type="url"
            value={profileUrl}
            onChange={handleField(setProfileUrl)}
            placeholder={PLATFORM_URL_EXAMPLES[platform]}
            required
          />
          <p className="text-xs text-muted-foreground">
            Must be a {PLATFORM_LABELS[platform]} URL, e.g.{' '}
            {PLATFORM_URL_EXAMPLES[platform]}
          </p>
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="profile_image">Profile image URL</Label>
          <Input
            id="profile_image"
            type="url"
            value={profileImage}
            onChange={handleField(setProfileImage)}
            placeholder="https://…/avatar.jpg"
          />
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={createMutation.isPending}>
            {createMutation.isPending ? 'Connecting…' : 'Connect account'}
          </Button>
        </DialogFooter>
      </form>
    </>
  )
}
