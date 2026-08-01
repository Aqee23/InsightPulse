import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import { useDeleteSocialAccount } from './hooks'
import { PLATFORM_LABELS } from './types'
import type { SocialAccount } from './types'

interface Props {
  account: SocialAccount | null
  onOpenChange: (open: boolean) => void
  /** Called after a successful delete (e.g. to navigate away from a detail page). */
  onDeleted?: () => void
}

export function DeleteSocialAccountDialog({
  account,
  onOpenChange,
  onDeleted,
}: Props) {
  const deleteMutation = useDeleteSocialAccount()

  async function handleConfirm() {
    if (!account) return
    await deleteMutation.mutateAsync(account.id)
    onDeleted?.()
    onOpenChange(false)
  }

  return (
    <AlertDialog open={Boolean(account)} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Disconnect account?</AlertDialogTitle>
          <AlertDialogDescription>
            This removes the{' '}
            <span className="font-medium text-foreground">
              {account ? PLATFORM_LABELS[account.platform] : ''}
            </span>{' '}
            account{' '}
            <span className="font-medium text-foreground">
              @{account?.username}
            </span>{' '}
            and all its collected posts. This action cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={deleteMutation.isPending}
          >
            {deleteMutation.isPending ? 'Removing…' : 'Disconnect'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
