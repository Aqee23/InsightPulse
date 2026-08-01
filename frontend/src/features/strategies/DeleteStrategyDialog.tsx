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
import { useDeleteStrategy } from './hooks'
import type { Strategy } from './types'

interface Props {
  strategy: Strategy | null
  onOpenChange: (open: boolean) => void
}

export function DeleteStrategyDialog({ strategy, onOpenChange }: Props) {
  const deleteMutation = useDeleteStrategy()

  async function handleConfirm() {
    if (!strategy) return
    await deleteMutation.mutateAsync(strategy.id)
    onOpenChange(false)
  }

  return (
    <AlertDialog open={Boolean(strategy)} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Delete strategy?</AlertDialogTitle>
          <AlertDialogDescription>
            This permanently removes{' '}
            <span className="font-medium text-foreground">
              {strategy?.title}
            </span>
            . This action cannot be undone.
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
