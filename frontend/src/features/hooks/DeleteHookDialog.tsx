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
import { useDeleteHook } from './hooks'
import type { Hook } from './types'

interface Props {
  hook: Hook | null
  onOpenChange: (open: boolean) => void
}

export function DeleteHookDialog({ hook, onOpenChange }: Props) {
  const deleteMutation = useDeleteHook()

  async function handleConfirm() {
    if (!hook) return
    await deleteMutation.mutateAsync(hook.id)
    onOpenChange(false)
  }

  return (
    <AlertDialog open={Boolean(hook)} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete hook?</AlertDialogTitle>
          <AlertDialogDescription>
            This permanently removes{' '}
            <span className="font-medium text-foreground">{hook?.title}</span>.
            This action cannot be undone.
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <AlertDialogAction
            onClick={handleConfirm}
            disabled={deleteMutation.isPending}
          >
            {deleteMutation.isPending ? 'Deleting…' : 'Delete'}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
