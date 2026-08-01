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
import { getApiErrorMessage } from '@/lib/api-error'
import { useUpdateSocialAccount } from './hooks'
import { PLATFORM_LABELS, PLATFORM_URL_EXAMPLES } from './types'
import type { SocialAccount } from './types'

interface Props {
  account: SocialAccount | null
  onOpenChange: (open: boolean) => void
}

export function EditSocialAccountDialog({ account, onOpenChange }: Props) {
  return (
    <Dialog open={Boolean(account)} onOpenChange={onOpenChange}>
      <DialogContent>
        {/* Keyed by account id so the form resets when targeting a different
            account (id is stable during close, so it won't wedge the dialog). */}
        {account && (
          <EditForm
            key={account.id}
            account={account}
            onClose={() => onOpenChange(false)}
          />
        )}
      </DialogContent>
    </Dialog>
  )
}

function EditForm({
  account,
  onClose,
}: {
  account: SocialAccount
  onClose: () => void
}) {
  const updateMutation = useUpdateSocialAccount()
  const [username, setUsername] = useState(account.username)
  const [profileUrl, setProfileUrl] = useState(account.profile_url)
  const [profileImage, setProfileImage] = useState(account.profile_image ?? '')
  const [status, setStatus] = useState<'active' | 'inactive'>(
    account.is_active ? 'active' : 'inactive',
  )
  const [error, setError] = useState<string | null>(null)

  function handleField(setter: (v: string) => void) {
    return (event: ChangeEvent<HTMLInputElement>) => setter(event.target.value)
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await updateMutation.mutateAsync({
        id: account.id,
        input: {
          username: username.trim(),
          profile_url: profileUrl.trim(),
          profile_image: profileImage.trim() || null,
          is_active: status === 'active',
        },
      })
      onClose()
    } catch (err) {
      setError(getApiErrorMessage(err))
    }
  }

  return (
    <>
      <DialogHeader>
        <DialogTitle>Edit {PLATFORM_LABELS[account.platform]} account</DialogTitle>
        <DialogDescription>
          Update the account details. The platform can&apos;t be changed.
        </DialogDescription>
      </DialogHeader>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <div className="flex flex-col gap-2">
          <Label>Platform</Label>
          <Input value={PLATFORM_LABELS[account.platform]} disabled readOnly />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit_username">Username / handle *</Label>
          <Input
            id="edit_username"
            value={username}
            onChange={handleField(setUsername)}
            maxLength={255}
            required
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit_profile_url">Profile URL *</Label>
          <Input
            id="edit_profile_url"
            type="url"
            value={profileUrl}
            onChange={handleField(setProfileUrl)}
            required
          />
          <p className="text-xs text-muted-foreground">
            Must be a {PLATFORM_LABELS[account.platform]} URL, e.g.{' '}
            {PLATFORM_URL_EXAMPLES[account.platform]}
          </p>
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit_profile_image">Profile image URL</Label>
          <Input
            id="edit_profile_image"
            type="url"
            value={profileImage}
            onChange={handleField(setProfileImage)}
            placeholder="https://…/avatar.jpg"
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="edit_status">Status</Label>
          <Select
            value={status}
            onValueChange={(v) =>
              setStatus((v as 'active' | 'inactive') ?? 'active')
            }
          >
            <SelectTrigger id="edit_status">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="active">Active</SelectItem>
              <SelectItem value="inactive">Inactive</SelectItem>
            </SelectContent>
          </Select>
        </div>
        {error && <p className="text-sm text-destructive">{error}</p>}
        <DialogFooter>
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={updateMutation.isPending}>
            {updateMutation.isPending ? 'Saving…' : 'Save changes'}
          </Button>
        </DialogFooter>
      </form>
    </>
  )
}
